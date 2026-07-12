from __future__ import annotations

import numpy as np

from quantumforge.methods.base import TeachingMethod
from quantumforge.models import MethodResult, PlotSpec


def lj_forces(positions: np.ndarray, box: float, cutoff: float):
    n = len(positions)
    forces = np.zeros_like(positions)
    potential = 0.0
    virial = 0.0
    cutoff2 = cutoff * cutoff
    inv_rc2 = 1.0 / cutoff2
    shift = 4.0 * (inv_rc2**6 - inv_rc2**3)
    for i in range(n - 1):
        dr = positions[i] - positions[i + 1 :]
        dr -= box * np.rint(dr / box)
        r2 = np.sum(dr * dr, axis=1)
        valid = (r2 < cutoff2) & (r2 > 1e-12)
        if not np.any(valid):
            continue
        drv, r2v = dr[valid], r2[valid]
        inv2 = 1.0 / r2v
        inv6 = inv2**3
        scalar = 24.0 * inv2 * inv6 * (2.0 * inv6 - 1.0)
        fij = scalar[:, None] * drv
        forces[i] += np.sum(fij, axis=0)
        valid_indices = np.where(valid)[0] + i + 1
        for local, j in enumerate(valid_indices):
            forces[j] -= fij[local]
        potential += float(np.sum(4.0 * (inv6**2 - inv6) - shift))
        virial += float(np.sum(np.einsum("ij,ij->i", drv, fij)))
    return forces, potential, virial


class MolecularDynamicsLJMethod(TeachingMethod):
    slug = "molecular_dynamics_lj"
    title = "Lennard–Jones molecular dynamics"
    category = "Atomistic simulation"
    laptop_note = "Small 2D N² force loop with velocity-Verlet integration."
    default_parameters = {"particles": 25, "density": 0.65, "temperature": 0.8, "time_step": 0.004, "steps": 1800, "sample_every": 10, "cutoff": 2.5, "seed": 11}

    def run(self, parameters):
        p = self.merged_parameters(parameters)
        n = int(p["particles"])
        side = int(np.ceil(np.sqrt(n)))
        box = np.sqrt(n / float(p["density"]))
        grid = np.linspace(0, box, side, endpoint=False) + box / (2 * side)
        positions = np.array([(x, y) for x in grid for y in grid], dtype=float)[:n]
        rng = np.random.default_rng(int(p["seed"]))
        velocities = rng.normal(0.0, np.sqrt(float(p["temperature"])), size=(n, 2))
        velocities -= velocities.mean(axis=0)
        current_temp = np.sum(velocities**2) / (2 * n - 2)
        velocities *= np.sqrt(float(p["temperature"]) / current_temp)
        dt, cutoff = float(p["time_step"]), min(float(p["cutoff"]), box / 2.0 - 1e-6)
        forces, potential, _ = lj_forces(positions, box, cutoff)
        times, kinetic_hist, potential_hist, total_hist, temp_hist = [], [], [], [], []
        snapshots = []
        for step in range(int(p["steps"]) + 1):
            if step % int(p["sample_every"]) == 0:
                kinetic = 0.5 * float(np.sum(velocities**2))
                temp = 2.0 * kinetic / (2 * n - 2)
                times.append(step * dt)
                kinetic_hist.append(kinetic / n)
                potential_hist.append(potential / n)
                total_hist.append((kinetic + potential) / n)
                temp_hist.append(temp)
                if len(snapshots) < 8:
                    snapshots.append(positions.copy().tolist())
            velocities += 0.5 * dt * forces
            positions = (positions + dt * velocities) % box
            new_forces, potential, _ = lj_forces(positions, box, cutoff)
            velocities += 0.5 * dt * new_forces
            forces = new_forces
        drift = float(total_hist[-1] - total_hist[0])
        return MethodResult(
            method=self.slug,
            title=self.title,
            summary={"particles": n, "box_length": float(box), "mean_temperature": float(np.mean(temp_hist)), "energy_drift_per_particle": drift},
            data={"time": times, "kinetic_per_particle": kinetic_hist, "potential_per_particle": potential_hist, "total_energy_per_particle": total_hist, "instantaneous_temperature": temp_hist, "snapshots": snapshots, "final_positions": positions.tolist()},
            plots=[
                PlotSpec("line", "time", ["kinetic_per_particle", "potential_per_particle", "total_energy_per_particle"], "Velocity-Verlet energy history", "Time", "Energy per particle"),
                PlotSpec("line", "time", ["instantaneous_temperature"], "Kinetic temperature", "Time", "Temperature"),
            ],
            notes=["Born–Oppenheimer molecular dynamics would obtain forces from an electronic calculation; this lesson uses the classical Lennard–Jones potential.", "Velocity Verlet is time reversible and symplectic, but the time step must still be converged."],
        )
