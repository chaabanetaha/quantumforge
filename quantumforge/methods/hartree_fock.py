from __future__ import annotations

from itertools import combinations

import numpy as np

from quantumforge.methods.base import TeachingMethod
from quantumforge.models import MethodResult, PlotSpec


def _fermion_sign(state: int, orbital: int) -> int:
    return -1 if (state & ((1 << orbital) - 1)).bit_count() % 2 else 1


def _apply_hop(state: int, src: int, dst: int):
    if not (state >> src) & 1 or (state >> dst) & 1:
        return None
    sign = _fermion_sign(state, src)
    removed = state ^ (1 << src)
    sign *= _fermion_sign(removed, dst)
    return removed | (1 << dst), sign


def exact_dimer_energy(t: float, u: float, delta: float) -> float:
    basis = [sum(1 << i for i in occ) for occ in combinations(range(4), 2)]
    index = {s: i for i, s in enumerate(basis)}
    h = np.zeros((len(basis), len(basis)))
    for i, state in enumerate(basis):
        n0u, n0d, n1u, n1d = [(state >> q) & 1 for q in range(4)]
        h[i, i] += 0.5 * delta * (n0u + n0d - n1u - n1d) + u * (n0u * n0d + n1u * n1d)
        for src, dst in [(0, 2), (2, 0), (1, 3), (3, 1)]:
            hopped = _apply_hop(state, src, dst)
            if hopped:
                new_state, sign = hopped
                h[index[new_state], i] += -t * sign
    return float(np.linalg.eigvalsh(h)[0])


def uhf_dimer(t: float, u: float, delta: float, seed_m: float, damping: float):
    n_up = np.array([0.5 + seed_m, 0.5 - seed_m], dtype=float)
    n_dn = np.array([0.5 - seed_m, 0.5 + seed_m], dtype=float)
    eig_sum = 0.0
    for iteration in range(5000):
        h_up = np.array([[delta / 2 + u * n_dn[0], -t], [-t, -delta / 2 + u * n_dn[1]]])
        h_dn = np.array([[delta / 2 + u * n_up[0], -t], [-t, -delta / 2 + u * n_up[1]]])
        e_up, c_up = np.linalg.eigh(h_up)
        e_dn, c_dn = np.linalg.eigh(h_dn)
        target_up = np.abs(c_up[:, 0]) ** 2
        target_dn = np.abs(c_dn[:, 0]) ** 2
        new_up = (1 - damping) * n_up + damping * target_up
        new_dn = (1 - damping) * n_dn + damping * target_dn
        if max(np.max(np.abs(new_up - n_up)), np.max(np.abs(new_dn - n_dn))) < 1e-11:
            n_up, n_dn = new_up, new_dn
            eig_sum = e_up[0] + e_dn[0]
            break
        n_up, n_dn = new_up, new_dn
    energy = eig_sum - u * float(np.dot(n_up, n_dn))
    staggered_m = float(0.5 * ((n_up[0] - n_dn[0]) - (n_up[1] - n_dn[1])))
    return float(energy), staggered_m, iteration + 1


class HartreeFockHubbardMethod(TeachingMethod):
    slug = "hartree_fock_hubbard"
    title = "Hartree–Fock on the Hubbard dimer"
    category = "Many-body quantum mechanics"
    laptop_note = "Two-site unrestricted Hartree–Fock plus exact diagonalization; negligible memory use."
    default_parameters = {"u_min": 0.0, "u_max": 10.0, "u_points": 51, "hopping": 1.0, "site_bias": 0.0, "seed_magnetization": 0.02, "damping": 0.35}

    def run(self, parameters):
        p = self.merged_parameters(parameters)
        us = np.linspace(float(p["u_min"]), float(p["u_max"]), int(p["u_points"]))
        t, delta = float(p["hopping"]), float(p["site_bias"])
        hf, exact, mags, iters = [], [], [], []
        for u in us:
            e, m, niter = uhf_dimer(t, float(u), delta, float(p["seed_magnetization"]), float(p["damping"]))
            hf.append(e)
            exact.append(exact_dimer_energy(t, float(u), delta))
            mags.append(m)
            iters.append(niter)
        correlation = np.asarray(exact) - np.asarray(hf)
        return MethodResult(
            method=self.slug,
            title=self.title,
            summary={"largest_absolute_hf_error": float(np.max(np.abs(correlation))), "hopping": t, "site_bias": delta},
            data={"U": us.tolist(), "hf_energy": hf, "exact_energy": exact, "exact_minus_hf": correlation.tolist(), "staggered_magnetization": mags, "iterations": iters},
            plots=[
                PlotSpec("line", "U", ["hf_energy", "exact_energy"], "Hartree–Fock versus exact dimer energy", "U/t", "Energy/t"),
                PlotSpec("line", "U", ["staggered_magnetization"], "Broken-symmetry Hartree–Fock", "U/t", "Staggered magnetization"),
            ],
            notes=["The two-body interaction is replaced by a self-consistent one-particle Fock problem.", "Exact diagonalization exposes the missing correlation energy and possible artificial symmetry breaking."],
            warnings=["This is lattice Hartree–Fock, not an ab-initio Gaussian-orbital calculation."],
        )
