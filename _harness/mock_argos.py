#!/usr/bin/env python3
"""Deterministic local stand-in for the Argos API.

The framework demos in this repository point their SDK at ``ARGOS_BASE_URL``.
For tests that URL is this server, not the production gateway.  That makes the
test runner hermetic: no API key, no network, no ML verdict drift, and no
fail-open behaviour hiding a broken middleware.

The mock is deliberately *not* a reimplementation of Argos.  It implements the
tiny wire contract the SDKs depend on:

* ``GET  /api/v1/me``                          -> environment id
* ``GET  /api/v1/spec``                        -> empty OpenAPI document
* ``GET  /api/v1/admin/blocklist/ip/check``    -> not blocked
* ``GET  /api/v1/admin/blocklist/user/check``  -> not blocked
* ``POST /api/v1/ingest``                      -> ALLOW or BLOCK
* ``POST /api/v1/ingest/batch``                -> ALLOW or BLOCK

An ingest request is BLOCKed when its payload body contains a known attack
marker (XSS / SQLi), which is exactly the contract the demos advertise.
Anything else is allowed.

Operational endpoints used only by the test runner:

* ``POST /__reset``  -> reset counters
* ``GET  /__stats``  -> counters + a short request log
"""

from __future__ import annotations

import argparse
import json
import re
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

# Keep this list intentionally small and exact.  Tests depend on the benign
# text *not* matching and the malicious text *always* matching.
ATTACK_PATTERNS = [
    re.compile(r"<\s*script", re.IGNORECASE),
    re.compile(r"javascript\s*:", re.IGNORECASE),
    re.compile(r"onerror\s*=", re.IGNORECASE),
    re.compile(r"union\s+select", re.IGNORECASE),
    re.compile(r";\s*drop\s+table", re.IGNORECASE),
    re.compile(r"\.\./\.\./\.\./", re.IGNORECASE),
]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _is_attack(value: Any) -> bool:
    """Recursively look for an attack marker in any string value."""
    if isinstance(value, str):
        return any(p.search(value) for p in ATTACK_PATTERNS)
    if isinstance(value, dict):
        return any(_is_attack(v) for v in value.values())
    if isinstance(value, (list, tuple)):
        return any(_is_attack(v) for v in value)
    return False


def _block_body(reason: str = "xss") -> dict[str, Any]:
    return {
        # Some SDKs (Java) require an id on a 403 ingest response before they
        # will parse it as a verdict rather than an error.
        "id": "evt_mock_block",
        "event_id": "evt_mock_block",
        "verdict": "BLOCK",
        "signal": "BLOCK",
        "decision": {"verdict": "BLOCK", "reason": reason},
        "reason": reason,
        "anomaly_score": 0.97,
        "time": _now(),
    }


def _allow_body() -> dict[str, Any]:
    return {
        "id": "evt_mock_allow",
        "event_id": "evt_mock_allow",
        "verdict": "ALLOW",
        "signal": "ALLOW",
        "decision": {"verdict": "ALLOW", "reason": "benign"},
        "anomaly_score": 0.01,
        "time": _now(),
    }


class State:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.reset()

    def reset(self) -> None:
        with self.lock:
            self.requests = 0
            self.ingests = 0
            self.blocks = 0
            self.paths: list[str] = []
            self.log: list[dict[str, Any]] = []

    def record(self, method: str, path: str, attack: bool = False) -> None:
        with self.lock:
            self.requests += 1
            self.paths.append(f"{method} {path}")
            if len(self.paths) > 200:
                del self.paths[:100]
            self.log.append({"t": _now(), "method": method, "path": path, "attack": attack})
            if len(self.log) > 200:
                del self.log[:100]

    def snapshot(self) -> dict[str, Any]:
        with self.lock:
            return {
                "requests": self.requests,
                "ingests": self.ingests,
                "blocks": self.blocks,
                "paths": list(self.paths),
                "log": list(self.log),
            }


STATE = State()


class Handler(BaseHTTPRequestHandler):
    server_version = "ArgosMock/1.0"
    protocol_version = "HTTP/1.1"

    # Silence the default noisy logging; the runner reports failures itself.
    def log_message(self, fmt: str, *args: Any) -> None:  # noqa: A003
        return

    def _send(self, status: int, body: Any) -> None:
        raw = json.dumps(body, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self) -> Any:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return None
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return {"_raw": raw.decode("utf-8", errors="replace")}

    # ── GET ─────────────────────────────────────────────────────────────
    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        STATE.record("GET", path)

        if path == "/__stats":
            self._send(200, STATE.snapshot())
        elif path == "/api/v1/me":
            self._send(200, {"environment_id": "00000000-0000-4000-8000-000000000001", "org_id": "org_mock"})
        elif path == "/api/v1/spec":
            self._send(200, {"id": "spec_mock", "spec": "", "validation_mode": "shadow"})
        elif path in (
            "/api/v1/admin/blocklist/ip/check",
            "/api/v1/admin/blocklist/user/check",
        ):
            query = parse_qs(parsed.query)
            # An explicit blocked IP lets the runner also prove the fail-fast
            # blocklist path, without affecting the normal 127.0.0.1 flow.
            blocked = query.get("ip", [""])[0] == "198.51.100.66"
            self._send(200, {"blocked": blocked, "reason": "mock blocked" if blocked else ""})
        elif path == "/api/v1/admin/blocklist":
            self._send(200, [])
        elif path.startswith("/api/v1/events/") and path.endswith("/decision"):
            self._send(200, {"verdict": "ALLOW", "reason": "benign"})
        elif path in ("/healthz", "/api/v1/healthz"):
            self._send(200, {"ok": True})
        else:
            self._send(404, {"error": "not_found", "path": path})

    # ── POST ────────────────────────────────────────────────────────────
    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        body = self._read_json()
        STATE.record("POST", path)

        if path == "/__reset":
            STATE.reset()
            self._send(200, {"ok": True})
            return

        if path == "/api/v1/ingest":
            payload = (body or {}).get("payload") if isinstance(body, dict) else body
            attack = _is_attack(payload)
            with STATE.lock:
                STATE.ingests += 1
                if attack:
                    STATE.blocks += 1
            if attack:
                self._send(403, _block_body())
            else:
                self._send(200, _allow_body())
            return

        if path == "/api/v1/ingest/batch":
            payloads = (body or {}).get("payloads") if isinstance(body, dict) else body
            attack = _is_attack(payloads)
            with STATE.lock:
                STATE.ingests += 1
                if attack:
                    STATE.blocks += 1
            if attack:
                self._send(403, _block_body())
            else:
                self._send(200, {"events": [_allow_body()]})
            return

        if path == "/api/v1/admin/blocklist":
            self._send(200, {
                "id": "blk_mock",
                "type": "ip",
                "value": (body or {}).get("value", "127.0.0.1"),
                "reason": (body or {}).get("reason", ""),
            })
            return

        self._send(404, {"error": "not_found", "path": path})

    def do_DELETE(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        STATE.record("DELETE", parsed.path)
        self._send(200, {"ok": True})


def main() -> None:
    parser = argparse.ArgumentParser(description="Argos mock API")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=19700)
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    server.daemon_threads = True
    print(f"[mock] listening on http://{args.host}:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
