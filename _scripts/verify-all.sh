#!/bin/bash
# Full end-to-end verification of every runnable test app.
#
# For each app:
#   1. SMOKE   — GET / + GET /api/todos + POST /api/todos (all must 2xx)
#   2. BLOCK   — POST /api/todos with <script>alert(1)</script> must 403
#   3. SPEC    — server logs must mention the SpecValidator
#
# Pass = all three phases green.

set -u
SDK="$(cd "$(dirname "$0")/../.." && pwd)"
SMOKE="$SDK/test/_scripts/smoke.sh"
BLOCK="$SDK/test/_scripts/block.sh"
SPEC="$SDK/test/_scripts/spec-probe.sh"

declare -i PASS_SMOKE=0 FAIL_SMOKE=0
declare -i PASS_BLOCK=0 FAIL_BLOCK=0
declare -i PASS_SPEC=0  FAIL_SPEC=0

run_test() {
  local label=$1 port=$2 boot_cmd=$3
  local logfile="/tmp/verify-${label//\//-}.log"
  eval "$boot_cmd" >"$logfile" 2>&1 &
  local pid=$!
  for _ in $(seq 1 60); do
    ss -ltn 2>/dev/null | grep -q ":$port " && break
    sleep 0.5
  done
  sleep 2

  # Phase 1: smoke
  if bash "$SMOKE" "$port" "$label" >/dev/null 2>&1; then
    bash "$SMOKE" "$port" "$label"
    PASS_SMOKE=$((PASS_SMOKE+1))
  else
    bash "$SMOKE" "$port" "$label"
    FAIL_SMOKE=$((FAIL_SMOKE+1))
  fi

  # Phase 2: BLOCK
  if bash "$BLOCK" "$port" "$label" >/tmp/bl-out.txt 2>&1; then
    cat /tmp/bl-out.txt
    PASS_BLOCK=$((PASS_BLOCK+1))
  else
    cat /tmp/bl-out.txt
    FAIL_BLOCK=$((FAIL_BLOCK+1))
  fi

  kill $pid 2>/dev/null
  wait $pid 2>/dev/null
  sleep 1

  # Phase 3: SpecValidator probe (reads the logfile)
  if bash "$SPEC" "$logfile" "$label" >/tmp/sp-out.txt 2>&1; then
    cat /tmp/sp-out.txt
    PASS_SPEC=$((PASS_SPEC+1))
  else
    cat /tmp/sp-out.txt
    FAIL_SPEC=$((FAIL_SPEC+1))
  fi
  echo
}

# ─── Go ──────────────────────────────────────────────────────────────────────
for fw in gin:18001 echo:18002 fiber:18003 chi:18004 nethttp:18005; do
  name=${fw%%:*}; port=${fw##*:}
  cd "$SDK/test/go/$name" && go build -o "/tmp/argos-go-$name" . 2>/dev/null
  run_test "go/$name" "$port" "PORT=$port /tmp/argos-go-$name"
done

# ─── TypeScript ──────────────────────────────────────────────────────────────
for fw in express:18101 fastify:18102 koa:18103; do
  name=${fw%%:*}; port=${fw##*:}
  cd "$SDK/test/typescript/$name"
  run_test "ts/$name" "$port" "PORT=$port npx tsx index.ts"
done

# ─── JavaScript ──────────────────────────────────────────────────────────────
for fw in express:18201 fastify:18202; do
  name=${fw%%:*}; port=${fw##*:}
  cd "$SDK/test/javascript/$name"
  run_test "js/$name" "$port" "PORT=$port node index.js"
done

# ─── Python ──────────────────────────────────────────────────────────────────
VENV="$SDK/test/python/_shared/venv/bin"
run_test "py/fastapi"   18301 "PORT=18301 \"$VENV/uvicorn\" --app-dir \"$SDK/test/python/fastapi\" app:app --port 18301"
run_test "py/flask"     18302 "cd \"$SDK/test/python/flask\" && PORT=18302 \"$VENV/python\" app.py"
run_test "py/starlette" 18303 "PORT=18303 \"$VENV/uvicorn\" --app-dir \"$SDK/test/python/starlette\" app:app --port 18303"

# ─── PHP ─────────────────────────────────────────────────────────────────────
cd "$SDK/test/php/plain"
rm -f /tmp/argos-test-plainphp.json
run_test "php/plain" 18401 "php -S 0.0.0.0:18401 router.php"

# ─── Ruby ────────────────────────────────────────────────────────────────────
for fw in sinatra:18501 roda:18502; do
  name=${fw%%:*}; port=${fw##*:}
  cd "$SDK/test/ruby/$name"
  run_test "ruby/$name" "$port" "bundle exec rackup -p $port --host 0.0.0.0"
done

# ─── Rust ────────────────────────────────────────────────────────────────────
for fw in actix:18601 axum:18602 rocket:18603 warp:18604 loco:18606 poem:18607 salvo:18608; do
  name=${fw%%:*}; port=${fw##*:}
  bin="$SDK/test/rust/target/debug/argos-test-$name"
  if [[ -x "$bin" ]]; then
    run_test "rust/$name" "$port" "PORT=$port \"$bin\""
  fi
done

# ─── C# ──────────────────────────────────────────────────────────────────────
cd "$SDK/test/csharp/aspnetcore"
run_test "cs/aspnetcore" 18701 "PORT=18701 dotnet run --no-build"

# ─── Dart ────────────────────────────────────────────────────────────────────
cd "$SDK/test/dart/shelf"
run_test "dart/shelf" 18801 "PORT=18801 dart run bin/server.dart"

echo
echo "═══ SUMMARY ═══"
echo "  SMOKE:  passed=$PASS_SMOKE failed=$FAIL_SMOKE"
echo "  BLOCK:  passed=$PASS_BLOCK failed=$FAIL_BLOCK"
echo "  SPEC:   passed=$PASS_SPEC  failed=$FAIL_SPEC"
TOTAL_FAIL=$((FAIL_SMOKE + FAIL_BLOCK + FAIL_SPEC))
[[ $TOTAL_FAIL -eq 0 ]] && exit 0 || exit 1
