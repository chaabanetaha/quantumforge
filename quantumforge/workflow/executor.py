from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from quantumforge.backend_manager import preflight
from quantumforge.registry import get_method
from quantumforge.runstore import save_run
from quantumforge.workflow.models import TaskState, WorkflowState
from quantumforge.workflow.store import WorkflowStore

EventCallback = Callable[[str, str, dict[str, Any]], None]


class WorkflowExecutor:
    """Run durable QuantumForge workflows in the foreground.

    The v1.0 executor intentionally runs one task at a time on the local laptop.
    State is committed before and after each task, making interruption and resume
    deterministic. External research backends are preflighted and remain blocked
    rather than silently falling back to a teaching model.
    """

    def __init__(
        self,
        store: WorkflowStore,
        *,
        runs_root: str | Path = "runs",
        project_root: str | Path | None = None,
        callback: EventCallback | None = None,
    ):
        self.store = store
        self.runs_root = Path(runs_root)
        self.project_root = Path(project_root).resolve() if project_root else None
        self.callback = callback

    def _emit(self, workflow_id: str, task_id: str | None, event: str, detail: dict[str, Any]) -> None:
        self.store.add_event(workflow_id, task_id, "info", event, detail)
        if self.callback:
            self.callback(task_id or "workflow", event, detail)

    def run(self, workflow_id: str) -> dict[str, Any]:
        workflow = self.store.workflow(workflow_id)
        if workflow is None:
            raise KeyError(workflow_id)
        if workflow["state"] == WorkflowState.COMPLETED.value:
            return workflow
        self.store.update_workflow_state(workflow_id, WorkflowState.RUNNING)
        self._emit(workflow_id, None, "workflow_started", {})

        try:
            while True:
                if self.store.cancellation_requested(workflow_id):
                    current = self.store.workflow(workflow_id)
                    assert current is not None
                    for task in current["tasks"]:
                        if task["state"] == TaskState.PENDING.value:
                            self.store.update_task_state(
                                workflow_id, task["id"], TaskState.CANCELLED
                            )
                    self.store.update_workflow_state(workflow_id, WorkflowState.CANCELLED)
                    self._emit(workflow_id, None, "workflow_cancelled", {})
                    break

                current = self.store.workflow(workflow_id)
                assert current is not None
                pending = [task for task in current["tasks"] if task["state"] == TaskState.PENDING.value]
                if not pending:
                    failed = [task for task in current["tasks"] if task["state"] == TaskState.FAILED.value]
                    blocked = [task for task in current["tasks"] if task["state"] == TaskState.BLOCKED.value]
                    if failed:
                        self.store.update_workflow_state(
                            workflow_id, WorkflowState.FAILED, error=failed[0].get("last_error")
                        )
                    elif blocked:
                        self.store.update_workflow_state(
                            workflow_id, WorkflowState.BLOCKED, error=blocked[0].get("last_error")
                        )
                    else:
                        self.store.update_workflow_state(workflow_id, WorkflowState.COMPLETED)
                    break

                ready = self.store.ready_tasks(workflow_id)
                if not ready:
                    # Pending tasks whose dependencies failed or were blocked.
                    states = {task["id"]: task["state"] for task in current["tasks"]}
                    for task in pending:
                        dependency_states = [states.get(dep) for dep in task["depends_on"]]
                        if any(state in {TaskState.FAILED.value, TaskState.BLOCKED.value, TaskState.CANCELLED.value} for state in dependency_states):
                            self.store.update_task_state(
                                workflow_id,
                                task["id"],
                                TaskState.BLOCKED,
                                error="A dependency did not complete successfully.",
                            )
                    continue

                for task in ready:
                    if self.store.cancellation_requested(workflow_id):
                        break
                    self._execute_task(workflow_id, task)
        except KeyboardInterrupt:
            self.store.request_cancel(workflow_id)
            self.store.update_workflow_state(workflow_id, WorkflowState.CANCELLED)
            raise
        except Exception as exc:
            self.store.update_workflow_state(workflow_id, WorkflowState.FAILED, error=str(exc))
            self._emit(workflow_id, None, "workflow_failed", {"error": str(exc)})
            raise
        final = self.store.workflow(workflow_id)
        assert final is not None
        self._emit(workflow_id, None, "workflow_finished", {"state": final["state"]})
        return final

    def _execute_task(self, workflow_id: str, task: dict[str, Any]) -> None:
        task_id = task["id"]
        capabilities = task.get("required_capabilities", [])
        failed_checks = [check for check in preflight(capabilities) if not check.ok]
        if failed_checks:
            error = " ".join(check.message for check in failed_checks)
            self.store.update_task_state(
                workflow_id,
                task_id,
                TaskState.BLOCKED,
                error=error,
                increment_attempt=True,
            )
            self._emit(workflow_id, task_id, "task_blocked", {"error": error})
            return

        self.store.update_task_state(
            workflow_id, task_id, TaskState.RUNNING, increment_attempt=True
        )
        self._emit(workflow_id, task_id, "task_started", {"name": task["name"]})
        try:
            if task["task_type"] == "builtin_method":
                output_path, result = self._run_builtin(workflow_id, task)
            else:
                raise RuntimeError(
                    "External backend task execution requires a registered backend adapter; "
                    "v1.0 blocks unregistered subprocesses by design."
                )
        except Exception as exc:
            self.store.update_task_state(
                workflow_id, task_id, TaskState.FAILED, error=str(exc)
            )
            self._emit(workflow_id, task_id, "task_failed", {"error": str(exc)})
            return

        self.store.update_task_state(
            workflow_id,
            task_id,
            TaskState.COMPLETED,
            result=result,
            output_path=output_path,
        )
        self._emit(
            workflow_id,
            task_id,
            "task_completed",
            {"output_path": str(output_path)},
        )

    def _run_builtin(self, workflow_id: str, task: dict[str, Any]) -> tuple[Path, dict[str, Any]]:
        payload = task["payload"]
        method_slug = str(payload["method"])
        method = get_method(method_slug)
        parameters = method.merged_parameters(dict(payload.get("parameters", {})))
        result = method.run(parameters).to_dict()
        task_root = self.runs_root / workflow_id
        output = save_run(
            method_slug,
            parameters,
            result,
            root=task_root,
            name=task["id"],
            project_root=self.project_root,
        )
        return output, result
