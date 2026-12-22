"""Review board (docs/REVIEW_BOARD.md) and the human-review helper."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


def _module(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


board = _module("review_board")
mark = _module("mark_reviewed")


def test_committed_board_is_current() -> None:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "review_board.py"), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr


def test_board_counts_match_bank() -> None:
    data = board.collect()
    commands = data["commands"]
    drafts = [c for c in commands if c["status"] == "draft"]
    text = board.render(data)
    assert f"| Commands | {len(commands)} |" in text
    # Every draft is queued exactly once, and nothing else is.
    for c in commands:
        link = f"[`{c['id']}`](../{c['path']})"
        assert text.count(link) == (1 if c["status"] == "draft" else 0), c["id"]
    tier_total = sum(
        int(line.rsplit("(", 1)[1].rstrip(")"))
        for line in text.splitlines()
        if line.startswith("### ")
    )
    assert tier_total == len(drafts)


def test_destructive_drafts_come_first() -> None:
    assert board._tier({"risk": "destructive", "learning_level": "beginner"}) == "1"
    assert board._tier({"risk": "dangerous"}) == "1"
    assert board._tier({"risk": "safe", "learning_level": "beginner"}) == "2"
    assert board._tier({"risk": "caution", "learning_level": "advanced"}) == "3"


DRAFT = """\
schema_version: 2
id: demo
category: text
risk: safe
flags:
- flag: -a
  meaning:
    tr: A.
    en: A.
  verified: false
- flag: -b
  meaning:
    tr: B.
    en: B.
  verified: false
examples:
- command: demo -a
  risk: safe
verification:
  status: draft
  sources:
  - man 1 demo
  notes: Examples adapted from tldr-pages (CC BY 4.0); AI draft, needs human review.
nova:
  concepts:
  - text-processing
"""


def test_promote_changes_only_verification_and_flags() -> None:
    out = mark.promote(
        DRAFT,
        reviewer="Ada",
        date="2026-12-20",
        note="Examples adapted from tldr-pages (CC BY 4.0); checked against man 1 demo.",
        flags=True,
    )
    before, after = yaml.safe_load(DRAFT), yaml.safe_load(out)
    assert after["verification"] == {
        "status": "reviewed",
        "sources": ["man 1 demo"],
        "notes": "Examples adapted from tldr-pages (CC BY 4.0); checked against man 1 demo.",
        "last_reviewed": "2026-12-20",
        "reviewer": "Ada",
    }
    assert [f["verified"] for f in after["flags"]] == [True, True]
    for key in ("examples", "nova", "id", "risk"):
        assert after[key] == before[key]
    # Lines outside the two blocks are untouched.
    assert out.startswith(DRAFT.split("verification:")[0].replace("verified: false", "verified: true"))
    assert out.endswith("nova:\n  concepts:\n  - text-processing\n")


def test_promote_keeps_flags_unless_asked() -> None:
    out = mark.promote(DRAFT, reviewer="Ada", date="2026-12-20", note="Checked.")
    assert [f["verified"] for f in yaml.safe_load(out)["flags"]] == [False, False]


def test_promote_refuses_a_note_that_still_says_draft() -> None:
    with pytest.raises(mark.ReviewError, match="--note"):
        mark.promote(DRAFT, reviewer="Ada", date="2026-12-20")


def test_promote_refuses_without_sources() -> None:
    text = DRAFT.replace("  sources:\n  - man 1 demo\n", "")
    with pytest.raises(mark.ReviewError, match="sources"):
        mark.promote(text, reviewer="Ada", date="2026-12-20", note="Checked.")


def test_promote_refuses_already_verified() -> None:
    text = DRAFT.replace("status: draft", "status: verified")
    with pytest.raises(mark.ReviewError, match="already"):
        mark.promote(text, reviewer="Ada", date="2026-12-20", note="Checked.")


@pytest.mark.parametrize("name", ["claude", "AI", "bot", "nova-commands-bootstrap", " "])
def test_cli_requires_a_person(name: str) -> None:
    assert mark.main(["tar", "--reviewer", name, "--dry-run"]) == 2


def test_cli_dry_run_writes_nothing(tmp_path: Path) -> None:
    path = mark.find_entry("bzip2")
    before = path.read_text(encoding="utf-8")
    code = mark.main(["bzip2", "--reviewer", "Ada", "--note", "Checked.", "--dry-run"])
    assert code == 0
    assert path.read_text(encoding="utf-8") == before


def test_every_real_draft_can_be_promoted_cleanly() -> None:
    """The text edit must work on every committed draft file, not just the fixture."""
    for path in sorted((ROOT / "commands").glob("*/*.yaml")):
        text = path.read_text(encoding="utf-8")
        data = yaml.safe_load(text)
        if data["verification"]["status"] != "draft":
            continue
        out = mark.promote(
            text, reviewer="Ada", date="2026-12-20", note="Checked.", flags=True, label=path.name
        )
        after = yaml.safe_load(out)
        assert after["verification"]["status"] == "reviewed", path.name
        assert all(f.get("verified") for f in after.get("flags") or []), path.name
