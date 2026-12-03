#!/usr/bin/env bash
# Thin compatibility wrapper around the single integration runner.
#
# The old script ran each SDK's unit suite and hit the live gateway. That was
# not reproducible and drifted from the README matrix. The supported entry
# point is now _harness/runner.py, which uses the hermetic mock backend.
#
# Examples:
#   ./run-all.sh
#   ./run-all.sh --only go-gin
#   ./run-all.sh --list
set -euo pipefail
cd "$(dirname "$0")"
exec python3 _harness/runner.py "$@"
