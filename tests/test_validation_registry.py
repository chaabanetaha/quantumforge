from quantumforge.validation import BENCHMARKS, get_benchmark


def test_frozen_validation_registry_contains_five_material_classes():
    assert set(BENCHMARKS) == {"h2o", "si", "fe", "srtio3", "mnas"}
    assert get_benchmark("SrTiO3").id == "srtio3"
    assert all(item.status == "frozen_specification" for item in BENCHMARKS.values())


def test_all_reference_observables_have_sources():
    for benchmark in BENCHMARKS.values():
        for observable in benchmark.observables:
            assert observable.source


def test_benchmark_structures_are_installed_resources():
    for benchmark in BENCHMARKS.values():
        assert benchmark.resolve_structure().exists()
