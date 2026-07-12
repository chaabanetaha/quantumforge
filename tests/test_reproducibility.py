import json
from pathlib import Path

from quantumforge.environment import export_environment
from quantumforge.registry import get_method
from quantumforge.runstore import save_run, verify_run


def test_verify_run_detects_tampering(tmp_path: Path):
    method = get_method("tight_binding_ssh")
    parameters = method.merged_parameters({"k_points": 40, "energy_points": 50})
    result = method.run(parameters).to_dict()
    run = save_run(method.slug, parameters, result, root=tmp_path)
    assert verify_run(run)["ok"] is True
    (run / "result.json").write_text("{}", encoding="utf-8")
    report = verify_run(run)
    assert report["ok"] is False
    assert any("Checksum mismatch" in item for item in report["errors"])


def test_environment_export_is_hashed(tmp_path: Path):
    path = export_environment(tmp_path / "environment.json")
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["quantumforge_version"] == "1.0.0"
    assert len(payload["record_sha256"]) == 64
