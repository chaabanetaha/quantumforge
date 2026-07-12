from __future__ import annotations

import json
import os
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass
from time import perf_counter
from typing import Any, Iterable, Mapping, Sequence

from rich import box
from rich.console import Console, Group
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.table import Table
from rich.text import Text
from rich.theme import Theme


THEME = Theme(
    {
        "qf.title": "bold bright_cyan",
        "qf.teal": "bold cyan",
        "qf.orange": "bold dark_orange3",
        "qf.success": "bold green",
        "qf.warning": "bold yellow",
        "qf.error": "bold red",
        "qf.info": "bright_blue",
        "qf.muted": "dim white",
        "qf.value": "bold white",
    }
)

LOGO = r"""
   [qf.teal]●[/qf.teal]       [qf.teal]●[/qf.teal]
    ╲ [qf.title]╭─────╮[/qf.title] ╱
 [qf.teal]●───[/qf.teal][qf.title]│[/qf.title] [qf.orange]◆[/qf.orange] [qf.title]│[/qf.title][qf.teal]───●[/qf.teal]
    ╱ [qf.title]╰─┬─┬─╯[/qf.title] ╲
   [qf.teal]●[/qf.teal]    [qf.orange]╱▔╲[/qf.orange]    [qf.teal]●[/qf.teal]
        [qf.orange]▔▔▔[/qf.orange]
""".strip("\n")


@dataclass(slots=True)
class UIOptions:
    no_color: bool = False
    plain: bool = False
    force_color: bool = False
    quiet: bool = False
    show_banner: bool = True


class WorkflowProgress(AbstractContextManager["WorkflowProgress"]):
    """A compact multi-stage progress display that degrades cleanly in logs."""

    def __init__(self, ui: "TerminalUI", stages: Sequence[str], title: str = "Workflow") -> None:
        self.ui = ui
        self.stages = list(stages)
        self.title = title
        self.index = 0
        self.progress: Progress | None = None
        self.task_id: int | None = None
        self.started = perf_counter()

    def __enter__(self) -> "WorkflowProgress":
        if self.ui.interactive:
            self.progress = Progress(
                SpinnerColumn(style="qf.teal"),
                TextColumn("[qf.title]{task.description}"),
                BarColumn(bar_width=None, complete_style="cyan", finished_style="green"),
                TaskProgressColumn(),
                TimeElapsedColumn(),
                console=self.ui.console,
                transient=False,
            )
            self.progress.start()
            first = self.stages[0] if self.stages else self.title
            self.task_id = self.progress.add_task(first, total=max(len(self.stages), 1))
        elif not self.ui.options.quiet:
            self.ui.console.print(f"{self.title}:", style="qf.info")
        return self

    def complete(self, detail: str | None = None) -> None:
        if not self.stages:
            return
        label = self.stages[min(self.index, len(self.stages) - 1)]
        if self.progress is not None and self.task_id is not None:
            self.progress.advance(self.task_id, 1)
            self.index += 1
            if self.index < len(self.stages):
                self.progress.update(self.task_id, description=self.stages[self.index])
            else:
                self.progress.update(self.task_id, description=f"{self.title} complete")
        else:
            suffix = f" — {detail}" if detail else ""
            self.ui.console.print(f"  [qf.success]✓[/qf.success] {label}{suffix}")
            self.index += 1

    def fail(self, detail: str) -> None:
        label = self.stages[min(self.index, max(len(self.stages) - 1, 0))] if self.stages else self.title
        if self.progress is not None and self.task_id is not None:
            self.progress.stop()
            self.progress = None
        self.ui.console.print(f"[qf.error]✗ {label}:[/qf.error] {detail}")

    def __exit__(self, exc_type, exc, traceback) -> bool:
        if self.progress is not None:
            self.progress.stop()
        return False


