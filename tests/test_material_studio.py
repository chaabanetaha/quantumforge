from __future__ import annotations

from pathlib import Path

import pytest

streamlit = pytest.importorskip("streamlit")


def test_modern_studio_initial_render() -> None:
    from streamlit.testing.v1 import AppTest

    app = Path(__file__).resolve().parents[1] / "quantumforge" / "ui" / "app.py"
    rendered = AppTest.from_file(str(app), default_timeout=30).run()
    assert not rendered.exception
    assert rendered.sidebar.radio
    labels = rendered.sidebar.radio[0].options
    assert any("DFT Studio" in item for item in labels)
    assert any("Monte Carlo Lab" in item for item in labels)
    assert any("Material Builder" in item for item in labels)


def test_material_builder_page_renders_all_site_tools() -> None:
    from streamlit.testing.v1 import AppTest

    app = Path(__file__).resolve().parents[1] / "quantumforge" / "ui" / "app.py"
    rendered = AppTest.from_file(str(app), default_timeout=30).run()
    rendered.sidebar.radio[0].set_value("🧱  Material Builder")
    rendered.run()
    assert not rendered.exception
    assert rendered.multiselect
    assert rendered.multiselect[0].label == "Selected chemical components"
    assert len(rendered.button) >= 118
