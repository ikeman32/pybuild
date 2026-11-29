#!/usr/bin/env bash
set -euo pipefail

PREFIX="${PREFIX:-$HOME/.local/bin}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "=== pybuild Installer ==="

# 1. Verify Python 3.10+
if ! command -v python3 >/dev/null 2>&1; then
    echo "Error: python3 is required but not installed." >&2
    exit 1
fi

python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' || {
    echo "Error: Python 3.10 or newer is required." >&2
    exit 1
}

# 2. Verify C compiler (gcc or zig)
if ! command -v gcc >/dev/null 2>&1 && ! command -v zig >/dev/null 2>&1; then
    echo "Error: Neither gcc nor zig was found on PATH. Install gcc or zig first." >&2
    exit 1
fi

if ! command -v zig >/dev/null 2>&1; then
    echo "Warning: zig not found on PATH. Native Linux builds will work, but cross-compilation (-t arm64/windows/macos/all) requires zig."
fi

# 3. Run verification suite before installing
if [[ -f "$SCRIPT_DIR/test_pybuild.py" ]]; then
    echo "Running verification suite..."
    python3 "$SCRIPT_DIR/test_pybuild.py"
else
    echo "Warning: test_pybuild.py not found; skipping pre-install tests."
fi

# 4. Install pybuild
if [[ ! -f "$SCRIPT_DIR/pybuild" ]]; then
    echo "Error: pybuild not found in $SCRIPT_DIR" >&2
    exit 1
fi

mkdir -p "$PREFIX"
install -m 0755 "$SCRIPT_DIR/pybuild" "$PREFIX/pybuild"

echo "Installed pybuild -> $PREFIX/pybuild"

# 5. Check PATH
case ":$PATH:" in
    *":$PREFIX:"*)
        echo "Ready: 'pybuild' is available on your PATH."
        ;;
    *)
        echo "Note: $PREFIX is not currently in your PATH."
        echo "Add this line to your shell config (~/.bashrc or ~/.profile):"
        echo "  export PATH=\"$PREFIX:\$PATH\""
        ;;
esac
