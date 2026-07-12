from pathlib import Path

from quantumforge.workflow.executor import WorkflowExecutor
from quantumforge.workflow.models import TaskSpec, WorkflowSpec
from quantumforge.workflow.store import WorkflowStore


def test_workflow_validation_rejects_cycle():
    spec = WorkflowSpec(
        name="cycle",
        tasks=[
            TaskSpec("a", "A", "builtin_method", {"method": "tight_binding_ssh"}, ["b"]),
            TaskSpec("b", "B", "builtin_method", {"method": "tight_binding_ssh"}, ["a"]),
        ],
    )
    assert any("cycle" in item.lower() for item in spec.validate())


def test_durable_workflow_executes_and_persists(tmp_path: Path):
    store = WorkflowStore(tmp_path / "workflows.db")
    spec = WorkflowSpec(
        name="smoke",
        tasks=[
            TaskSpec(
                id="ssh",
                name="SSH",
                task_type="builtin_method",
                payload={
                    "method": "tight_binding_ssh",
                    "parameters": {
                        "intracell_hopping": 0.7,
                        "intercell_hopping": 1.3,
                        "k_points": 60,
                        "broadening": 0.06,
                        "energy_points": 80,
                    },
                },
                max_attempts=2,
            ),
            TaskSpec(
                id="mf",
                name="Mean field",
                task_type="builtin_method",
                payload={"method": "mean_field_ising", "parameters": {}},
                depends_on=["ssh"],
                max_attempts=2,
            ),
        ],
    )
    workflow_id = store.submit(spec)
    final = WorkflowExecutor(store, runs_root=tmp_path / "runs").run(workflow_id)
    assert final["state"] == "completed"
    assert [task["state"] for task in final["tasks"]] == ["completed", "completed"]
    assert (tmp_path / "runs" / workflow_id / "ssh" / "manifest.json").exists()
    assert (tmp_path / "runs" / workflow_id / "mf" / "manifest.json").exists()


def test_workflow_blocks_missing_backend(tmp_path: Path):
    store = WorkflowStore(tmp_path / "workflows.db")
    spec = WorkflowSpec(
        name="blocked",
        tasks=[
            TaskSpec(
                id="dft",
                name="DFT",
                task_type="external_backend",
                payload={"backend": "gpaw"},
                required_capabilities=["definitely_missing_capability"],
            )
        ],
    )
    workflow_id = store.submit(spec)
    final = WorkflowExecutor(store, runs_root=tmp_path / "runs").run(workflow_id)
    assert final["state"] == "blocked"
    assert final["tasks"][0]["state"] == "blocked"
