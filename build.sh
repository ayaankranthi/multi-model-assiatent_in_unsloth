#!/bin/bash
set -euo pipefail

spinner() {
    local frames=('⠋' '⠙' '⠹' '⠸' '⠼' '⠴' '⠦' '⠧' '⠇' '⠏')
    while true; do
        for frame in "${frames[@]}"; do
            printf "\r%s Working..." "$frame"
            sleep 0.08
        done
    done
}

SPIN_PID=""

cleanup() {
    if [[ -n "$SPIN_PID" ]]; then
        kill "$SPIN_PID" 2>/dev/null || true
        wait "$SPIN_PID" 2>/dev/null || true
    fi
    if [[ -t 1 && -n "${TERM:-}" ]]; then
        tput cnorm 2>/dev/null || true
    fi
}
trap cleanup EXIT INT TERM

if [[ -t 1 && -n "${TERM:-}" ]]; then
    tput civis 2>/dev/null || true
else
    printf '%s\n' 'Checking Python files...'
fi

# Keep the animation enabled in VS Code's non-interactive runner too.
spinner &
SPIN_PID=$!

python3 -m py_compile UI.py
python3 -m py_compile backend.py
sleep 120

if [[ -n "$SPIN_PID" ]]; then
    kill "$SPIN_PID" 2>/dev/null || true
    wait "$SPIN_PID" 2>/dev/null || true
    SPIN_PID=""
fi
printf '%s\n' '✔ Finished!'
