from quantumforge.backend_manager import Capability, preflight, reports


def test_backend_reports_have_capabilities_and_checks():
    items = reports()
    assert {item.backend_id for item in items} == {"pyscf", "gpaw", "akaikkr", "triqs"}
    assert all(item.checks for item in items)
    assert any(Capability.PERIODIC_DFT.value in item.capabilities for item in items)


def test_preflight_reports_missing_or_available_capability():
    checks = preflight([Capability.PERIODIC_DFT, Capability.MOLECULAR_HF])
    assert len(checks) == 2
    assert all(check.id.startswith("capability_") for check in checks)
