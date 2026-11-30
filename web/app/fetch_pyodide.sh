#!/usr/bin/env bash
# Puts Pyodide 0.27.7 (Python for the browser) and its numpy build into dist/pyodide.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p dist/pyodide; V=0.27.7
B=https://cdn.jsdelivr.net/pyodide/v$V/full
for f in pyodide.js pyodide.asm.js pyodide.asm.wasm python_stdlib.zip pyodide-lock.json numpy-2.0.2-cp312-cp312-pyodide_2024_0_wasm32.whl; do
  [ -f "dist/pyodide/$f" ] || curl -fsSL "$B/$f" -o "dist/pyodide/$f"
done
