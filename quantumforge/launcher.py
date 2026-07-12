from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path


def main() -> None:
    if importlib.util.find_spec("streamlit") is None:
        print(
            "QuantumForge web UI is optional. Install it with:\n"
            "  pip install 'quantumforge-laptop[web]'\n"
            "or, from source:\n"
            "  pip install -e '.[web]'",
            file=sys.stderr,
        )
        raise SystemExit(2)
    app_path = Path(__file__).parent / "ui" / "app.py"
    raise SystemExit(subprocess.call([sys.executable, "-m", "streamlit", "run", str(app_path)]))
