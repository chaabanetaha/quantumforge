from pathlib import Path

from quantumforge.doctor import run_doctor


def test_doctor_returns_structured_report(tmp_path: Path):
    report = run_doctor(tmp_path)
    assert report["schema_version"] == "1.0"
    assert report["workspace"] == str(tmp_path.resolve())
    assert any(item["id"] == "python_version" for item in report["diagnostics"])
    assert {item["backend_id"] for item in report["backends"]} == {"pyscf", "gpaw", "akaikkr", "triqs"}
