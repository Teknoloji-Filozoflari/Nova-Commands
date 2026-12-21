"""Translation overlays (translations/<lang>/) — merge, staleness, honesty."""

from __future__ import annotations

import copy
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_catalog  # noqa: E402
from bank_i18n import (  # noqa: E402
    TARGET_LANGS,
    Overlay,
    apply_overlays,
    coverage_markdown,
    iter_localized,
    load_overlays,
    source_hash,
)

TRANSLATE = ROOT / "scripts" / "translate_bank.py"
HEADLINE = {"name", "title", "summary", "intro", "description"}
TRANSLATED = ("ru", "az", "uz", "kk", "tk")


def _entries() -> dict[str, list[dict]]:
    return {
        "command": build_catalog.load_yaml_dir_commands(build_catalog.COMMANDS_DIR),
        "concept": build_catalog.load_concepts(build_catalog.CONCEPTS_DIR),
        "task": build_catalog.load_tasks(build_catalog.TASKS_DIR),
        "profile": build_catalog.load_profiles(build_catalog.PROFILES_DIR),
    }


def _catalog() -> dict:
    return json.loads((ROOT / "metadata" / "catalog.json").read_text(encoding="utf-8"))


def test_overlays_parse_and_apply_cleanly() -> None:
    overlays, errors = load_overlays()
    assert not errors, errors
    assert overlays, "expected translation overlays under translations/"
    report = apply_overlays(_entries(), overlays)
    assert not report.problems(), report.problems()
    assert not report.stale, f"stale translations committed: {report.stale[:5]}"


def test_overlay_status_is_machine_or_reviewed_and_never_source_side() -> None:
    overlays, _ = load_overlays()
    assert {o.status for o in overlays} <= {"machine", "reviewed"}
    for kind, items in _entries().items():
        for item in items:
            assert "translations" not in item, f"{kind} {item['id']}: build-only key"
            for _path, mapping in iter_localized(item):
                assert set(mapping) == {"tr", "en"}, (
                    f"{kind} {item['id']}: extra languages belong in translations/"
                )


def test_catalog_has_first_batch_headline_text_with_status() -> None:
    cat = _catalog()
    for key in ("commands", "concepts", "tasks", "profiles"):
        for entry in cat[key]:
            status = entry.get("translations") or {}
            for lang in TRANSLATED:
                assert status.get(lang) in {"machine", "reviewed"}, (key, entry["id"])
            for path, mapping in iter_localized(entry):
                if path.split("/")[0] in HEADLINE and "/" not in path:
                    for lang in TRANSLATED:
                        assert mapping.get(lang, "").strip(), (key, entry["id"], path, lang)


def test_stale_translation_is_skipped() -> None:
    entries = {"command": [copy.deepcopy(_entries()["command"][0])]}
    cmd = entries["command"][0]
    good = source_hash(cmd["summary"]["tr"], cmd["summary"]["en"])
    ov = Overlay(Path("x.yaml"), "az", "command", cmd["id"], "machine", {
        "summary": {"src": good, "text": "test"},
        "description": {"src": "000000000000", "text": "köhnə"},
    })
    report = apply_overlays(entries, [ov])
    assert cmd["summary"]["az"] == "test"
    assert "az" not in cmd["description"]
    assert len(report.stale) == 1
    assert cmd["translations"] == {"az": "machine"}


def test_dropped_inline_code_is_rejected() -> None:
    entry = {
        "id": "demo",
        "summary": {"tr": "`ls -la` çalıştır.", "en": "Run `ls -la`."},
    }
    src = source_hash(entry["summary"]["tr"], entry["summary"]["en"])
    ov = Overlay(Path("x.yaml"), "kk", "command", "demo", "machine", {
        "summary": {"src": src, "text": "ls -la іске қосыңыз."},
    })
    report = apply_overlays({"command": [entry]}, [ov])
    assert "kk" not in entry["summary"]
    assert report.problems()


def test_translate_apply_always_writes_machine(tmp_path: Path) -> None:
    cmd = _entries()["command"][0]
    item = {
        "lang": "uz",
        "kind": "command",
        "id": cmd["id"],
        "path": "summary",
        "src": source_hash(cmd["summary"]["tr"], cmd["summary"]["en"]),
        "text": "Sinov matni.",
    }
    work = tmp_path / "todo.json"
    work.write_text(json.dumps([item]), encoding="utf-8")
    out = tmp_path / "translations"
    proc = subprocess.run(
        [sys.executable, str(TRANSLATE), "--translations-dir", str(out), "apply", str(work)],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    written = (out / "uz" / "commands" / f"{cmd['id']}.yaml").read_text(encoding="utf-8")
    assert "status: machine" in written
    assert "Sinov matni." in written


def test_coverage_doc_is_current() -> None:
    entries = _entries()
    overlays, _ = load_overlays()
    report = apply_overlays(entries, overlays)
    expected = coverage_markdown(entries, report)
    actual = (ROOT / "docs" / "I18N_COVERAGE.md").read_text(encoding="utf-8")
    assert actual == expected, "run scripts/build_catalog.py to refresh docs/I18N_COVERAGE.md"


@pytest.mark.parametrize("lang", TRANSLATED)
def test_script_matches_nova_ui(lang: str) -> None:
    """az/uz/tk Latin, ru/kk Cyrillic; uz uses U+02BB for oʻ/gʻ, not ASCII quotes."""
    cyr = re.compile(r"[\u0400-\u04FF]")
    texts = [
        s["text"]
        for o in load_overlays()[0]
        if o.lang == lang
        for s in o.strings.values()
    ]
    assert texts
    plain = [re.sub(r"`[^`\n]+`", "", t) for t in texts]
    if lang in ("ru", "kk"):
        share = sum(bool(cyr.search(t)) for t in plain) / len(plain)
        assert share > 0.95
    else:
        assert not any(cyr.search(t) for t in plain)
    if lang == "uz":
        assert not any(re.search(r"\b[oOgG]'", t) for t in plain)


def test_target_langs_match_nova_reader() -> None:
    assert TARGET_LANGS == ("ru", "az", "uz", "kk", "tk")
