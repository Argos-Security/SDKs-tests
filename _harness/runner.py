#!/usr/bin/env python3
"""Run one or all Argos framework demos end-to-end against the local mock API.

For every runnable row this script:

1. runs the row's build command,
2. starts the demo with ``ARGOS_BASE_URL`` pointed at the mock backend,
3. waits for the port to accept and answer ``GET /``,
4. asserts ``GET /``, ``GET /api/todos`` and a benign ``POST /api/todos``,
5. sends a known XSS payload and asserts the SDK blocks it (403 +
   ``X-Argos-Verdict``), and
6. asserts the mock actually observed ingest traffic, so a route that bypasses
   the SDK cannot pass by serving a healthy response.

Rows with ``mode: build`` only run their build command. Rows with
``mode: reference`` are intentionally not executed and are reported as such.

Usage:
  python3 _harness/runner.py --list
  python3 _harness/runner.py                     # every CI row
  python3 _harness/runner.py --only go-gin
  python3 _harness/runner.py --skip-build
  python3 _harness/runner.py --json results.json
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import socket
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
MATRIX_PATH = Path(__file__).resolve().parent / "matrix.json"
MOCK_HOST = "127.0.0.1"
MOCK_PORT = 19700
MOCK_URL = f"http://{MOCK_HOST}:{MOCK_PORT}"
BENIGN_TEXT = "learn argos"
ATTACK_TEXT = "<script>alert('argos-xss')</script>"


# ─── result model ───────────────────────────────────────────────────────

@dataclass
class Check:
    name: str
    ok: bool
    detail: str = ""


@dataclass
class Result:
    id: str
    language: str
    framework: str
    status: str
    mode: str
    ok: bool = False
    skipped: bool = False
    checks: list[Check] = field(default_factory=list)
    error: str = ""
    duration_secs: float = 0.0

    def add(self, name: str, ok: bool, detail: str = "") -> bool:
        self.checks.append(Check(name, ok, detail))
        return ok

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "language": self.language,
            "framework": self.framework,
            "status": self.status,
            "mode": self.mode,
            "ok": self.ok,
            "skipped": self.skipped,
            "checks": [{"name": c.name, "ok": c.ok, "detail": c.detail} for c in self.checks],
            "error": self.error,
            "duration_secs": round(self.duration_secs, 3),
        }


def load_matrix() -> dict[str, Any]:
    with MATRIX_PATH.open(encoding="utf-8") as fh:
        return json.load(fh)


def row_env(row: dict[str, Any], defaults: dict[str, Any]) -> dict[str, str]:
    env = dict(os.environ)
    env.update({
        "PORT": str(row["port"]),
        "ARGOS_API_KEY": defaults["api_key"],
        "ARGOS_BASE_URL": defaults["base_url"],
        # The production variables are deliberately not inherited: a demo must
        # never accidentally call the real gateway during tests.
        "NODE_ENV": env.get("NODE_ENV", "test"),
        "PYTHONUNBUFFERED": "1",
        # Laravel/Artisan need a deterministic app key in the demo environment.
        "APP_KEY": "base64:MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA=",
        "APP_ENV": env.get("APP_ENV", "production"),
        "RAILS_ENV": env.get("RAILS_ENV", "development"),
        # Laravel's default database session/cache stores need a migrated DB;
        # the demo deliberately has no database.
        "SESSION_DRIVER": env.get("SESSION_DRIVER", "file"),
        "CACHE_STORE": env.get("CACHE_STORE", "file"),
        "QUEUE_CONNECTION": env.get("QUEUE_CONNECTION", "sync"),
    })
    for key in ("ARGOS_API_KEY", "ARGOS_BASE_URL"):
        if key in row.get("env", {}):
            env[key] = str(row["env"][key])

    # .NET: prefer a user-local runtime if one is present (CI images usually
    # install the matching framework system-wide).
    local_dotnet = Path.home() / ".dotnet"
    if local_dotnet.is_dir() and "DOTNET_ROOT" not in os.environ:
        env["DOTNET_ROOT"] = str(local_dotnet)

    # Ruby: Bundler writes its download cache under Gem.dir. On some hosts
    # (root-owned distro Ruby) that directory is read-only, so point GEM_HOME
    # at the user gem dir and put its bin/ on PATH.
    if "GEM_HOME" not in os.environ:
        try:
            info = subprocess.check_output(
                ["ruby", "-e", 'puts Gem.user_dir; puts Gem.path.join(":")'],
                text=True, timeout=10,
            ).splitlines()
            user_gem = info[0].strip() if info else ""
            original_paths = info[1].strip() if len(info) > 1 else ""
            if user_gem:
                env["GEM_HOME"] = user_gem
                env["GEM_PATH"] = user_gem + (
                    ":" + original_paths if original_paths else ""
                )
                env["PATH"] = user_gem + "/bin:" + env.get("PATH", "")
        except Exception:
            pass
    return env


# ─── HTTP helpers ───────────────────────────────────────────────────────

def http_json(
    method: str,
    url: str,
    body: Any = None,
    timeout: float = 15,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict[str, str], Any]:
    data = None
    hdrs = {"Accept": "application/json"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            status = resp.status
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        status = exc.code
        resp_headers = {k.lower(): v for k, v in exc.headers.items()}
    try:
        parsed = json.loads(raw.decode("utf-8")) if raw else None
    except (UnicodeDecodeError, json.JSONDecodeError):
        parsed = raw.decode("utf-8", errors="replace")
    return status, resp_headers, parsed


def mock_reset() -> None:
    http_json("POST", f"{MOCK_URL}/__reset", body={}, timeout=5)


def mock_stats() -> dict[str, Any]:
    _, _, body = http_json("GET", f"{MOCK_URL}/__stats", timeout=5)
    return body if isinstance(body, dict) else {}


def wait_for_traffic(row: dict[str, Any], timeout: float = 10.0) -> dict[str, Any]:
    """Wait for asynchronous ingestion to reach the expected counts.

    Some SDKs queue events and flush them on a background thread. Reading the
    mock counters immediately after the HTTP response races that flush: the
    block verdict is synchronous, but the ingest count is not. Poll a bounded
    interval instead of treating an in-flight batch as a missing integration.
    """
    deadline = time.time() + timeout
    stats = mock_stats()
    while time.time() < deadline:
        ingests = int(stats.get("ingests", 0))
        blocks = int(stats.get("blocks", 0))
        if ingests >= 3 and (row.get("mode") != "full" or blocks >= 1):
            break
        time.sleep(0.25)
        stats = mock_stats()
    return stats


def wait_ready(port: int, path: str, timeout: float, proc: subprocess.Popen[bytes]) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            return False
        try:
            with socket.create_connection((MOCK_HOST, port), timeout=1):
                pass
        except OSError:
            time.sleep(0.15)
            continue
        try:
            status, _, _ = http_json("GET", f"http://{MOCK_HOST}:{port}{path}", timeout=3)
            if 200 <= status < 500:
                return True
        except Exception:
            pass
        time.sleep(0.15)
    return False


def port_is_free(port: int) -> bool:
    try:
        with socket.create_connection((MOCK_HOST, port), timeout=0.5):
            return False
    except OSError:
        return True


def wait_port_free(port: int, timeout: float = 8.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if port_is_free(port):
            return True
        time.sleep(0.1)
    return port_is_free(port)


# ─── process helpers ────────────────────────────────────────────────────

def _terminate(proc: subprocess.Popen[bytes]) -> None:
    if proc.poll() is not None:
        return
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass


def _tail(path: Path, limit: int = 4000) -> str:
    try:
        data = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "(no log file)"
    return data[-limit:]


def run_command(
    command: str,
    cwd: Path,
    env: dict[str, str],
    timeout: float,
    log_path: Path,
) -> tuple[bool, str]:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("wb") as log:
        try:
            proc = subprocess.run(
                command,
                cwd=str(cwd),
                env=env,
                shell=True,
                stdout=log,
                stderr=subprocess.STDOUT,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return False, f"command timed out after {timeout:.0f}s: {command}"
    if proc.returncode != 0:
        tail = log_path.read_text(encoding="utf-8", errors="replace")[-4000:]
        return False, f"command failed ({proc.returncode}): {command}\n{tail}"
    return True, ""


# ─── assertions ─────────────────────────────────────────────────────────

def assert_smoke(result: Result, row: dict[str, Any], timeout: float) -> None:
    base = f"http://{MOCK_HOST}:{row['port']}"
    expected = row["expected_framework"]

    status, _, body = http_json("GET", f"{base}/", timeout=timeout)
    ok = status == 200 and isinstance(body, dict) and body.get("ok") is True
    result.add("GET / returns 200 with ok:true", ok, f"status={status} body={body!r}")
    if ok:
        actual = body.get("framework")
        result.add(
            f"GET / framework == {expected!r}",
            actual == expected,
            f"actual={actual!r}",
        )

    status, _, body = http_json("GET", f"{base}/api/todos", timeout=timeout)
    ok = status == 200 and isinstance(body, list) and len(body) >= 2
    result.add(
        "GET /api/todos returns a JSON list of >=2 todos",
        ok,
        f"status={status} body={body!r}",
    )

    status, _, body = http_json(
        "POST", f"{base}/api/todos", {"text": BENIGN_TEXT}, timeout=timeout
    )
    ok = (
        status in (200, 201)
        and isinstance(body, dict)
        and isinstance(body.get("id"), int)
        and body.get("text") == BENIGN_TEXT
        and body.get("completed") is False
    )
    result.add(
        "POST /api/todos (benign) echoes a new todo",
        ok,
        f"status={status} body={body!r}",
    )


def assert_attack(result: Result, row: dict[str, Any], timeout: float) -> None:
    base = f"http://{MOCK_HOST}:{row['port']}"
    status, headers, body = http_json(
        "POST", f"{base}/api/todos", {"text": ATTACK_TEXT}, timeout=timeout
    )
    verdict = str(headers.get("x-argos-verdict", "")).lower()
    body_text = str(body).lower()
    # Most adapters set X-Argos-Verdict. Django's SDK adapter does not, but its
    # 403 body is still the SDK's blocked response ("Access denied" / blocked).
    blocked_body = status == 403 and ("blocked" in body_text or "access denied" in body_text)
    challenged = (
        status in (401, 403, 429)
        and (
            verdict == "block"
            or "x-argos-challenge" in headers
            or blocked_body
        )
    )
    result.add(
        "POST /api/todos (XSS) blocked or challenged by the SDK",
        challenged,
        f"status={status} x-argos-verdict={headers.get('x-argos-verdict')!r} body={body!r}",
    )


def assert_sdk_traffic(result: Result, row: dict[str, Any], stats: dict[str, Any]) -> None:
    ingests = int(stats.get("ingests", 0))
    blocks = int(stats.get("blocks", 0))
    result.add(
        "mock observed >=3 SDK ingest calls",
        ingests >= 3,
        f"ingests={ingests} (the demo may be bypassing the SDK middleware)",
    )
    if row.get("mode") == "full":
        result.add(
            "mock observed the XSS verdict (>=1 BLOCK)",
            blocks >= 1,
            f"blocks={blocks}",
        )


# ─── main per-row flow ──────────────────────────────────────────────────

def prepare_sdk(row: dict[str, Any], defaults: dict[str, Any], log_dir: Path) -> tuple[bool, str]:
    """Install anything the demo needs from its SDK checkout before building.

    Node demos depend on the SDK through ``file:../../../argus-ts``, which npm
    installs as a symlink. A linked package does not get its own dependencies,
    yet ``argus-ts/dist`` imports ``ajv`` and ``fastify-plugin``, so a clean
    checkout dies with ERR_MODULE_NOT_FOUND unless the SDK's production
    dependencies are present. This is exactly what the SDK's own CI does, and
    what a real consumer gets from the published package.
    """
    sdk_dir = (ROOT.parent / row["sdk_path"]).resolve()
    if not sdk_dir.is_dir():
        return False, (
            f"SDK checkout is missing: {sdk_dir}; clone {row['sdk_repo']} to "
            f"{row['sdk_path']} next to this repository (CI does this from the "
            "SDK_READ_TOKEN secret)"
        )
    if row["language"] in ("TypeScript", "JavaScript"):
        if not (sdk_dir / "package.json").is_file():
            return False, f"SDK checkout is missing a package.json: {sdk_dir}"
        if (sdk_dir / "node_modules").is_dir():
            return True, ""
        command = "npm ci --omit=dev --no-audit --no-fund"
        if not (sdk_dir / "package-lock.json").is_file():
            command = "npm install --omit=dev --no-audit --no-fund"
        return run_command(
            command,
            sdk_dir,
            row_env(row, defaults),
            timeout=600,
            log_path=log_dir / f"{row['id']}.sdk.log",
        )
    return True, ""


def run_row(row: dict[str, Any], defaults: dict[str, Any], skip_build: bool, log_dir: Path) -> Result:
    result = Result(
        id=row["id"],
        language=row["language"],
        framework=row["framework"],
        status=row["status"],
        mode=row["mode"],
    )
    started = time.time()
    cwd = ROOT / row["dir"]
    env = row_env(row, defaults)
    env.update({"PORT": str(row["port"]), "ARGOS_BASE_URL": defaults["base_url"]})
    proc: subprocess.Popen[bytes] | None = None
    log_path = log_dir / f"{row['id']}.log"

    try:
        if row["mode"] == "reference" or not row.get("ci", False):
            result.skipped = True
            result.ok = True
            result.add("reference-only row", True, row.get("notes", ""))
            return result

        if not cwd.is_dir():
            result.error = f"missing demo directory: {cwd}"
            return result

        if not skip_build and row.get("build"):
            sdk_ok, sdk_err = prepare_sdk(row, defaults, log_dir)
            if not result.add("SDK prerequisites installed", sdk_ok, sdk_err):
                result.error = sdk_err
                return result
            ok, err = run_command(
                row["build"], cwd, env,
                timeout=float(defaults.get("build_timeout_secs", 900)),
                log_path=log_dir / f"{row['id']}.build.log",
            )
            if not result.add("build", ok, err):
                result.error = err
                return result

        if row["mode"] == "build":
            result.ok = True
            result.add("build-only row compiled", True, row.get("notes", ""))
            return result

        if not row.get("start"):
            result.error = "full row has no start command"
            return result

        if not port_is_free(int(row["port"])):
            result.error = (
                f"port {row['port']} is already in use before the demo starts; "
                "refusing to test a stale process"
            )
            result.add("port is free before start", False, result.error)
            return result

        mock_reset()
        log_file = log_path.open("wb")
        proc = subprocess.Popen(
            row["start"],
            cwd=str(cwd),
            env=env,
            shell=True,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        log_file.close()  # child keeps its fd

        ready = wait_ready(
            int(row["port"]),
            row.get("ready_path", "/"),
            float(row.get("startup_timeout_secs", defaults["startup_timeout_secs"])),
            proc,
        )
        if not result.add("demo starts and answers health check", ready,
                          _tail(log_path)):
            result.error = f"did not become ready on port {row['port']}"
            return result

        timeout = float(defaults["request_timeout_secs"])
        assert_smoke(result, row, timeout)
        assert_attack(result, row, timeout)
        assert_sdk_traffic(result, row, mock_stats())

        result.ok = all(c.ok for c in result.checks)
        if not result.ok:
            failed = [c.name for c in result.checks if not c.ok]
            result.error = "failed checks: " + "; ".join(failed)
        return result
    except Exception as exc:  # pragma: no cover - defensive
        result.error = f"{type(exc).__name__}: {exc}"
        result.ok = False
        result.add("runner exception", False, traceback.format_exc()[-2000:])
        return result
    finally:
        if proc is not None:
            _terminate(proc)
            wait_port_free(int(row["port"]))
        result.duration_secs = time.time() - started


# ─── mock lifecycle ─────────────────────────────────────────────────────

def ensure_mock() -> subprocess.Popen[bytes] | None:
    """Return a started mock process if one is not already listening."""
    try:
        mock_stats()
        return None
    except Exception:
        pass
    script = Path(__file__).resolve().parent / "mock_argos.py"
    proc = subprocess.Popen(
        [sys.executable, str(script), "--host", MOCK_HOST, "--port", str(MOCK_PORT)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    deadline = time.time() + 10
    while time.time() < deadline:
        if proc.poll() is not None:
            raise SystemExit("failed to start mock Argos backend")
        try:
            mock_stats()
            return proc
        except Exception:
            time.sleep(0.1)
    _terminate(proc)
    raise SystemExit("mock Argos backend did not become ready")


# ─── entry point ────────────────────────────────────────────────────────

def select_rows(matrix: dict[str, Any], only: str | None) -> list[dict[str, Any]]:
    rows = matrix["rows"]
    if only:
        wanted = {x.strip() for x in only.split(",") if x.strip()}
        rows = [r for r in rows if r["id"] in wanted]
        missing = wanted - {r["id"] for r in rows}
        if missing:
            raise SystemExit(f"unknown row id(s): {', '.join(sorted(missing))}")
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", help="comma-separated row ids")
    parser.add_argument("--list", action="store_true", help="print rows and exit")
    parser.add_argument("--skip-build", action="store_true", help="do not run build commands")
    parser.add_argument("--include-reference", action="store_true",
                        help="also report reference-only rows as skipped")
    parser.add_argument("--json", help="write machine-readable results to this path")
    parser.add_argument("--results-dir",
                        help="write one JSON result per row into this directory")
    parser.add_argument("--log-dir", default="/tmp/argos-sdk-tests",
                        help="directory for process/build logs")
    args = parser.parse_args(argv)

    matrix = load_matrix()
    if args.list:
        for row in matrix["rows"]:
            print(f"{row['id']:<20} {row['language']:<12} {row['status']:<15} "
                  f"mode={row['mode']:<9} ci={str(row.get('ci', False)).lower()}")
        return 0

    rows = select_rows(matrix, args.only)
    if not args.include_reference:
        rows = [r for r in rows if r.get("ci", False)]

    log_dir = Path(args.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    results_dir = Path(args.results_dir) if args.results_dir else None
    if results_dir:
        results_dir.mkdir(parents=True, exist_ok=True)

    mock_proc = ensure_mock()
    print(f"Argos demo runner | {len(rows)} row(s) | mock={MOCK_URL}"
          + (" (started by runner)" if mock_proc else " (already running)"))
    print("=" * 100)
    results: list[Result] = []
    for row in rows:
        result = run_row(row, matrix["defaults"], args.skip_build, log_dir)
        results.append(result)
        icon = "SKIP" if result.skipped else ("PASS" if result.ok else "FAIL")
        print(f"[{icon}] {result.id:<18} {result.language:<11} {result.framework:<26} "
              f"{result.duration_secs:6.2f}s")
        for check in result.checks:
            print(f"         {'✓' if check.ok else '✗'} {check.name}")
            if not check.ok and check.detail:
                for line in check.detail.splitlines()[-25:]:
                    print(f"           {line[:400]}")
        if result.error and not result.ok:
            print(f"         ! {result.error.splitlines()[0][:400]}")
        if results_dir:
            (results_dir / f"{result.id}.json").write_text(
                json.dumps(result.to_dict(), indent=2) + "\n", encoding="utf-8"
            )
    print("=" * 100)

    passed = sum(1 for r in results if r.ok and not r.skipped)
    failed = [r for r in results if not r.ok]
    skipped = [r for r in results if r.skipped]
    print(f"SUMMARY: {passed} passed, {len(failed)} failed, {len(skipped)} skipped")
    if failed:
        print("FAILED: " + ", ".join(r.id for r in failed))

    if mock_proc is not None:
        _terminate(mock_proc)

    payload = [r.to_dict() for r in results]
    if args.json:
        Path(args.json).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
