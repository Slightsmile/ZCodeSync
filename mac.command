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
    echo "Python 3 was not found. Trying Homebrew if it is installed..."
    BREW=$(command -v brew 2>/dev/null || true)
    if [ -n "$BREW" ]; then
        if "$BREW" install python; then
            PYTHON_EXE=$(command -v python3 2>/dev/null || true)
            if [ -z "$PYTHON_EXE" ]; then
                BREW_PREFIX=$("$BREW" --prefix 2>/dev/null || true)
                if [ -n "$BREW_PREFIX" ] && [ -x "$BREW_PREFIX/bin/python3" ]; then
                    PYTHON_EXE="$BREW_PREFIX/bin/python3"
                fi
            fi
        fi
    else
        echo "Homebrew was not found. Opening the official Python downloads page."
        open "https://www.python.org/downloads/"
    fi
fi

if [ -z "$PYTHON_EXE" ]; then
    echo "Python setup did not finish. Install Python 3, then run this launcher again."
    exit 1
fi

exec "$PYTHON_EXE" "$SCRIPT"