class TerminalUI:
    """Branded Rich terminal presentation with plain/log-safe fallbacks."""

    def __init__(self) -> None:
        self.options = UIOptions()
        self.console = self._make_console()
        self._banner_printed = False

    def _make_console(self) -> Console:
        color_mode = os.getenv("QFORGE_COLOR", "auto").strip().lower()
        no_color = self.options.no_color or color_mode == "never" or bool(os.getenv("NO_COLOR"))
        force_terminal = self.options.force_color or color_mode == "always"
        return Console(
            theme=THEME,
            no_color=no_color,
            force_terminal=force_terminal or None,
            highlight=False,
            soft_wrap=False,
        )

    def configure(
        self,
        *,
        no_color: bool = False,
        plain: bool = False,
        force_color: bool = False,
        quiet: bool = False,
        show_banner: bool = True,
    ) -> None:
        self.options = UIOptions(
            no_color=no_color,
            plain=plain,
            force_color=force_color,
            quiet=quiet,
            show_banner=show_banner,
        )
        self.console = self._make_console()
        self._banner_printed = False

    @property
    def interactive(self) -> bool:
        return (
            not self.options.plain
            and not self.options.quiet
            and (self.console.is_terminal or self.options.force_color or os.getenv("QFORGE_COLOR") == "always")
        )

    def banner(self, version: str, subtitle: str = "Open • Reproducible • Laptop-first") -> None:
        if self._banner_printed or self.options.quiet or not self.options.show_banner:
            return
        if not self.interactive:
            return
        body = Group(
            Text.from_markup(LOGO),
            Text.assemble(
                ("Quantum", "bold white"),
                ("Forge", "qf.title"),
                (f"  v{version}", "qf.muted"),
            ),
            Text(subtitle, style="qf.muted"),
        )
        self.console.print(
            Panel.fit(
                body,
                border_style="cyan",
                box=box.ROUNDED,
                padding=(0, 2),
            )
        )
        self._banner_printed = True

    def heading(self, title: str, subtitle: str | None = None) -> None:
        if self.options.quiet:
            return
        if self.options.plain:
            self.console.print(title, style="bold")
            if subtitle:
                self.console.print(subtitle)
            return
        text = Text(title, style="qf.title")
        if subtitle:
            text.append(f"\n{subtitle}", style="qf.muted")
        self.console.print(Panel(text, border_style="bright_blue", box=box.ROUNDED))

    def workflow(self, stages: Sequence[str], title: str = "Workflow") -> WorkflowProgress:
        return WorkflowProgress(self, stages, title)

    def status(self, label: str):
        if self.interactive:
            return self.console.status(f"[qf.title]{label}[/qf.title]", spinner="dots")
        if not self.options.quiet:
            self.console.print(f"[qf.info]→[/qf.info] {label}")
        return nullcontext()

    def table(
        self,
        title: str,
        columns: Sequence[tuple[str, str]],
        rows: Iterable[Sequence[Any]],
        *,
        caption: str | None = None,
    ) -> None:
        if self.options.quiet:
            return
        table = Table(
            title=title,
            title_style="qf.title",
            header_style="bold cyan",
            border_style="bright_blue",
            box=box.SIMPLE if self.options.plain else box.ROUNDED,
            row_styles=None if self.options.plain else ["", "dim"],
            expand=False,
            caption=caption,
            caption_style="qf.muted",
        )
        for name, style in columns:
            table.add_column(name, style=style)
        for row in rows:
            table.add_row(*[self._stringify(value) for value in row])
        self.console.print(table)

    def mapping(self, title: str, values: Mapping[str, Any], *, accent: str = "qf.teal") -> None:
        if self.options.quiet:
            return
        rows = [(self._label(key), self._stringify(value)) for key, value in values.items()]
        if self.options.plain:
            self.console.print(title, style="bold")
            for key, value in rows:
                self.console.print(f"{key}: {value}")
            return
        table = Table(
            title=title,
            title_style="qf.title",
            box=box.ROUNDED,
            border_style="bright_blue",
            show_header=False,
            pad_edge=True,
        )
        table.add_column("Field", style=accent, no_wrap=True)
        table.add_column("Value", style="qf.value")
        for key, value in rows:
            table.add_row(key, value)
        self.console.print(table)

    def study_overview(self, report: Any, *, goal: str, profile: str, workflow_count: int) -> None:
        values = {
            "Material": report.formula,
            "Reduced formula": report.reduced_formula,
            "Dimensionality": report.dimensionality_label,
            "Atoms": report.atom_count,
            "Goal": goal,
            "Profile": profile,
            "Backend": report.backend_recommendation,
            "Initial k-mesh": " × ".join(map(str, report.estimated_kmesh)) if report.estimated_kmesh else "n/a",
            "Laptop feasible": report.laptop_feasible,
            "Workflow stages": workflow_count,
        }
        self.mapping("Material inspection", values)

    def workflow_plan(self, steps: Sequence[Any]) -> None:
        rows = []
        for index, step in enumerate(steps, start=1):
            state = "REVIEW" if step.review_gate else step.execution.upper()
            rows.append((index, step.title, step.backend, state))
        self.table(
            "Proposed calculation graph",
            [
                ("#", "qf.muted"),
                ("Stage", "white"),
                ("Backend", "cyan"),
                ("State", "yellow"),
            ],
            rows,
        )

    def review_panel(
        self,
        *,
        errors: Sequence[str] = (),
        warnings: Sequence[str] = (),
        review: Sequence[str] = (),
    ) -> None:
        if self.options.quiet or not (errors or warnings or review):
            return
        if self.options.plain:
            if errors:
                self.console.print("Validation errors", style="bold red")
                for item in errors:
                    self.console.print(f"- {item}")
            if warnings:
                self.console.print("Warnings", style="bold yellow")
                for item in warnings:
                    self.console.print(f"- {item}")
            if review:
                self.console.print("Scientific decisions requiring approval", style="bold yellow")
                for item in review:
                    self.console.print(f"- {item}")
            return
        blocks: list[Text] = []
        if errors:
            blocks.append(Text("Validation errors", style="qf.error"))
            blocks.extend(Text(f"• {item}", style="red") for item in errors)
        if warnings:
            if blocks:
                blocks.append(Text(""))
            blocks.append(Text("Warnings", style="qf.warning"))
            blocks.extend(Text(f"• {item}", style="yellow") for item in warnings)
        if review:
            if blocks:
                blocks.append(Text(""))
            blocks.append(Text("Scientific decisions requiring approval", style="qf.warning"))
            blocks.extend(Text(f"• {item}", style="white") for item in review)
        self.console.print(
            Panel(
                Group(*blocks),
                title="Scientific review gate",
                title_align="left",
                border_style="yellow",
                box=box.ROUNDED,
            )
        )

    def method_result(self, result: Mapping[str, Any]) -> None:
        scientific = result.get("scientific", {})
        if isinstance(scientific, Mapping) and scientific:
            self.mapping(
                "Scientific classification",
                {
                    "Classification": scientific.get("classification", "unspecified"),
                    "Validation state": scientific.get("validation_state", "unspecified"),
                    "Converged": scientific.get("converged"),
                    "Calibrated": scientific.get("calibrated", False),
                    "Publication ready": scientific.get("publication_ready", False),
                },
                accent="magenta",
            )
        summary = result.get("summary", {})
        if isinstance(summary, Mapping):
            self.mapping("Scientific summary", summary)
        warnings = result.get("warnings", [])
        notes = result.get("notes", [])
        if warnings:
            self.review_panel(warnings=[str(item) for item in warnings])
        if notes and not self.options.quiet:
            body = "\n".join(f"• {item}" for item in notes)
            self.console.print(Panel(body, title="Interpretation notes", border_style="blue", box=box.ROUNDED))

    def success(self, message: str, *, details: Mapping[str, Any] | None = None) -> None:
        if self.options.quiet:
            return
        if self.options.plain:
            self.console.print(f"OK: {message}")
            if details:
                for key, value in details.items():
                    self.console.print(f"{self._label(key)}: {self._stringify(value)}")
            return
        body: list[Any] = [Text(f"✓ {message}", style="qf.success")]
        if details:
            lines = [Text.assemble((self._label(k) + ": ", "qf.teal"), (self._stringify(v), "white")) for k, v in details.items()]
            body.extend(lines)
        self.console.print(Panel(Group(*body), border_style="green", box=box.ROUNDED))

    def error(self, message: str, *, hint: str | None = None) -> None:
        if self.options.plain:
            self.console.print(f"ERROR: {message}")
            if hint:
                self.console.print(hint)
            return
        body = Text(message, style="qf.error")
        if hint:
            body.append(f"\n{hint}", style="qf.muted")
        self.console.print(Panel(body, title="QuantumForge stopped", border_style="red", box=box.ROUNDED))

    def json(self, payload: Any) -> None:
        self.console.print_json(json.dumps(payload, default=str))

    def _stringify(self, value: Any) -> str:
        if value is None:
            return "—"
        if isinstance(value, bool):
            return "yes" if value else "no"
        if isinstance(value, float):
            return f"{value:.6g}"
        if isinstance(value, (list, tuple, set)):
            return ", ".join(self._stringify(item) for item in value)
        if isinstance(value, Mapping):
            return json.dumps(value, sort_keys=True, default=str)
        return str(value)

    @staticmethod
    def _label(value: str) -> str:
        label = value.replace("_", " ").strip()
        return label[:1].upper() + label[1:] if label else label


ui = TerminalUI()
