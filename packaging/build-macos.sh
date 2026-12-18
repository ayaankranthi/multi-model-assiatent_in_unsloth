#!/bin/bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_ROOT"

export PYINSTALLER_CONFIG_DIR="$PROJECT_ROOT/.pyinstaller"

rm -rf build dist
pyinstaller --noconfirm --clean --windowed \
    --icon "$PROJECT_ROOT/assets/quickchat.icns" \
    --name QuickChat UI.py

DMG_PATH="$PROJECT_ROOT/dist/QuickChat-macos-arm64.dmg"
rm -f "$DMG_PATH"
hdiutil create \
    -volname "QuickChat" \
    -srcfolder "$PROJECT_ROOT/dist/QuickChat.app" \
    -ov \
    -format UDZO \
    "$DMG_PATH"

echo "Created $DMG_PATH"
