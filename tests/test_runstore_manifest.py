import json
from pathlib import Path

from quantumforge.runstore import save_run


def test_runstore_writes_atomic_manifest_and_project_record(tmp_path: Path):
    result = {
        "summary": {"value": 1.0},
        "scientific": {
            "classification": "teaching_model",
            "validation_state": "demonstration",
            "review_status": "not_required",
            "computed": True,
            "converged": None,
            "calibrated": False,
            "limitations": [],
            "review_gates": [],
            "references": [],
            "evidence": [],
        },
    }
    path = save_run(
        "demo",
        {"x": 1},
        result,
        root=tmp_path / "runs",
        name="demo-run",
        project_root=tmp_path,
    )
    manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["scientific"]["classification"] == "teaching_model"
    assert {item["name"] for item in manifest["artifacts"]} == {"input.yaml", "provenance.json", "result.json"}
    assert (tmp_path / ".quantumforge" / "project.db").exists()
