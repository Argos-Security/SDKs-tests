#!/bin/bash
# Upload the test todo OpenAPI spec to the Argos backend and switch the
# validation mode. Requires the new API-key-authenticated endpoints to be
# deployed on the gateway:
#
#   POST /api/v1/spec        — upload OpenAPI document
#   PUT  /api/v1/spec/mode   — set "shadow" or "enforce"
#
# Both auth via X-API-Key (no JWT needed).
#
# Usage:
#   upload-spec.sh                      # uploads + sets shadow mode
#   upload-spec.sh enforce              # uploads + sets enforce mode
#   upload-spec.sh shadow               # explicit shadow mode
#   upload-spec.sh skip-upload enforce  # only switch mode, don't re-upload

set -eu
SDK_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
SPEC_FILE="$SDK_DIR/test/_shared/openapi.yaml"
API_KEY="${ARGOS_API_KEY:-argus_env_f52569707c0778c53a85203022e59a95}"
BASE_URL="${ARGOS_BASE_URL:-https://api.argossecops.com}"

MODE="shadow"
SKIP_UPLOAD=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    enforce|shadow) MODE="$1" ;;
    skip-upload)    SKIP_UPLOAD=1 ;;
    -h|--help)
      sed -n '1,15p' "$0"; exit 0 ;;
    *) echo "unknown arg: $1" >&2; exit 1 ;;
  esac
  shift
done

[[ -f "$SPEC_FILE" ]] || { echo "spec file missing: $SPEC_FILE" >&2; exit 1; }

echo "▶  Backend: $BASE_URL"
echo "▶  Spec file: $SPEC_FILE ($(wc -l < "$SPEC_FILE") lines)"
echo "▶  Target mode: $MODE"
echo

# 1. Upload (unless skipped)
if [[ $SKIP_UPLOAD -eq 0 ]]; then
  echo "── 1. Uploading spec ──"
  http_code=$(curl -s -o /tmp/argos-upload.out -w "%{http_code}" -X POST \
    "$BASE_URL/api/v1/spec" \
    -H "X-API-Key: $API_KEY" \
    -H "Content-Type: application/yaml" \
    --data-binary "@$SPEC_FILE")
  echo "  HTTP $http_code"
  cat /tmp/argos-upload.out
  echo
  if [[ "$http_code" != "200" && "$http_code" != "201" ]]; then
    echo "❌  upload failed (status $http_code)"
    if [[ "$http_code" == "401" ]]; then
      echo "    → /api/v1/spec POST not yet deployed. See the gateway router."
    fi
    exit 1
  fi
fi

# 2. Set mode
echo "── 2. Setting validation_mode=$MODE ──"
http_code=$(curl -s -o /tmp/argos-mode.out -w "%{http_code}" -X PUT \
  "$BASE_URL/api/v1/spec/mode" \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d "{\"mode\":\"$MODE\"}")
echo "  HTTP $http_code"
cat /tmp/argos-mode.out
echo
[[ "$http_code" == "200" ]] || { echo "❌  mode change failed"; exit 1; }

# 3. Verify
echo "── 3. Verifying via GET /api/v1/spec ──"
curl -s -H "X-API-Key: $API_KEY" "$BASE_URL/api/v1/spec" | head -c 500
echo
echo

echo "✓  Done. Every running SDK will pick this up within its cache TTL (1 hour)."
echo "   For an immediate re-fetch, restart the SDK process."
