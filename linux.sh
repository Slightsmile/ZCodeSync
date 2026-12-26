#!/bin/sh
set -u

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
SCRIPT="$SCRIPT_DIR/zcode_model_refresh.py"
PYTHON_EXE=

# Prefer a Python runtime copied into this portable folder.
for candidate in "$SCRIPT_DIR/python/bin/python3" "$SCRIPT_DIR/python/bin/python" \
                 "$SCRIPT_DIR/runtime/bin/python3" "$SCRIPT_DIR/runtime/bin/python"; do
    if [ -x "$candidate" ]; then PYTHON_EXE=$candidate; break; fi
done

# Otherwise use an installed Python 3.
if [ -z "$PYTHON_EXE" ]; then
    for command_name in python3 python; do
        candidate=$(command -v "$command_name" 2>/dev/null || true)
        if [ -n "$candidate" ] && "$candidate" -c 'import sys; raise SystemExit(sys.version_info.major != 3)' >/dev/null 2>&1; then
            PYTHON_EXE=$candidate
            break
        fi
    done
fi

if [ -z "$PYTHON_EXE" ]; then
    echo "You are not a developer if python isn't installed in your pc"
    echo
    echo "Python 3 was not found. Trying the system package manager..."
    if command -v apt-get >/dev/null 2>&1; then
        if command -v sudo >/dev/null 2>&1; then sudo apt-get update && sudo apt-get install -y python3
        else echo "Install Python 3 with: apt-get install python3"; fi
    elif command -v dnf >/dev/null 2>&1; then
        if command -v sudo >/dev/null 2>&1; then sudo dnf install -y python3
        else echo "Install Python 3 with: dnf install python3"; fi
    elif command -v pacman >/dev/null 2>&1; then
        if command -v sudo >/dev/null 2>&1; then sudo pacman -Sy --needed --noconfirm python
        else echo "Install Python 3 with: pacman -S python"; fi
    elif command -v zypper >/dev/null 2>&1; then
        if command -v sudo >/dev/null 2>&1; then sudo zypper --non-interactive install python3
        else echo "Install Python 3 with: zypper install python3"; fi
    else
        echo "No supported package manager was found. Install Python 3 from https://www.python.org/downloads/"
    fi
    PYTHON_EXE=$(command -v python3 2>/dev/null || true)
    if [ -z "$PYTHON_EXE" ]; then
        echo "Python 3 setup did not finish. Install Python 3, then run this launcher again."
        exit 1
    fi
fi

exec "$PYTHON_EXE" "$SCRIPT"
