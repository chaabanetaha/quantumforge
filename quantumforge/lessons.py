from __future__ import annotations

LESSONS = {
"born_oppenheimer": r"""
## Born–Oppenheimer approximation

The molecular Hamiltonian contains electronic and nuclear kinetic energies. Because nuclei are much heavier, the electronic problem is first solved at fixed nuclear coordinates $R$:

$$\hat H_e(R)\psi_i(r;R)=E_i(R)\psi_i(r;R).$$

Adding nuclear repulsion gives a potential-energy surface on which nuclei move. The approximation neglects nonadiabatic derivative couplings between electronic surfaces. It is strongest when electronic energy gaps are large and nuclear motion is slow; it can fail near conical intersections, charge transfer, and electronically excited dynamics.

**Validation:** converge the electronic solver at every geometry and check that the selected electronic state remains continuous along the path.
""",
"mean_field_ising": r"""
## Mean-field theory

Interactions with neighboring spins are replaced by an average field. For the normalized Ising model used here,

$$m=\tanh\left(\frac{T_c m+h}{T}\right).$$

This converts a many-body statistical problem into a scalar fixed-point problem. It captures spontaneous symmetry breaking but neglects spatial fluctuations and critical correlations. Compare it with the Monte Carlo module to see the difference.
""",
"hartree_fock_hubbard": r"""
## Hartree–Fock approximation

A Slater determinant enforces fermionic antisymmetry. The two-body interaction is decoupled into self-consistent one-particle Hartree and exchange fields. In the Hubbard dimer, unrestricted HF replaces $U n_{i\uparrow}n_{i\downarrow}$ by spin-dependent average occupations.

HF has exact exchange for its determinant but no dynamical correlation. Broken-symmetry solutions may lower the energy while violating the symmetry of the exact finite system. The exact-dimer curve in this lesson provides a direct error reference.
""",
"dft_ladder": r"""
## Density-functional approximation ladder

Kohn–Sham DFT maps interacting electrons to noninteracting orbitals reproducing the density. The unknown exchange-correlation functional is approximated:

- **LDA:** depends on $n(\mathbf r)$.
- **GGA:** adds $\nabla n$.
- **meta-GGA:** also uses kinetic-energy density $\tau$ or $\nabla^2n$.
- **Hybrid:** mixes a fraction of nonlocal Fock exchange with semilocal exchange.
- **DFT+U:** adds an occupation-dependent correction for selected localized orbitals.

The built-in experiment exposes these ingredients on one model density. It deliberately does not label its gradient/meta/hybrid proxies as PBE, SCAN, or PBE0. Use the PySCF or GPAW adapter for named production functionals.
""",
"pseudopotential": r"""
## Pseudopotentials

Core electrons oscillate rapidly and are often chemically inert. A pseudopotential removes the singular core potential and replaces valence wavefunctions by smoother pseudo-wavefunctions, reducing basis requirements.

Transferability must be tested across oxidation states, bonding environments, spin states, and reference configurations. Important families include norm-conserving, ultrasoft, and PAW datasets.
""",
"paw_reconstruction": r"""
## Projector augmented-wave method

PAW relates a smooth auxiliary state to an all-electron state:

$$|\psi\rangle=|\tilde\psi\rangle+\sum_i\left(|\phi_i\rangle-|\tilde\phi_i\rangle\right)\langle\tilde p_i|\tilde\psi\rangle.$$

Smooth states are efficient on grids or plane waves, while localized augmentation corrections recover nodal all-electron behavior. The built-in lesson uses one projector; production PAW uses multiple atoms, angular-momentum channels, compensation charges, and carefully generated datasets.
""",
"tight_binding_ssh": r"""
## Tight binding

Tight binding projects the Hamiltonian onto localized orbitals and parameterizes onsite energies and hoppings. The SSH Bloch Hamiltonian is

$$H(k)=\begin{pmatrix}0&t_1+t_2e^{-ik}\\t_1+t_2e^{ik}&0\end{pmatrix}.$$

It is extremely fast and interpretable, but its predictive power depends on the orbital basis and parameter calibration. It is useful for band topology, model magnetism, transport, and rapid scans.
""",
"kkr_cpa": r"""
## KKR and coherent-potential approximation

KKR treats propagation as multiple scattering and obtains observables from Green functions. A schematic scattering-path operator is

$$\tau(E)=\left[t(E)^{-1}-G^0(E)\right]^{-1}.$$

CPA replaces a substitutionally disordered alloy by a coherent medium chosen so that the average excess single-site scattering vanishes. It is efficient for random alloys but misses local-environment and short-range-order effects unless extended.

The built-in solver is a scalar Bethe-lattice analogue. AkaiKKR is the intended real KKR-CPA backend.
""",
"dmft_hubbard_i": r"""
## Dynamical mean-field theory

DMFT approximates the lattice self-energy as local but frequency dependent and maps the lattice to a self-consistent quantum impurity problem. Unlike static mean field, it can represent Hubbard bands and quasiparticle renormalization.

Hubbard-I uses the atomic-limit impurity self-energy. It is cheap and produces split Hubbard bands, but misses the low-temperature coherent metallic peak and Kondo physics. Research DMFT requires a stronger impurity solver and careful convergence in bath, frequency grid, temperature, and analytic continuation.
""",
"monte_carlo_ising": r"""
## Monte Carlo

Metropolis Monte Carlo proposes configurations and accepts them with probability $\min(1,e^{-\beta\Delta E})$, sampling the Boltzmann distribution. It includes spatial fluctuations absent from mean-field theory.

Reliable estimates require equilibration, independent random seeds, autocorrelation analysis, finite-size scaling, and uncertainty bars. This module prioritizes interactive runtime rather than precision critical exponents.
""",
"molecular_dynamics_lj": r"""
## Molecular dynamics

Classical MD integrates Newton's equations. Velocity Verlet updates position and velocity while preserving the symplectic structure better than generic explicit integrators.

The lesson uses Lennard–Jones forces. In Born–Oppenheimer MD, each step instead obtains forces from a converged electronic ground state. Always converge time step, cell size, cutoff, thermostat/barostat settings, and simulation duration.
""",
}
