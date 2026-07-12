from __future__ import annotations

import math

import numpy as np

from quantumforge.methods.heisenberg_mc import MonteCarloHeisenbergSphericalMethod
from quantumforge.methods.monte_carlo_nd import MonteCarloIsingNDMethod
from quantumforge.methods.spin_mc_core import color_masks, random_unit_vectors


def test_spherical_vectors_are_unit_length():
    rng = np.random.default_rng(3)
    vectors = random_unit_vectors((12, 8), rng)
    assert np.allclose(np.linalg.norm(vectors, axis=-1), 1.0)


def test_simple_hexagonal_coloring_has_six_colors_in_3d():
    masks = color_masks((6, 6, 4), "simple_hexagonal")
    assert len(masks) == 6
    assert np.all(np.sum(np.stack(masks), axis=0) == 1)


def test_ising_nd_orders_at_low_temperature():
    method = MonteCarloIsingNDMethod()
    result = method.run({
        "dimension": 3,
        "lattice": "simple_hexagonal",
        "size_xy": 6,
        "size_z": 4,
        "j_xy_meV": 2.0,
        "j_z_meV": 2.0,
        "t_min_K": 5.0,
        "t_max_K": 250.0,
        "t_points": 4,
        "equilibration_sweeps": 30,
        "measurement_sweeps": 50,
        "sample_every": 2,
        "seed": 1,
    })
    m = result.data["absolute_magnetization"]
    assert m[0] > m[-1]
    assert 0.0 <= min(m) <= max(m) <= 1.0


def test_heisenberg_spherical_runs_and_is_finite():
    method = MonteCarloHeisenbergSphericalMethod()
    result = method.run({
        "dimension": 3,
        "lattice": "simple_hexagonal",
        "size_xy": 5,
        "size_z": 4,
        "j_xy_meV": 2.0,
        "j_z_meV": 2.0,
        "uniaxial_anisotropy_meV": 0.1,
        "field_z_meV": 0.0,
        "t_min_K": 5.0,
        "t_max_K": 250.0,
        "t_points": 4,
        "equilibration_sweeps": 30,
        "measurement_sweeps": 50,
        "sample_every": 2,
        "seed": 2,
        "initial_state": "ferromagnetic",
    })
    m = result.data["magnetization_magnitude"]
    assert m[0] > m[-1]
    assert all(math.isfinite(x) for x in result.data["energy_meV_spin"])
    assert all(0.0 <= x <= 1.0 for x in result.data["acceptance"])
