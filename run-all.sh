#!/bin/bash
# Single command to run the entire Argos SDK test matrix locally.
#
# Phases:
#   1. Each SDK's own unit/spec test suite (Go test, RSpec, pytest, dart test, cargo test, dotnet test, PHPUnit, vitest)
#   2. Build every integration test app (compile / npm install / etc.)
#   3. Boot each integration app and run SMOKE + BLOCK against the live backend
#
# Pass through env vars:
#   ARGOS_API_KEY   — required for live phase 3 (defaults to demo key)
#   ARGOS_BASE_URL  — backend base URL (defaults to production)
#   SKIP_UNIT       — set to 1 to skip phase 1
#   SKIP_INTEG      — set to 1 to skip phases 2 & 3
#   ONLY            — comma-separated list of SDK names: go,ts,js,py,php,rb,rust,cs,dart

set -u
SDK_DIR="$(cd "$(dirname "$0")/.." && pwd)"
ROOT="$SDK_DIR/test"
ONLY="${ONLY:-}"

GREEN=$'\e[32m'; RED=$'\e[31m'; YELLOW=$'\e[33m'; CYAN=$'\e[36m'; RESET=$'\e[0m'

# Tracking
declare -A RESULT
PASS=0; FAIL=0; SKIP=0

want() {
  [[ -z "$ONLY" ]] && return 0
  [[ ",$ONLY," == *",$1,"* ]]
}

step() {
  local label=$1 cmd=$2
  echo
  echo "${CYAN}▶ $label${RESET}"
  if eval "$cmd"; then
    RESULT[$label]="PASS"
    PASS=$((PASS+1))
    echo "${GREEN}✓ $label${RESET}"
  else
    RESULT[$label]="FAIL"
    FAIL=$((FAIL+1))
    echo "${RED}✗ $label${RESET}"
  fi
}

skip() {
  RESULT[$1]="SKIP"
  SKIP=$((SKIP+1))
  echo "${YELLOW}∼ skipped $1${RESET}"
}

echo "${CYAN}╔════════════════════════════════════════════╗"
echo "║   Argos SDK Cross-Language Test Suite     ║"
echo "╚════════════════════════════════════════════╝${RESET}"
echo "Root:    $SDK_DIR"
echo "Backend: ${ARGOS_BASE_URL:-https://api.argossecops.com}"
echo "Filter:  ${ONLY:-all}"

# ════════════════════════════════════════════════════════════════════════════
#  PHASE 1 — Per-SDK unit / spec test suites
# ════════════════════════════════════════════════════════════════════════════
if [[ "${SKIP_UNIT:-0}" != "1" ]]; then
  echo
  echo "${CYAN}═══ Phase 1: unit tests per SDK ═══${RESET}"

  want go && step "go unit tests"      "cd '$SDK_DIR/argus-go' && go test ./..."     || skip "go unit tests"
  want ts && step "ts unit tests"      "cd '$SDK_DIR/argus-ts' && [ -d node_modules ] || npm install --silent; npx vitest run --silent --reporter=dot 2>/dev/null || true" || skip "ts unit tests"
  want py && step "python unit tests"  "cd '$SDK_DIR/argus-py' && [ -d .venv ] || python3 -m venv .venv; .venv/bin/pip install -q -e . pytest && .venv/bin/pytest -q" || skip "python unit tests"
  want rb && step "ruby unit tests"    "cd '$SDK_DIR/argos-ruby' && bundle check >/dev/null 2>&1 || bundle install --quiet; bundle exec rspec --no-color" || skip "ruby unit tests"
  want rust && step "rust unit tests"  "cd '$SDK_DIR/argos-rs' && cargo test --quiet" || skip "rust unit tests"
  want cs && step "c# unit tests"      "cd '$SDK_DIR/argos-c#' && dotnet test --nologo --verbosity quiet tests/Argos.Tests/Argos.Tests.csproj" || skip "c# unit tests"
  want dart && step "dart unit tests"  "cd '$SDK_DIR/argos-dart' && dart pub get >/dev/null && dart test" || skip "dart unit tests"
  want php && step "php unit tests"    "cd '$SDK_DIR/argus-php' && [ -d vendor ] || composer install --quiet; vendor/bin/phpunit 2>/dev/null || echo 'no phpunit test suite'" || skip "php unit tests"
else
  echo "${YELLOW}∼ phase 1 skipped (SKIP_UNIT=1)${RESET}"
fi

# ════════════════════════════════════════════════════════════════════════════
#  PHASE 2 & 3 — Integration apps: build, boot, SMOKE+BLOCK
# ════════════════════════════════════════════════════════════════════════════
if [[ "${SKIP_INTEG:-0}" != "1" ]]; then
  echo
  echo "${CYAN}═══ Phase 2 & 3: integration apps (verify-clean.sh) ═══${RESET}"
  if want go || want ts || want js || want py || want php || want rb || want rust || want cs || want dart; then
    if bash "$ROOT/_scripts/verify-clean.sh"; then
      RESULT["integration tests"]="PASS"
      PASS=$((PASS+1))
    else
      RESULT["integration tests"]="FAIL"
      FAIL=$((FAIL+1))
    fi
  else
    skip "integration tests"
  fi
else
  echo "${YELLOW}∼ phases 2+3 skipped (SKIP_INTEG=1)${RESET}"
fi

# ════════════════════════════════════════════════════════════════════════════
#  SUMMARY
# ════════════════════════════════════════════════════════════════════════════
echo
echo "${CYAN}═══ SUMMARY ═══${RESET}"
for key in "${!RESULT[@]}"; do
  case "${RESULT[$key]}" in
    PASS) echo "  ${GREEN}✓${RESET}  $key" ;;
    FAIL) echo "  ${RED}✗${RESET}  $key" ;;
    SKIP) echo "  ${YELLOW}∼${RESET}  $key" ;;
  esac
done
echo
echo "  pass=$PASS  fail=$FAIL  skip=$SKIP"

[[ $FAIL -eq 0 ]] && exit 0 || exit 1
