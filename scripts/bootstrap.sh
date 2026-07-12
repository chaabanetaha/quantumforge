#!/usr/bin/env bash
set -euo pipefail

python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install --default-timeout=180 --retries 10 -e '.[web,atoms]'

echo "QuantumForge installed."
echo "Terminal UI: .venv/bin/qforge demo-ui"
echo "Web Studio:  .venv/bin/qforge-ui"
