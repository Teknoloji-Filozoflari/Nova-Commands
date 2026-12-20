#!/usr/bin/env python3
"""Work list + import tool for bank translation overlays (translations/).

  todo   List strings that still need a translation (missing or stale) as JSON.
  apply  Write translated strings from such a JSON file into overlay files.

Typical flow for a translator (human or machine):

  python scripts/translate_bank.py todo --lang az --fields summary,description \
      --out /tmp/az-todo.json
  # fill "text" for each item, keep "src" untouched
  python scripts/translate_bank.py apply /tmp/az-todo.json

`apply` always writes ``status: machine``. Only a human reviewer edits an
overlay file to ``status: reviewed`` after reading every string in it.
Strings whose ``src`` no longer matches the source, or that drop inline
`code` present in both tr and en, are rejected.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_catalog  # noqa: E402
from bank_i18n import (  # noqa: E402
    KINDS,
    TARGET_LANGS,
    TRANSLATIONS_DIR,
    Overlay,
    dump_overlay,
    field_group,
    get_path,
    is_localized,
    iter_localized,
    load_overlays,
    missing_code_spans,
    overlay_path,
    source_hash,
)


def load_entries() -> dict[str, list[dict]]:
    return {
        "command": build_catalog.load_yaml_dir_commands(build_catalog.COMMANDS_DIR),
        "concept": build_catalog.load_concepts(build_catalog.CONCEPTS_DIR),
        "task": build_catalog.load_tasks(build_catalog.TASKS_DIR),
        "profile": build_catalog.load_profiles(build_catalog.PROFILES_DIR),
    }


def cmd_todo(args: argparse.Namespace) -> int:
    langs = args.lang or list(TARGET_LANGS)
    kinds = args.kind or list(KINDS)
    fields = set(filter(None, (args.fields or "").split(",")))
    overlays, errors = load_overlays(args.translations_dir)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    have = {(o.lang, o.kind, o.id): o.strings for o in overlays}
    entries = load_entries()
    items = []
    for kind in kinds:
        for entry in entries[kind]:
            for path, mapping in iter_localized(entry):
                if fields and field_group(path) not in fields:
                    continue
                src = source_hash(mapping["tr"], mapping["en"])
                for lang in langs:
                    done = have.get((lang, kind, entry["id"]), {}).get(path)
                    if done and done["src"] == src:
                        continue
                    items.append(
                        {
                            "lang": lang,
                            "kind": kind,
                            "id": entry["id"],
                            "path": path,
                            "src": src,
                            "tr": mapping["tr"],
                            "en": mapping["en"],
                            "text": "",
                        }
                    )
    out = json.dumps(items, ensure_ascii=False, indent=1)
    if args.out:
        Path(args.out).write_text(out + "\n", encoding="utf-8")
        print(f"{len(items)} string(s) to translate -> {args.out}")
    else:
        print(out)
    return 0


def cmd_apply(args: argparse.Namespace) -> int:
    items = []
    for name in args.files:
        data = json.loads(Path(name).read_text(encoding="utf-8"))
        if not isinstance(data, list):
            print(f"{name}: expected a JSON list", file=sys.stderr)
            return 1
        items.extend(data)
    overlays, errors = load_overlays(args.translations_dir)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    by_key = {(o.lang, o.kind, o.id): o for o in overlays}
    entries = {k: {e["id"]: e for e in v} for k, v in load_entries().items()}
    rejected: list[str] = []
    touched: set[tuple[str, str, str]] = set()
    for item in items:
        lang, kind, eid, path = (
            item.get("lang"),
            item.get("kind"),
            item.get("id"),
            item.get("path"),
        )
        text = (item.get("text") or "").strip()
        where = f"{lang}/{kind}/{eid}:{path}"
        if not text:
            continue
        if lang not in TARGET_LANGS or kind not in KINDS:
            rejected.append(f"{where}: bad lang/kind")
            continue
        entry = entries[kind].get(eid)
        mapping = get_path(entry, path) if entry else None
        if not is_localized(mapping):
            rejected.append(f"{where}: no localized text at this path")
            continue
        src = source_hash(mapping["tr"], mapping["en"])
        if item.get("src") != src:
            rejected.append(f"{where}: source text changed since the work list")
            continue
        lost = missing_code_spans(mapping, text)
        if lost:
            rejected.append(f"{where}: dropped inline code {', '.join(lost)}")
            continue
        key = (lang, kind, eid)
        ov = by_key.get(key)
        if ov is None:
            ov = Overlay(
                overlay_path(lang, kind, eid, args.translations_dir),
                lang,
                kind,
                eid,
                "machine",
            )
            by_key[key] = ov
        ov.strings[path] = {"src": src, "text": text}
        # New unreviewed text: the file as a whole is no longer human-reviewed.
        ov.status = "machine"
        touched.add(key)
    for key in sorted(touched):
        ov = by_key[key]
        entry = entries[ov.kind][ov.id]
        order = [p for p, _ in iter_localized(entry)]
        ov.strings = {
            p: ov.strings[p] for p in sorted(ov.strings, key=lambda p: (
                order.index(p) if p in order else len(order), p
            ))
        }
        ov.path.parent.mkdir(parents=True, exist_ok=True)
        ov.path.write_text(dump_overlay(ov), encoding="utf-8")
    print(f"wrote {len(touched)} overlay file(s)")
    if rejected:
        print(f"rejected {len(rejected)} string(s):", file=sys.stderr)
        for r in rejected:
            print(f"  - {r}", file=sys.stderr)
        return 2
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--translations-dir", type=Path, default=TRANSLATIONS_DIR)
    sub = parser.add_subparsers(dest="cmd", required=True)
    todo = sub.add_parser("todo", help="list missing or stale strings as JSON")
    todo.add_argument("--lang", action="append", choices=TARGET_LANGS)
    todo.add_argument("--kind", action="append", choices=sorted(KINDS))
    todo.add_argument(
        "--fields",
        help="comma list of field groups, e.g. summary,description,flags[].meaning",
    )
    todo.add_argument("--out")
    apply = sub.add_parser("apply", help="write translated JSON items to overlays")
    apply.add_argument("files", nargs="+")
    args = parser.parse_args()
    return cmd_todo(args) if args.cmd == "todo" else cmd_apply(args)


if __name__ == "__main__":
    raise SystemExit(main())
