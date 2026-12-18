$ErrorActionPreference = "Stop"
$env:PYINSTALLER_CONFIG_DIR = Join-Path (Get-Location) ".pyinstaller"

Remove-Item -Recurse -Force build, dist -ErrorAction SilentlyContinue
pyinstaller --noconfirm --clean --onefile --windowed `
    --icon (Join-Path (Get-Location) "assets/quickchat.ico") `
    --name QuickChat UI.py
Rename-Item dist/QuickChat.exe dist/QuickChat-windows.exe

Write-Host "Created dist/QuickChat-windows.exe"
