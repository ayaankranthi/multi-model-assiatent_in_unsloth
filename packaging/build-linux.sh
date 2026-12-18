#!/bin/bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_ROOT"

export PYINSTALLER_CONFIG_DIR="$PROJECT_ROOT/.pyinstaller"

rm -rf build dist
pyinstaller --noconfirm --clean --onefile \
    --icon "$PROJECT_ROOT/assets/quickchat.png" \
    --name QuickChat UI.py
mv dist/QuickChat dist/QuickChat-linux-$(uname -m).bin
chmod +x dist/QuickChat-linux-$(uname -m).bin

echo "Created dist/QuickChat-linux-$(uname -m).bin"
