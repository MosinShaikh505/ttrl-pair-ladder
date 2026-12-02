#!/usr/bin/env bash
set -euo pipefail
# Run from the repository root with Zig 0.13.0 on PATH; no CI/network steps.
zig cc -target x86_64-windows-gnu -O2 -s native/windows/launcher.c -o TTRL_Pair_Ladder.exe
