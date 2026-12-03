#!/usr/bin/env python3
"""Fail unless every CI matrix row produced an executed, passing result.

Each demo job uploads ``<id>.json`` from the runner.  The summary job downloads
all of them and calls this script.  Missing, skipped, or failed rows fail the
job — that is what prevents the README matrix from drifting ahead of CI.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MATRIX_PATH = Path(__file__).resolve().parent / "matrix.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", required=True)
    args = parser.parse_args(argv)

    with MATRIX_PATH.open(encoding="utf-8") as fh:
        matrix = json.load(fh)

    expected = {
        row["id"]: row for row in matrix["rows"] if row.get("ci")
    }
    results_dir = Path(args.results_dir)
    seen: dict[str, dict] = {}
    problems: list[str] = []
    demo_result = os.environ.get("DEMO_RESULT")
    if demo_result and demo_result != "success":
        problems.append(f"matrix job result was {demo_result!r}, not 'success'")

    for path in sorted(results_dir.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            problems.append(f"{path.name}: unreadable result: {exc}")
            continue
        rid = data.get("id")
        if not rid:
            problems.append(f"{path.name}: result has no id")
            continue
        if rid in seen:
            problems.append(f"{rid}: duplicate result file")
        seen[rid] = data

    missing = sorted(set(expected) - set(seen))
    extra = sorted(set(seen) - set(expected))
    if missing:
        problems.append("rows did not execute: " + ", ".join(missing))
    if extra:
        problems.append("unexpected result rows: " + ", ".join(extra))

    for rid, row in expected.items():
        result = seen.get(rid)
        if not result:
            continue
        if result.get("skipped"):
            problems.append(f"{rid}: was skipped")
        if not result.get("ok"):
            problems.append(f"{rid}: failed ({result.get('error') or 'no error recorded'})")
        if result.get("mode") != row["mode"]:
            problems.append(
                f"{rid}: result mode {result.get('mode')!r} != matrix mode {row['mode']!r}"
            )
        if result.get("status") != row["status"]:
            problems.append(
                f"{rid}: result status {result.get('status')!r} != matrix status {row['status']!r}"
            )

    if problems:
        print("CI coverage check FAILED:", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 1

    print(
        f"CI coverage check passed: {len(expected)}/{len(expected)} matrix rows "
        "executed and passed"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
