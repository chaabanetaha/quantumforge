import numpy as np
from quantumforge.methods.spin_lattice_mc import MnAsSpinLatticeMonteCarloMethod, _pair_exchange


def test_pair_exchange_states():
    ti = np.array([1, 1, -1, -1])
    tj = np.array([1, -1, -1, 1])
    out = _pair_exchange(ti, tj, 10.0, -3.0, 2.0)
    assert np.allclose(out, [10.0, 2.0, -3.0, 2.0])


def test_spin_lattice_smoke():
    result=MnAsSpinLatticeMonteCarloMethod().run({
        'size_xy':4,'size_z':3,'t_points':4,
        'equilibration_sweeps':4,'measurement_sweeps':8,'sample_every':2,
        'seed':3,
    })
    assert result.summary['sites']==48
    assert len(result.data['temperature_K'])==4
    assert all(0.0 <= x <= 1.0 for x in result.data['hexagonal_fraction'])
