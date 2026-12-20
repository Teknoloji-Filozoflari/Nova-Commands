#!/usr/bin/env python3
"""Record a human review: move entries from ``draft`` to ``reviewed`` (or ``verified``).

Run this only after a person has checked the entry against its sources
(see docs/REVIEWING.md). The script edits nothing but the ``verification``
block and, with ``--flags``, the ``verified`` marks of the command's flags.
The rest of the YAML file stays byte for byte as it was.

Examples:
    python scripts/mark_reviewed.py tar gzip --reviewer "Ada Lovelace"
    python scripts/mark_reviewed.py tar --reviewer ada --flags
    python scripts/mark_reviewed.py tar --reviewer ada --note "Checked against man 1 tar (GNU tar 1.35)."
    python scripts/mark_reviewed.py tar --reviewer ada --status verified --flags
    python scripts/mark_reviewed.py tar --reviewer ada --dry-run

Then rebuild: python scripts/build_catalog.py && python scripts/review_board.py
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]

# A review record names the person who did it. Placeholder or automation names
# would make the status claim something nobody checked.
NOT_A_PERSON = re.compile(
    r"^(ai|bot|claude|gpt|chatgpt|copilot|agent|llm|automation|auto|ci|"
    r"nova-commands-bootstrap|bootstrap|unknown|n/?a|none|-)$",
    re.IGNORECASE,
)
# Notes that describe the entry as an unreviewed draft would contradict the new
# status, so the reviewer must rewrite them with --note.
DRAFT_NOTE = re.compile(r"draft|needs human review|not human-verified|not run-tested", re.I)


class ReviewError(Exception):
    pass


def find_entry(entry_id: str, root: Path = ROOT) -> Path:
    candidates = list((root / "commands").glob(f"*/{entry_id}.yaml"))
    for kind in ("concepts", "tasks", "profiles"):
        candidates.append(root / kind / f"{entry_id}.yaml")
    found = [p for p in candidates if p.is_file()]
    if not found:
        raise ReviewError(f"{entry_id}: no command, concept, task or profile with this id")
    if len(found) > 1:
        rels = ", ".join(p.relative_to(root).as_posix() for p in found)
        raise ReviewError(f"{entry_id}: ambiguous id ({rels})")
    return found[0]


def _block_span(lines: list[str], key: str) -> tuple[int, int] | None:
    """Line range [start, end) of a top-level ``key:`` block."""
    start = next((i for i, line in enumerate(lines) if line.rstrip("\n") == f"{key}:"), None)
    if start is None:
        return None
    end = start + 1
    while end < len(lines) and (lines[end].startswith((" ", "-")) or not lines[end].strip()):
        end += 1
    return start, end


def promote(
    text: str,
    *,
    reviewer: str,
    date: str,
    status: str = "reviewed",
    note: str | None = None,
    flags: bool = False,
    label: str = "entry",
) -> str:
    data = yaml.safe_load(text)
    ver = dict(data.get("verification") or {})
    if ver.get("status") == "verified" or (ver.get("status") == status and not flags):
        raise ReviewError(f"{label}: already {ver.get('status')}")
    if not ver.get("sources"):
        raise ReviewError(f"{label}: add verification.sources before marking it {status}")
    if note is None and DRAFT_NOTE.search(str(ver.get("notes") or "")):
        raise ReviewError(
            f"{label}: its note still calls it a draft ({ver['notes']!r}); "
            "pass --note with a new note (keep any source credit it carries)"
        )

    new_ver = {"status": status, "sources": ver["sources"]}
    notes = note if note is not None else ver.get("notes")
    if notes:
        new_ver["notes"] = notes
    new_ver["last_reviewed"] = date
    new_ver["reviewer"] = reviewer
    block = yaml.safe_dump(
        {"verification": new_ver}, allow_unicode=True, sort_keys=False, width=100
    )

    lines = text.splitlines(keepends=True)
    span = _block_span(lines, "verification")
    if span is None:
        raise ReviewError(f"{label}: no top-level verification block")
    lines[span[0] : span[1]] = block.splitlines(keepends=True)

    if flags:
        fspan = _block_span(lines, "flags")
        if fspan is not None:
            for i in range(*fspan):
                if lines[i].rstrip("\n") == "  verified: false":
                    lines[i] = "  verified: true\n"
    out = "".join(lines)

    check = yaml.safe_load(out)
    if {k: v for k, v in check.items() if k not in ("verification", "flags")} != {
        k: v for k, v in data.items() if k not in ("verification", "flags")
    }:
        raise ReviewError(f"{label}: edit would change fields outside verification/flags")
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Record a human review of draft bank entries.",
        epilog="See docs/REVIEWING.md for the review checklist.",
    )
    parser.add_argument("ids", nargs="+", help="command / concept / task / profile ids")
    parser.add_argument("--reviewer", required=True, help="name or GitHub handle of the person")
    parser.add_argument("--status", choices=("reviewed", "verified"), default="reviewed")
    parser.add_argument("--flags", action="store_true", help="mark every listed flag verified")
    parser.add_argument("--note", help="replace verification.notes")
    parser.add_argument("--date", help="review date YYYY-MM-DD (default: today, UTC)")
    parser.add_argument("--dry-run", action="store_true", help="show what would change")
    args = parser.parse_args(argv)

    reviewer = args.reviewer.strip()
    if not reviewer or NOT_A_PERSON.match(reviewer):
        print(f"--reviewer must name the person who reviewed, not {reviewer!r}", file=sys.stderr)
        return 2
    date = args.date or dt.datetime.now(dt.timezone.utc).date().isoformat()
    try:
        dt.date.fromisoformat(date)
    except ValueError:
        print(f"--date must be YYYY-MM-DD, got {date!r}", file=sys.stderr)
        return 2

    failed = 0
    for entry_id in args.ids:
        try:
            path = find_entry(entry_id)
            rel = path.relative_to(ROOT).as_posix()
            text = path.read_text(encoding="utf-8")
            new = promote(
                text,
                reviewer=reviewer,
                date=date,
                status=args.status,
                note=args.note,
                flags=args.flags,
                label=rel,
            )
        except ReviewError as err:
            print(f"skip {err}", file=sys.stderr)
            failed += 1
            continue
        if args.dry_run:
            print(f"would mark {rel} {args.status}")
            continue
        path.write_text(new, encoding="utf-8", newline="\n")
        print(f"marked {rel} {args.status}")

    if not args.dry_run and failed < len(args.ids):
        print(
            "next: python scripts/validate_catalog.py && python scripts/build_catalog.py "
            "&& python scripts/review_board.py"
        )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
