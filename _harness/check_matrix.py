#!/usr/bin/env python3
"""Render and verify the README coverage matrix from _harness/matrix.json.

The matrix JSON is the single source of truth.  This script:

* validates the matrix itself (unique ids/ports, required commands, honest
  CI/status pairing),
* renders the README table between the generated markers,
* fails if the committed README has drifted, and
* emits the GitHub Actions strategy matrix.

Usage:
  python3 _harness/check_matrix.py --write
  python3 _harness/check_matrix.py --check
  python3 _harness/check_matrix.py --gh-matrix
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MATRIX_PATH = Path(__file__).resolve().parent / "matrix.json"
README_PATH = ROOT / "README.md"

BEGIN = "<!-- BEGIN GENERATED COVERAGE MATRIX -->"
END = "<!-- END GENERATED COVERAGE MATRIX -->"

ALLOWED_STATUS = {"verified", "build-only", "approximation", "reference-only"}
STATUS_LABEL = {
    "verified": "✅ verified",
    "build-only": "⚙️ build-only",
    "approximation": "≈️ approximation",
    "reference-only": "📄 reference-only",
}
CI_LABEL = {
    "full": "smoke + BLOCK",
    "build": "build only",
}
EXPECTED_CI = {
    "verified": True,
    "build-only": True,
    "approximation": True,
    "reference-only": False,
}


def load_matrix() -> dict:
    with MATRIX_PATH.open(encoding="utf-8") as fh:
        return json.load(fh)


def validate(matrix: dict) -> list[str]:
    errors: list[str] = []
    rows = matrix.get("rows", [])
    if not rows:
        errors.append("matrix has no rows")

    ids: set[str] = set()
    ports: set[int] = set()
    for row in rows:
        rid = row.get("id", "<missing>")
        if rid in ids:
            errors.append(f"duplicate row id: {rid}")
        ids.add(rid)

        status = row.get("status")
        if status not in ALLOWED_STATUS:
            errors.append(f"{rid}: invalid status {status!r}")
        if row.get("ci") is not EXPECTED_CI.get(status):
            errors.append(
                f"{rid}: ci={row.get('ci')} is inconsistent with status={status}"
            )
        if not row.get("dir"):
            errors.append(f"{rid}: missing dir")
        elif not (ROOT / row["dir"]).is_dir():
            errors.append(f"{rid}: demo directory does not exist: {row['dir']}")

        if row.get("ci"):
            if row.get("mode") == "reference":
                errors.append(f"{rid}: CI row cannot have mode=reference")
            if not row.get("build"):
                errors.append(f"{rid}: CI row has no build command")
            if row.get("mode") != "build" and not row.get("start"):
                errors.append(f"{rid}: runnable CI row has no start command")
            port = row.get("port")
            if not isinstance(port, int):
                errors.append(f"{rid}: CI row has no integer port")
            elif port in ports:
                errors.append(f"{rid}: duplicate port {port}")
            else:
                ports.add(port)

        if not row.get("expected_framework"):
            errors.append(f"{rid}: missing expected_framework")

        # Every demo resolves its SDK through a relative path into a sibling
        # checkout, so each row must declare which repository CI has to clone
        # and where it has to place it.
        if not row.get("sdk_repo"):
            errors.append(f"{rid}: missing sdk_repo")
        if not row.get("sdk_path"):
            errors.append(f"{rid}: missing sdk_path")
        elif "/" in row["sdk_path"] or row["sdk_path"].startswith("."):
            errors.append(f"{rid}: sdk_path must be a top-level directory name")

    sdk_paths: dict[str, str] = {}
    for row in rows:
        repo = row.get("sdk_repo")
        path = row.get("sdk_path")
        if not repo or not path:
            continue
        previous = sdk_paths.setdefault(path, repo)
        if previous != repo:
            errors.append(
                f"{row.get('id')}: sdk_path {path!r} is already used for {previous}"
            )

    return errors


def render_table(matrix: dict) -> str:
    lines = [
        "| Language | Framework | Status | What CI executes | Demo | Notes |",
        "|---|---|---|---|---|---|",
    ]
    for row in matrix["rows"]:
        status = row["status"]
        ci = CI_LABEL.get(row["mode"], "not executed") if row.get("ci") else "not executed"
        notes = (row.get("notes") or "").replace("|", "\\|")
        lines.append(
            "| {lang} | {fw} | {status} | {ci} | `{dir}` | {notes} |".format(
                lang=row["language"],
                fw=row["framework"],
                status=STATUS_LABEL[status],
                ci=ci,
                dir=row["dir"],
                notes=notes,
            )
        )
    return "\n".join(lines)


def replace_section(readme: str, table: str) -> str:
    if BEGIN not in readme or END not in readme:
        raise SystemExit(
            f"README.md is missing the generated markers {BEGIN!r} / {END!r}"
        )
    before, rest = readme.split(BEGIN, 1)
    _, after = rest.split(END, 1)
    return f"{before}{BEGIN}\n{table}\n{END}{after}"


def gh_matrix(matrix: dict) -> dict:
    include = [
        {
            "id": row["id"],
            "language": row["language"],
            "framework": row["framework"],
            "status": row["status"],
            "mode": row["mode"],
            "sdk_repo": row["sdk_repo"],
            "sdk_path": row["sdk_path"],
        }
        for row in matrix["rows"]
        if row.get("ci")
    ]
    return {"include": include}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true", help="rewrite the README table")
    group.add_argument("--check", action="store_true", help="fail if README is stale")
    group.add_argument("--gh-matrix", action="store_true", help="emit Actions matrix JSON")
    args = parser.parse_args(argv)

    matrix = load_matrix()
    errors = validate(matrix)
    if errors:
        print("matrix validation failed:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    if args.gh_matrix:
        print(json.dumps(gh_matrix(matrix), separators=(",", ":")))
        return 0

    table = render_table(matrix)
    readme = README_PATH.read_text(encoding="utf-8")
    expected = replace_section(readme, table)

    if args.write:
        README_PATH.write_text(expected, encoding="utf-8")
        print("README coverage matrix regenerated from _harness/matrix.json")
        return 0

    if readme != expected:
        print(
            "README coverage matrix has drifted from _harness/matrix.json.\n"
            "Run: python3 _harness/check_matrix.py --write",
            file=sys.stderr,
        )
        return 1
    print("README coverage matrix matches _harness/matrix.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
