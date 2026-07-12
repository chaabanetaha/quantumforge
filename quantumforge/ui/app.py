from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Iterable

import matplotlib.pyplot as plt
import streamlit as st
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from quantumforge import __version__
from quantumforge.backend_manager import reports as backend_reports
from quantumforge.backends import all_statuses
from quantumforge.doctor import run_doctor
from quantumforge.projectdb import ProjectDatabase, project_database_path
from quantumforge.lessons import LESSONS
from quantumforge.registry import METHODS
from quantumforge.runstore import save_run
from quantumforge.study import build_study_plan, inspect_structure
from quantumforge.study.periodic import ATOMIC_NUMBERS, INITIAL_MAGMOMS
from quantumforge.ui.material_builder import (
    ACTINIDES,
    CATEGORY_COLORS,
    LANTHANIDES,
    available_prototypes,
    build_structure_from_sites,
    editable_site_rows,
    element_category,
    emt_unsupported_elements,
    execution_bundle,
    formula,
    periodic_rows,
    periodic_table_html,
    prototype_by_key,
    run_emt_preview,
    run_gpaw_pilot,
    structure_figure,
    structure_from_upload,
    structure_to_cif,
    suggested_lattice,
    write_structure_temp,
)

st.set_page_config(
    page_title="QuantumForge Studio",
    page_icon="⚛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

ASSET_DIR = Path(__file__).parent / "assets"
LOGO_PATH = ASSET_DIR / "quantumforge_pixel_logo.png"

PAGES = {
    "Home": "🏠",
    "Material Builder": "🧱",
    "DFT Studio": "⚛️",
    "Monte Carlo Lab": "🎲",
    "Model Laboratory": "🧪",
    "Results & Runs": "📊",
    "Backends": "🔌",
    "System & Projects": "🩺",
    "Documentation": "📚",
}

MC_METHODS = [
    "monte_carlo_ising",
    "monte_carlo_ising_nd",
    "monte_carlo_heisenberg_spherical",
    "mnas_spin_lattice_mc",
]
MODEL_METHODS = [slug for slug in METHODS if slug not in MC_METHODS]


def _inject_theme() -> None:
    st.markdown(
        """
<style>
:root {
  --qf-bg:#07111f; --qf-bg2:#0b1829; --qf-card:#10233a;
  --qf-card2:#132a45; --qf-cyan:#22d3ee; --qf-blue:#4f7cff;
  --qf-violet:#9b7bff; --qf-text:#eaf2ff; --qf-muted:#9fb1c8;
  --qf-green:#34d399; --qf-amber:#fbbf24; --qf-red:#fb7185;
}
.stApp {
  background:
    radial-gradient(circle at 92% 2%, rgba(34,211,238,.10), transparent 24%),
    radial-gradient(circle at 10% 92%, rgba(155,123,255,.09), transparent 26%),
    linear-gradient(180deg,var(--qf-bg),var(--qf-bg2));
}
[data-testid="stHeader"] {background:rgba(7,17,31,.66);backdrop-filter:blur(12px);}
[data-testid="stSidebar"] {
  background:linear-gradient(180deg,#081423 0%,#0c1b2d 100%);
  border-right:1px solid rgba(148,163,184,.13);
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {color:var(--qf-muted);}
.block-container {padding-top:1.25rem;max-width:1500px;}
.qf-hero {
  padding:1.45rem 1.55rem;border:1px solid rgba(34,211,238,.22);
  border-radius:24px;background:linear-gradient(130deg,rgba(16,35,58,.96),rgba(12,27,46,.92));
  box-shadow:0 22px 65px rgba(0,0,0,.28);margin-bottom:1.1rem;position:relative;overflow:hidden;
}
.qf-hero:after {content:"";position:absolute;width:240px;height:240px;border-radius:50%;right:-80px;top:-120px;background:rgba(34,211,238,.12);filter:blur(5px);}
.qf-title {font-size:2.25rem;font-weight:850;letter-spacing:-.04em;color:var(--qf-text);margin:0;}
.qf-title span {background:linear-gradient(90deg,var(--qf-cyan),#7dd3fc,var(--qf-violet));-webkit-background-clip:text;color:transparent;}
.qf-subtitle {color:var(--qf-muted);font-size:1rem;max-width:920px;margin:.45rem 0 0;}
.qf-badge {display:inline-block;padding:.28rem .62rem;margin:.68rem .35rem 0 0;border-radius:999px;background:rgba(34,211,238,.09);border:1px solid rgba(34,211,238,.28);color:#b7f4ff;font-size:.76rem;}
.qf-card {height:100%;padding:1rem 1.05rem;border:1px solid rgba(148,163,184,.14);border-radius:17px;background:linear-gradient(145deg,rgba(16,35,58,.78),rgba(12,28,47,.72));box-shadow:0 12px 35px rgba(0,0,0,.17);}
.qf-card h3 {margin:.05rem 0 .4rem;color:#f7fbff;font-size:1.03rem;}
.qf-card p {color:var(--qf-muted);font-size:.88rem;margin:0;line-height:1.55;}
.qf-kicker {font-size:.73rem;letter-spacing:.14em;text-transform:uppercase;color:var(--qf-cyan);font-weight:750;}
.qf-review {padding:.8rem 1rem;border-left:4px solid var(--qf-amber);background:rgba(251,191,36,.08);border-radius:10px;margin:.35rem 0;}
.qf-ok {padding:.8rem 1rem;border-left:4px solid var(--qf-green);background:rgba(52,211,153,.08);border-radius:10px;margin:.35rem 0;}
.qf-stage {padding:.78rem .9rem;border:1px solid rgba(148,163,184,.13);border-radius:13px;background:rgba(16,35,58,.60);margin:.35rem 0;}
.qf-stage b {color:#eaf7ff;}
div[data-testid="stMetric"] {background:linear-gradient(145deg,rgba(16,35,58,.80),rgba(12,28,47,.72));border:1px solid rgba(148,163,184,.14);padding:.7rem;border-radius:14px;}
div[data-testid="stExpander"] {border:1px solid rgba(34,211,238,.14);border-radius:14px;background:rgba(16,35,58,.42);}
.stButton > button {border-radius:12px;font-weight:700;}
.stButton > button[kind="primary"] {background:linear-gradient(135deg,#0891b2,#4f7cff 58%,#8b5cf6);border:none;box-shadow:0 8px 24px rgba(79,124,255,.22);}
.stDownloadButton > button {border-radius:12px;}
[data-testid="stDataFrame"] {border:1px solid rgba(148,163,184,.14);border-radius:14px;overflow:hidden;}
hr {border-color:rgba(148,163,184,.13)!important;}
</style>
""",
        unsafe_allow_html=True,
    )


def _hero(title: str, subtitle: str, badges: Iterable[str] = ()) -> None:
    badge_html = "".join(f'<span class="qf-badge">{item}</span>' for item in badges)
    st.markdown(
        f"""
<div class="qf-hero">
  <div class="qf-kicker">QuantumForge Studio · v{__version__}</div>
  <div class="qf-title">{title}</div>
  <div class="qf-subtitle">{subtitle}</div>
  {badge_html}
</div>
""",
        unsafe_allow_html=True,
    )


def _safe_name(text: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "-", text).strip("-")
    return cleaned or "material"


def _sync_material_multiselect() -> None:
    st.session_state["material_selection"] = list(
        st.session_state.get("material_elements_widget", [])
    )


def _toggle_element(symbol: str) -> None:
    selected = list(st.session_state.get("material_selection", []))
    if symbol in selected:
        selected.remove(symbol)
    else:
        selected.append(symbol)
        selected.sort(key=lambda item: ATOMIC_NUMBERS[item])
    st.session_state["material_selection"] = selected
    st.session_state["material_elements_pending"] = list(selected)


def _render_element_buttons() -> list[str]:
    symbols = sorted(ATOMIC_NUMBERS, key=ATOMIC_NUMBERS.get)
    st.session_state.setdefault("material_selection", [])

    pending = st.session_state.pop("material_elements_pending", None)
    if pending is not None:
        st.session_state["material_elements_widget"] = list(pending)
    elif "material_elements_widget" not in st.session_state:
        st.session_state["material_elements_widget"] = list(st.session_state["material_selection"])

    selected = st.multiselect(
        "Selected chemical components",
        options=symbols,
        key="material_elements_widget",
        on_change=_sync_material_multiselect,
        placeholder="Choose elements here or click the periodic table",
        help="Element selection does not assign oxidation state, charge, magnetic order, or Hubbard U.",
    )
    selected = list(selected)
    st.session_state["material_selection"] = selected

    with st.expander("Interactive periodic table", expanded=True):
        for row in periodic_rows():
            cols = st.columns(18, gap="small")
            for index, symbol in enumerate(row):
                if symbol is None:
                    cols[index].write("")
                    continue
                if cols[index].button(
                    symbol,
                    key=f"element-{symbol}",
                    type="primary" if symbol in selected else "secondary",
                    help=f"{symbol} · Z={ATOMIC_NUMBERS[symbol]} · {element_category(symbol)}",
                    use_container_width=True,
                ):
                    _toggle_element(symbol)
                    st.rerun()
        st.caption("Lanthanides")
        cols = st.columns(15, gap="small")
        for index, symbol in enumerate(LANTHANIDES):
            if cols[index].button(symbol, key=f"element-lanth-{symbol}", type="primary" if symbol in selected else "secondary", use_container_width=True):
                _toggle_element(symbol)
                st.rerun()
        st.caption("Actinides")
        cols = st.columns(15, gap="small")
        for index, symbol in enumerate(ACTINIDES):
            if cols[index].button(symbol, key=f"element-act-{symbol}", type="primary" if symbol in selected else "secondary", use_container_width=True):
                _toggle_element(symbol)
                st.rerun()
        st.markdown(periodic_table_html(selected), unsafe_allow_html=True)
        legend = " · ".join(
            f'<span style="color:{color}">■</span> {label.replace("-", " ")}'
            for label, color in CATEGORY_COLORS.items() if label != "unknown"
        )
        st.markdown(legend, unsafe_allow_html=True)
    return selected


def _display_inspection(structure):
    report = inspect_structure(structure)
    metrics = st.columns(5)
    metrics[0].metric("Formula", report.formula)
    metrics[1].metric("Atoms", report.atom_count)
    metrics[2].metric("Dimensionality", report.dimensionality_label)
    metrics[3].metric("Starting k-mesh", "×".join(map(str, report.estimated_kmesh)) if report.estimated_kmesh else "N/A")
    metrics[4].metric("Laptop profile", report.laptop_profile)
    for item in report.validation_errors:
        st.error(item)
    if report.review_required:
        st.markdown("#### Scientific review gates")
        for item in report.review_required:
            st.markdown(f'<div class="qf-review">⚠ {item}</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="qf-ok">✓ No chemistry-specific review gate was inferred. Numerical convergence is still mandatory.</div>', unsafe_allow_html=True)
    if report.validation_warnings:
        with st.expander("Inspection warnings"):
            for item in report.validation_warnings:
                st.write(f"• {item}")
    return report


def _render_home() -> None:
    _hero(
        "From <span>structure</span> to reproducible physics",
        "A laptop-first environment for crystal construction, validated DFT planning, Monte Carlo simulation, reduced-model teaching, and auditable scientific results.",
        ["Material-first", "DFT workflows", "Monte Carlo", "Reproducible runs"],
    )
    statuses = all_statuses()
    available = sum(1 for item in statuses if item.available)
    metrics = st.columns(4)
    metrics[0].metric("Built-in methods", len(METHODS))
    metrics[1].metric("Monte Carlo engines", len(MC_METHODS))
    metrics[2].metric("Research backends online", f"{available}/{len(statuses)}")
    metrics[3].metric("Current material", formula(st.session_state["qf_structure"]) if st.session_state.get("qf_structure") else "Not selected")

    st.subheader("Scientific workspaces")
    cards = st.columns(4)
    content = [
        ("🧱 Material Builder", "Select elements, choose a crystallographic prototype, edit every atomic site, inspect geometry, and export CIF."),
        ("⚛️ DFT Studio", "Plan convergence, relaxation, ground-state, DOS/PDOS, band, magnetic, DFT+U, and SOC workflows."),
        ("🎲 Monte Carlo Lab", "Run Ising, anisotropic 2D/3D Ising, spherical Heisenberg, and coupled MnAs spin–structure models."),
        ("📊 Results & Runs", "Inspect saved calculations, provenance, output files, warnings, and reproducibility records."),
    ]
    for col, (title, body) in zip(cards, content, strict=True):
        with col:
            st.markdown(f'<div class="qf-card"><h3>{title}</h3><p>{body}</p></div>', unsafe_allow_html=True)

    st.subheader("Recommended sequence")
    sequence = [
        "1. Build or upload a material and validate all atomic sites.",
        "2. Open DFT Studio to generate a convergence-aware calculation plan.",
        "3. Use Monte Carlo Lab only after a spin Hamiltonian and exchange parameters are justified.",
        "4. Save results with provenance and compare against independent literature or experiment.",
    ]
    for item in sequence:
        st.markdown(f'<div class="qf-stage">{item}</div>', unsafe_allow_html=True)


def _render_material_builder() -> None:
    _hero(
        "Material <span>Builder</span>",
        "Create a crystal from the periodic table or upload an existing structure. Every crystallographic site remains visible and editable.",
        ["Periodic table", "Prototype library", "All-site coordinates", "CIF export"],
    )
    mode = st.radio("Input mode", ["Build from periodic table", "Upload structure file"], horizontal=True)

    if mode == "Build from periodic table":
        selected = _render_element_buttons()
        if not selected:
            st.info("Select at least one element to unlock crystallographic prototypes.")
            return

        st.subheader("Choose a crystallographic prototype")
        prototypes = available_prototypes(len(selected))
        prototype_key = st.selectbox(
            "Crystal structure",
            options=[item.key for item in prototypes],
            format_func=lambda key: f"{prototype_by_key(key).name} · {prototype_by_key(key).stoichiometry} · {prototype_by_key(key).space_group}",
        )
        prototype = prototype_by_key(prototype_key)
        st.caption(prototype.description)

        role_symbols: dict[str, str] = {}
        role_cols = st.columns(len(prototype.roles))
        for index, role in enumerate(prototype.roles):
            default_index = min(index, len(selected) - 1)
            if role == "X" and "O" in selected:
                default_index = selected.index("O")
            role_symbols[role] = role_cols[index].selectbox(
                f"Element on {role} site", selected, index=default_index, key=f"role-{prototype_key}-{role}"
            )

        suggested = suggested_lattice(prototype_key, role_symbols)
        param_key = f"{prototype_key}-{'-'.join(role_symbols.values())}"
        cols = st.columns(3)
        a = cols[0].number_input("a (Å)", 0.5, 30.0, float(suggested["a"]), 0.01, key=f"a-{param_key}")
        c = cols[1].number_input("c (Å)", 0.5, 60.0, float(suggested["c"]), 0.01, key=f"c-{param_key}")
        cols[2].metric("Space group", prototype.space_group)
        st.caption("Suggested lattice values are geometric estimates—not predicted equilibrium parameters.")

        default_sites = editable_site_rows(prototype_key, role_symbols, a=float(a), c=float(c))
        st.subheader("Atomic sites and fractional coordinates")
        st.caption("All atoms are listed. Edit element, x, y, z, or occupancy before building the cell.")
        edited_sites = st.data_editor(
            default_sites,
            key=f"site-editor-{param_key}",
            use_container_width=True,
            hide_index=True,
            num_rows="fixed",
            disabled=["site", "role"],
            column_config={
                "site": st.column_config.TextColumn("Site"),
                "role": st.column_config.TextColumn("Role"),
                "element": st.column_config.SelectboxColumn("Element", options=selected, required=True),
                "x": st.column_config.NumberColumn("x (fractional)", format="%.6f"),
                "y": st.column_config.NumberColumn("y (fractional)", format="%.6f"),
                "z": st.column_config.NumberColumn("z (fractional)", format="%.6f"),
                "occupancy": st.column_config.NumberColumn("Occupancy", min_value=0.000001, max_value=1.0, step=0.01, format="%.4f"),
            },
        )
        if st.button("Build crystal", type="primary", use_container_width=True):
            try:
                rows = edited_sites.to_dict(orient="records") if hasattr(edited_sites, "to_dict") else list(edited_sites)
                structure = build_structure_from_sites(prototype_key, role_symbols, float(a), float(c), rows)
            except Exception as exc:
                st.error(f"Cannot build the edited structure: {exc}")
            else:
                st.session_state["qf_structure"] = structure
                st.session_state.pop("qf_plan", None)
                st.session_state.pop("qf_material_result", None)
                st.success(f"Built {formula(structure)} in the {prototype.name} prototype.")
    else:
        uploaded = st.file_uploader("Upload CIF, POSCAR/CONTCAR, VASP, XYZ, or extended XYZ", type=["cif", "vasp", "poscar", "xyz", "extxyz"])
        if uploaded is not None and st.button("Load structure", type="primary", use_container_width=True):
            try:
                st.session_state["qf_structure"] = structure_from_upload(uploaded.name, uploaded.getvalue())
                st.session_state.pop("qf_plan", None)
                st.session_state.pop("qf_material_result", None)
                st.success(f"Loaded {uploaded.name}")
            except Exception as exc:
                st.exception(exc)

    structure = st.session_state.get("qf_structure")
    if structure is None:
        return

    st.divider()
    st.subheader("Inspect the structure")
    left, right = st.columns([1.05, 0.95])
    with left:
        st.pyplot(structure_figure(structure), clear_figure=True)
    with right:
        _display_inspection(structure)
        if structure.cell_angstrom is not None:
            st.download_button("Download generated CIF", structure_to_cif(structure), f"{_safe_name(formula(structure))}.cif", "chemical/x-cif", use_container_width=True)
        with st.expander("Cartesian atomic coordinates"):
            rows = [
                {"site": i, "element": symbol, "x_A": pos[0], "y_A": pos[1], "z_A": pos[2]}
                for i, (symbol, pos) in enumerate(zip(structure.symbols, structure.positions_angstrom, strict=True), 1)
            ]
            st.dataframe(rows, hide_index=True, use_container_width=True)
    st.info("The material is now available in DFT Studio. Use the left navigation to create a validated DFT workflow.")


def _ensure_plan(structure, goal: str, profile: str, backend: str):
    project_root = Path.cwd() / "qforge_ui_projects" / _safe_name(formula(structure))
    source_path = write_structure_temp(structure, project_root)
    structure.source = str(source_path)
    return build_study_plan(structure, goal=goal, profile=profile, backend=backend, output_directory=project_root / "study")


def _render_plan(plan) -> None:
    payload = plan.to_dict()
    rows = [
        {"#": i, "stage": step.title, "backend": step.backend, "depends on": ", ".join(step.dependencies) or "—", "review gate": step.review_gate or "—"}
        for i, step in enumerate(plan.workflow, 1)
    ]
    st.dataframe(rows, hide_index=True, use_container_width=True)
    if plan.inspection.review_required:
        st.warning(f"{len(plan.inspection.review_required)} scientific approval item(s) remain unresolved.")
    with st.expander("Machine-readable study YAML"):
        st.code(yaml.safe_dump(payload, sort_keys=False, allow_unicode=True), language="yaml")
    structure = st.session_state.get("qf_structure")
    if structure is not None:
        st.download_button(
            "Download complete calculation bundle",
            execution_bundle(structure, payload),
            f"QuantumForge-{_safe_name(formula(structure))}-study.zip",
            "application/zip",
            use_container_width=True,
        )


def _render_dft_studio() -> None:
    _hero(
        "DFT <span>Studio</span>",
        "Plan and launch periodic electronic-structure calculations while keeping convergence, magnetism, Hubbard U, SOC, and provenance explicit.",
        ["Convergence", "SCF", "DOS/PDOS", "Bands", "Magnetism"],
    )
    structure = st.session_state.get("qf_structure")
    if structure is None:
        st.warning("No material is loaded. Open Material Builder, create or upload a structure, then return here.")
        st.markdown("**DFT workflow:** structure validation → convergence → relaxation → ground state → DOS/PDOS → bands → magnetic/SOC/correlation checks.")
        return

    report = inspect_structure(structure)
    st.subheader(f"Active material: {report.formula}")
    _display_inspection(structure)

    st.subheader("Workflow configuration")
    c1, c2, c3 = st.columns(3)
    goal = c1.selectbox("Scientific goal", ["electronic", "magnetic", "structural", "full", "auto"], index=0, key="dft-goal")
    profile = c2.selectbox("Compute profile", ["pilot", "laptop", "research"], index=1, key="dft-profile")
    backend = c3.selectbox("Preferred backend", ["auto", "GPAW + ASE", "PySCF"], key="dft-backend")
    if st.button("Generate validated DFT plan", type="primary", use_container_width=True):
        st.session_state["qf_plan"] = _ensure_plan(structure, goal, profile, backend)
        st.success("The dependency-ordered DFT plan has been generated.")
    plan = st.session_state.get("qf_plan")
    if plan is not None:
        _render_plan(plan)

    st.divider()
    st.subheader("Available execution modes")
    gpaw_report = next(item for item in backend_reports() if item.backend_id == "gpaw")
    gpaw_available = gpaw_report.usable
    ase_available = importlib.util.find_spec("ase") is not None
    emt_unsupported = emt_unsupported_elements(structure) if ase_available else []
    status_cols = st.columns(3)
    status_cols[0].metric("GPAW + ASE", "Available" if gpaw_available else "Not installed")
    status_cols[1].metric("ASE", "Available" if ase_available else "Not installed")
    status_cols[2].metric("Recommended k-mesh", "×".join(map(str, report.estimated_kmesh)) if report.estimated_kmesh else "N/A")

    modes = ["Core validation only"]
    if ase_available and not emt_unsupported:
        modes.append("ASE EMT pipeline smoke test")
    if gpaw_available:
        modes.append("GPAW PAW–PBE pilot")
    execution_mode = st.selectbox("Execution mode", modes, key="dft-execution-mode")
    if emt_unsupported:
        st.info("ASE EMT is hidden because it does not support: " + ", ".join(emt_unsupported) + ". This is a calculator limitation, not a structure error.")
    if not gpaw_available:
        failed = [check.message for check in gpaw_report.checks if not check.ok]
        st.info("Periodic DFT is disabled until GPAW, ASE, and GPAW datasets pass preflight. " + " ".join(failed))

    if execution_mode == "GPAW PAW–PBE pilot":
        suggested = [min(int(v), 4) for v in (report.estimated_kmesh or [2, 2, 2])]
        cols = st.columns(5)
        kx = cols[0].number_input("kx", 1, 10, suggested[0], key="dft-kx")
        ky = cols[1].number_input("ky", 1, 10, suggested[1], key="dft-ky")
        kz = cols[2].number_input("kz", 1, 10, suggested[2], key="dft-kz")
        spin = cols[3].checkbox("Spin polarized", value=report.likely_magnetic, key="dft-spin")
        cols[4].metric("XC", "PBE")
    else:
        kx = ky = kz = 1
        spin = False

    if st.button("Run selected DFT stage", type="primary", use_container_width=True):
        try:
            if execution_mode == "Core validation only":
                result = {
                    "result_class": "core validation",
                    "scientific": {
                        "classification": "unconverged_pilot",
                        "validation_state": "pilot",
                        "review_status": "required" if report.review_required else "not_required",
                        "computed": False,
                        "converged": False,
                        "calibrated": False,
                        "limitations": ["No electronic-structure calculation was executed."],
                        "review_gates": list(report.review_required),
                        "references": [],
                        "evidence": ["structure inspection"],
                        "publication_ready": False,
                    },
                    "formula": report.formula,
                    "atom_count": report.atom_count,
                    "minimum_distance_A": report.minimum_distance_angstrom,
                    "cell_volume_A3": report.cell_volume_angstrom3,
                    "estimated_kmesh": report.estimated_kmesh,
                    "validation_errors": report.validation_errors,
                    "review_required": report.review_required,
                }
            elif execution_mode == "ASE EMT pipeline smoke test":
                with st.spinner("Running ASE EMT smoke test…"):
                    result = run_emt_preview(structure)
            else:
                output = Path.cwd() / "qforge_ui_projects" / _safe_name(formula(structure)) / "gpaw-pilot"
                magmoms = {symbol: INITIAL_MAGMOMS.get(symbol, 1.0) for symbol in set(structure.symbols)}
                with st.spinner("Running GPAW PAW–PBE pilot…"):
                    result = run_gpaw_pilot(structure, output, (int(kx), int(ky), int(kz)), spin, magmoms)
            st.session_state["qf_material_result"] = result
            st.success("Execution completed.")
        except Exception as exc:
            st.exception(exc)

    result = st.session_state.get("qf_material_result")
    if result:
        _render_scalar_result(result, f"{_safe_name(formula(structure))}-dft-result.json")


def _plot_method_result(result: dict) -> None:
    for spec in result.get("plots", []):
        fig, ax = plt.subplots()
        x = result["data"][spec["x"]]
        if spec["kind"] == "bar":
            ax.bar(x, result["data"][spec["ys"][0]])
        else:
            for y_key in spec["ys"]:
                ax.plot(x, result["data"][y_key], label=y_key.replace("_", " "))
            if len(spec["ys"]) > 1:
                ax.legend()
        ax.set_title(spec["title"])
        ax.set_xlabel(spec["xlabel"])
        ax.set_ylabel(spec["ylabel"])
        ax.grid(True, alpha=.25)
        st.pyplot(fig, clear_figure=True)


def _render_scalar_result(result: dict, filename: str) -> None:
    summary = result.get("summary", result)
    scalar = [(k, v) for k, v in summary.items() if isinstance(v, (str, int, float, bool)) and k != "warning"]
    if scalar:
        cols = st.columns(min(4, len(scalar)))
        for i, (key, value) in enumerate(scalar):
            cols[i % len(cols)].metric(key.replace("_", " ").title(), value)
    _plot_method_result(result)
    for warning in result.get("warnings", []):
        st.warning(warning)
    if result.get("warning"):
        st.warning(result["warning"])
    with st.expander("Raw result", expanded=False):
        st.json(result)
    st.download_button("Download result JSON", json.dumps(result, indent=2), filename, "application/json")


def _render_method_workspace(slugs: list[str], title: str, subtitle: str, badges: list[str], state_prefix: str) -> None:
    _hero(title, subtitle, badges)
    selector, body = st.columns([0.34, 0.66])
    with selector:
        slug = st.selectbox("Method", slugs, format_func=lambda key: METHODS[key].title, key=f"{state_prefix}-method")
        method = METHODS[slug]
        st.markdown(f"**Category:** {method.category}")
        st.info(method.laptop_note)
        params = st.text_area("YAML parameters", yaml.safe_dump(method.default_parameters, sort_keys=False), height=390, key=f"{state_prefix}-params-{slug}")
        execute = st.button("Run calculation", type="primary", use_container_width=True, key=f"{state_prefix}-run")
    with body:
        theory_tab, result_tab, export_tab = st.tabs(["Theory", "Results", "Reproducibility"])
        with theory_tab:
            st.markdown(LESSONS.get(slug, "Lesson pending."))
        with result_tab:
            if execute:
                try:
                    merged = method.merged_parameters(yaml.safe_load(params) or {})
                    with st.spinner("Computing locally…"):
                        result = method.run(merged).to_dict()
                    st.session_state[f"{state_prefix}-result"] = result
                    st.session_state[f"{state_prefix}-merged"] = merged
                    st.success("Calculation completed.")
                except Exception as exc:
                    st.exception(exc)
            result = st.session_state.get(f"{state_prefix}-result")
            if result:
                _render_scalar_result(result, f"{slug}-result.json")
            else:
                st.caption("Configure the calculation and press Run calculation.")
        with export_tab:
            result = st.session_state.get(f"{state_prefix}-result")
            merged = st.session_state.get(f"{state_prefix}-merged")
            if result and merged:
                if st.button("Save reproducible run", use_container_width=True, key=f"{state_prefix}-save"):
                    path = save_run(slug, merged, result)
                    st.success(f"Saved to {path}")
                st.code(yaml.safe_dump(merged, sort_keys=False), language="yaml")
            else:
                st.info("Run a calculation first. The exact merged parameters will then be available for saving.")


def _render_monte_carlo() -> None:
    _render_method_workspace(
        MC_METHODS,
        "Monte Carlo <span>Lab</span>",
        "A dedicated workspace for Ising, anisotropic 2D/3D Ising, spherical-coordinate Heisenberg, and coupled MnAs spin–structure simulations.",
        ["Ising", "Heisenberg", "2D/3D", "Spin–lattice"],
        "mc",
    )
    st.warning("Material-specific Monte Carlo requires a justified Hamiltonian and exchange parameters. DFT-to-MC mapping should use more independent magnetic configurations than fitted parameters.")


def _render_models() -> None:
    _render_method_workspace(
        MODEL_METHODS,
        "Model <span>Laboratory</span>",
        "Explore transparent reduced models for quantum mechanics, electronic structure, correlated electrons, tight binding, and molecular dynamics.",
        ["Teaching solvers", "Fast", "Transparent", "Offline"],
        "models",
    )


def _render_results() -> None:
    _hero(
        "Results & <span>Runs</span>",
        "Inspect recent UI results and locate reproducible calculations saved by the CLI or web interface.",
        ["JSON", "Provenance", "Plots", "Saved runs"],
    )
    current = []
    for key, label in [("qf_material_result", "DFT / material"), ("mc-result", "Monte Carlo"), ("models-result", "Model laboratory")]:
        if st.session_state.get(key):
            current.append((label, st.session_state[key]))
    if current:
        st.subheader("Current session")
        for label, result in current:
            with st.expander(label, expanded=False):
                st.json(result)
    else:
        st.info("No calculation has been run in this browser session.")

    st.subheader("Saved files")
    roots = [Path.cwd() / "runs", Path.cwd() / "qforge_ui_projects"]
    files = []
    for root in roots:
        if root.exists():
            for path in root.rglob("*.json"):
                try:
                    stat = path.stat()
                except OSError:
                    continue
                files.append({"file": str(path), "size_kB": round(stat.st_size / 1024, 2), "modified": int(stat.st_mtime)})
    files.sort(key=lambda item: item["modified"], reverse=True)
    if files:
        st.dataframe(files[:200], hide_index=True, use_container_width=True)
    else:
        st.caption("No saved JSON result was found in ./runs or ./qforge_ui_projects.")


def _render_backends() -> None:
    _hero(
        "Research <span>Backends</span>",
        "See which external scientific engines are available and which workflows they enable.",
        ["GPAW", "PySCF", "AkaiKKR", "TRIQS"],
    )
    rows = [item.to_dict() for item in all_statuses()]
    st.dataframe(rows, hide_index=True, use_container_width=True)
    st.markdown(
        "**Core rule:** the Material Builder, study planner, and built-in Monte Carlo/model solvers work without an external backend. Real DFT, Hartree–Fock, KKR-CPA, and advanced DMFT require their corresponding engine."
    )
    st.code("pip install -e '.[web,atoms]'\n# WSL/Linux for GPAW:\npip install -e '.[web,perovskite]'", language="bash")


def _render_system_projects() -> None:
    _hero(
        "System & <span>Projects</span>",
        "Diagnose the local installation, verify research backends, and manage auditable project/run records.",
        ["Doctor", "SQLite provenance", "Review ledger", "Backend preflight"],
    )
    report = run_doctor(Path.cwd())
    c1, c2, c3 = st.columns(3)
    c1.metric("Core workflows", "Ready" if report["ready_for_core"] else "Blocked")
    c2.metric("Periodic DFT", "Ready" if report["ready_for_periodic_dft"] else "Not ready")
    c3.metric("Python", sys.version.split()[0])
    st.subheader("Environment doctor")
    st.dataframe(report["diagnostics"], hide_index=True, use_container_width=True)
    with st.expander("Backend capability details"):
        st.json(report["backends"])

    st.subheader("Local project database")
    root_text = st.text_input("Project root", value=str(Path.cwd()), key="qf-project-root")
    name = st.text_input("Project name", value=Path(root_text).name or "QuantumForge project", key="qf-project-name")
    root = Path(root_text).resolve()
    database_path = project_database_path(root)
    if st.button("Initialize / open project", type="primary", use_container_width=True, key="qf-project-init"):
        database = ProjectDatabase(database_path)
        project = database.project_for_root(root)
        if project is None:
            project = database.create_project(name, root)
        st.session_state["qf_project"] = project.to_dict()
        st.success(f"Project ready: {project.name}")
    project_payload = st.session_state.get("qf_project")
    if database_path.exists():
        database = ProjectDatabase(database_path)
        projects = database.list_projects()
        st.dataframe([item.to_dict() for item in projects], hide_index=True, use_container_width=True)
        for project in projects:
            runs = database.list_runs(project.id)
            if runs:
                with st.expander(f"Runs · {project.name}"):
                    st.dataframe(runs, hide_index=True, use_container_width=True)
    elif not project_payload:
        st.caption("No .quantumforge/project.db exists in this directory yet.")


def _render_docs() -> None:
    _hero(
        "Documentation & <span>Scientific Contract</span>",
        "Understand what each result means, where assumptions enter, and what must be validated before publication.",
        ["Scope", "Workflow", "Safety gates", "Student guidance"],
    )
    tabs = st.tabs(["Navigation", "Scientific contract", "Windows / WSL", "Project files"])
    with tabs[0]:
        st.markdown(
            """
### Where are DFT and Monte Carlo?
- **DFT Studio** is a permanent item in the left sidebar. Build or upload a material first, then open DFT Studio.
- **Monte Carlo Lab** is also a permanent sidebar item. It contains all four MC engines and their YAML configurations.
- **Model Laboratory** contains the non-Monte-Carlo educational solvers.
- **Results & Runs** lists the current session and saved JSON outputs.
"""
        )
    with tabs[1]:
        st.markdown(
            """
- **Generated structure:** a starting crystallographic model, not an experimentally verified phase.
- **Core validation:** geometry and workflow checks; no electronic-energy claim.
- **Backend smoke test:** checks software plumbing and may be intentionally coarse.
- **Production result:** requires convergence, explicit physical assumptions, provenance, and independent comparison.

QuantumForge will not silently choose charge state, oxidation state, Hubbard U, magnetic ordering, disorder treatment, a spin Hamiltonian, or publication-level convergence thresholds.
"""
        )
    with tabs[2]:
        st.markdown(
            """
### Windows
The web interface, Material Builder, planner, and built-in model/MC engines run natively.

### WSL/Linux
Recommended for GPAW periodic DFT. Export the study bundle from DFT Studio and execute it inside the WSL environment.
"""
        )
    with tabs[3]:
        docs_dir = REPO_ROOT / "docs"
        rows = []
        if docs_dir.exists():
            rows = [{"document": path.name, "path": str(path.relative_to(REPO_ROOT))} for path in sorted(docs_dir.glob("*.md"))]
        st.dataframe(rows, hide_index=True, use_container_width=True)


def _sidebar_navigation() -> str:
    with st.sidebar:
        if LOGO_PATH.exists():
            st.image(str(LOGO_PATH), use_container_width=True)
        st.markdown(f"### QuantumForge Studio\n`v{__version__}`")
        st.caption("Laptop-first computational materials science")
        labels = [f"{icon}  {name}" for name, icon in PAGES.items()]
        selected = st.radio("Workspace", labels, label_visibility="collapsed", key="qf_navigation")
        page = selected.split("  ", 1)[1]
        st.divider()
        structure = st.session_state.get("qf_structure")
        if structure is not None:
            st.success(f"Active material: {formula(structure)}")
        else:
            st.info("No active material")
        available = [item.name for item in all_statuses() if item.available]
        st.caption("Backends: " + (", ".join(available) if available else "core only"))
        st.caption("Scientific assumptions remain explicit.")
    return page


_inject_theme()
page = _sidebar_navigation()
renderers = {
    "Home": _render_home,
    "Material Builder": _render_material_builder,
    "DFT Studio": _render_dft_studio,
    "Monte Carlo Lab": _render_monte_carlo,
    "Model Laboratory": _render_models,
    "Results & Runs": _render_results,
    "Backends": _render_backends,
    "System & Projects": _render_system_projects,
    "Documentation": _render_docs,
}
renderers[page]()
