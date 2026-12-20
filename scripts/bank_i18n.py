"""Bank translation overlays (ru / az / uz / kk / tk) — shared helpers.

Source YAML under ``commands/``, ``concepts/``, ``tasks/`` and ``profiles/``
stays bilingual (``tr`` + ``en``, both required). Extra languages live in
separate overlay files and are merged into the built catalog only:

    translations/<lang>/<kind-dir>/<id>.yaml

    lang: az
    kind: command            # command | concept | task | profile
    id: tar
    status: machine          # machine | reviewed (reviewed = a human checked it)
    strings:
      summary:
        src: 1a2b3c4d5e6f    # source_hash(tr, en) of the text it translates
        text: Tar arxivlərini yaradır və ya açır.
      flags/0/meaning:
        src: ...
        text: ...

A string is applied only while its ``src`` still matches the current
``tr``/``en`` pair. When the source text changes the translation goes
*stale*: the build skips it (Nova then falls back to ``en``) and the
coverage report counts it until someone re-translates it.

Policy (same spirit as verification): machine translations are never marked
``reviewed`` by tooling. Only a human who read the text may set
``status: reviewed``.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator

import yaml

ROOT = Path(__file__).resolve().parents[1]
TRANSLATIONS_DIR = ROOT / "translations"

BASE_LANGS = ("tr", "en")
# Nova UI languages beyond the bilingual base (src/commands/bank.rs LocalizedString).
TARGET_LANGS = ("ru", "az", "uz", "kk", "tk")
ALL_LANGS = BASE_LANGS + TARGET_LANGS
STATUSES = ("machine", "reviewed")

# kind -> (overlay dir name, catalog list key)
KINDS = {
    "command": "commands",
    "concept": "concepts",
    "task": "tasks",
    "profile": "profiles",
}

_CODE_SPAN = re.compile(r"`[^`\n]+`")


def source_hash(tr: str, en: str) -> str:
    """Short, stable fingerprint of the tr/en pair a translation was made from."""
    digest = hashlib.sha256(f"{tr}\x1f{en}".encode("utf-8")).hexdigest()
    return digest[:12]


def is_localized(value: Any) -> bool:
    """A localized mapping: tr + en strings, optional extra language strings."""
    if not isinstance(value, dict):
        return False
    if not all(k in value for k in BASE_LANGS):
        return False
    if any(k not in ALL_LANGS for k in value):
        return False
    return all(isinstance(v, str) for v in value.values())


def iter_localized(entry: Any, prefix: str = "") -> Iterator[tuple[str, dict]]:
    """Yield ``(path, mapping)`` for every localized mapping in an entry.

    Paths use ``/`` with list indexes, e.g. ``flags/0/meaning``.
    """
    if is_localized(entry):
        yield prefix, entry
        return
    if isinstance(entry, dict):
        for key, value in entry.items():
            yield from iter_localized(value, f"{prefix}/{key}" if prefix else str(key))
    elif isinstance(entry, list):
        for i, value in enumerate(entry):
            yield from iter_localized(value, f"{prefix}/{i}" if prefix else str(i))


def get_path(entry: Any, path: str) -> Any:
    node = entry
    for part in path.split("/"):
        if isinstance(node, list):
            if not part.isdigit() or int(part) >= len(node):
                return None
            node = node[int(part)]
        elif isinstance(node, dict):
            if part not in node:
                return None
            node = node[part]
        else:
            return None
    return node


def field_group(path: str) -> str:
    """Path with list indexes collapsed: ``flags/3/meaning`` -> ``flags[].meaning``."""
    out: list[str] = []
    for part in path.split("/"):
        if part.isdigit():
            if out:
                out[-1] += "[]"
            else:
                out.append("[]")
        else:
            out.append(part)
    return ".".join(out)


def code_spans(text: str) -> list[str]:
    return _CODE_SPAN.findall(text)


def missing_code_spans(mapping: dict, translation: str) -> list[str]:
    """Inline code present in both tr and en must survive translation verbatim."""
    shared = set(code_spans(mapping["en"])) & set(code_spans(mapping["tr"]))
    return sorted(span for span in shared if span not in translation)


@dataclass
class Overlay:
    path: Path
    lang: str
    kind: str
    id: str
    status: str
    strings: dict[str, dict] = field(default_factory=dict)


def overlay_path(lang: str, kind: str, entry_id: str, root: Path = TRANSLATIONS_DIR) -> Path:
    return root / lang / KINDS[kind] / f"{entry_id}.yaml"


def load_overlays(root: Path = TRANSLATIONS_DIR) -> tuple[list[Overlay], list[str]]:
    """Parse every overlay file. Returns (overlays, structural errors)."""
    overlays: list[Overlay] = []
    errors: list[str] = []
    if not root.is_dir():
        return overlays, errors
    dir_to_kind = {v: k for k, v in KINDS.items()}
    for path in sorted(root.glob("*/*/*.yaml")):
        rel = path.relative_to(root.parent) if path.is_relative_to(root.parent) else path
        lang_dir, kind_dir = path.parent.parent.name, path.parent.name
        try:
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            errors.append(f"{rel}: YAML parse error: {exc}")
            continue
        if not isinstance(raw, dict):
            errors.append(f"{rel}: root must be a mapping")
            continue
        extra = set(raw) - {"lang", "kind", "id", "status", "strings"}
        if extra:
            errors.append(f"{rel}: unknown keys {sorted(extra)}")
        lang, kind, eid, status = (
            raw.get("lang"),
            raw.get("kind"),
            raw.get("id"),
            raw.get("status"),
        )
        if lang not in TARGET_LANGS:
            errors.append(f"{rel}: lang {lang!r} must be one of {TARGET_LANGS}")
            continue
        if lang != lang_dir:
            errors.append(f"{rel}: lang {lang!r} must match directory {lang_dir!r}")
        if kind not in KINDS:
            errors.append(f"{rel}: kind {kind!r} must be one of {sorted(KINDS)}")
            continue
        if dir_to_kind.get(kind_dir) != kind:
            errors.append(f"{rel}: kind {kind!r} must live under {KINDS[kind]}/")
        if not isinstance(eid, str) or eid != path.stem:
            errors.append(f"{rel}: id {eid!r} must equal filename stem {path.stem!r}")
            continue
        if status not in STATUSES:
            errors.append(f"{rel}: status {status!r} must be one of {STATUSES}")
            continue
        strings = raw.get("strings")
        if not isinstance(strings, dict) or not strings:
            errors.append(f"{rel}: strings must be a non-empty mapping")
            continue
        clean: dict[str, dict] = {}
        for key, item in strings.items():
            if (
                not isinstance(key, str)
                or not isinstance(item, dict)
                or set(item) != {"src", "text"}
                or not isinstance(item.get("text"), str)
                or not item["text"].strip()
                or not isinstance(item.get("src"), str)
            ):
                errors.append(
                    f"{rel}: strings.{key} must be {{src: <hash>, text: <non-empty>}}"
                )
                continue
            clean[key] = item
        overlays.append(Overlay(path, lang, kind, eid, status, clean))
    return overlays, errors


@dataclass
class ApplyReport:
    applied: int = 0
    stale: list[str] = field(default_factory=list)
    orphan: list[str] = field(default_factory=list)
    unknown_entry: list[str] = field(default_factory=list)
    code_span: list[str] = field(default_factory=list)
    # (lang, status) -> applied string count
    by_status: dict[tuple[str, str], int] = field(default_factory=dict)

    def problems(self) -> list[str]:
        """Overlay errors that should fail validation (stale is only a warning)."""
        out = [f"{w}: no entry with this id" for w in self.unknown_entry]
        out += [f"{w}: no localized text at this path" for w in self.orphan]
        out += [f"{w} (inline code must be kept verbatim)" for w in self.code_span]
        return out


def apply_overlays(
    entries_by_kind: dict[str, list[dict]],
    overlays: list[Overlay],
) -> ApplyReport:
    """Merge overlay strings into entries in place; set ``translations`` status.

    Only strings whose ``src`` matches the current tr/en text are applied.
    """
    report = ApplyReport()
    index = {
        kind: {e.get("id"): e for e in entries_by_kind.get(kind, [])}
        for kind in KINDS
    }
    for ov in overlays:
        entry = index[ov.kind].get(ov.id)
        rel = ov.path.name
        if entry is None:
            report.unknown_entry.append(f"{ov.lang}/{KINDS[ov.kind]}/{rel}")
            continue
        applied_here = 0
        for key, item in ov.strings.items():
            where = f"{ov.lang}/{KINDS[ov.kind]}/{ov.id}:{key}"
            mapping = get_path(entry, key)
            if not is_localized(mapping):
                report.orphan.append(where)
                continue
            if item["src"] != source_hash(mapping["tr"], mapping["en"]):
                report.stale.append(where)
                continue
            lost = missing_code_spans(mapping, item["text"])
            if lost:
                report.code_span.append(f"{where} lost {', '.join(lost)}")
                continue
            mapping[ov.lang] = item["text"].strip()
            applied_here += 1
            key2 = (ov.lang, ov.status)
            report.by_status[key2] = report.by_status.get(key2, 0) + 1
        if applied_here:
            report.applied += applied_here
            status = entry.setdefault("translations", {})
            # Any machine-translated file keeps the entry at "machine".
            if status.get(ov.lang) != "machine":
                status[ov.lang] = ov.status
    for kind in KINDS:
        for entry in entries_by_kind.get(kind, []):
            if "translations" in entry:
                entry["translations"] = {
                    lang: entry["translations"][lang]
                    for lang in TARGET_LANGS
                    if lang in entry["translations"]
                }
    return report


def dump_overlay(ov: Overlay) -> str:
    header = (
        f"# {ov.lang} translation of {KINDS[ov.kind]}/{ov.id} "
        f"(status: {ov.status}). Generated strings are keyed by source path;\n"
        "# `src` pins the tr/en text each one was translated from "
        "(scripts/translate_bank.py).\n"
    )
    body = {
        "lang": ov.lang,
        "kind": ov.kind,
        "id": ov.id,
        "status": ov.status,
        "strings": {k: {"src": v["src"], "text": v["text"]} for k, v in ov.strings.items()},
    }
    return header + yaml.safe_dump(
        body, allow_unicode=True, sort_keys=False, width=100, default_flow_style=False
    )


HEADLINE_FIELDS = ("name", "title", "summary", "intro", "description")
LANG_NAMES = {
    "ru": "Русский",
    "az": "Azərbaycan",
    "uz": "Oʻzbekcha",
    "kk": "Қазақша",
    "tk": "Türkmençe",
}


def _pct(done: int, total: int) -> str:
    return f"{100 * done / total:.1f}%" if total else "—"


def coverage_markdown(entries_by_kind: dict[str, list[dict]], report: ApplyReport) -> str:
    """Deterministic coverage report for docs/I18N_COVERAGE.md (after apply)."""
    total = {kind: 0 for kind in KINDS}
    done = {(lang, kind): 0 for lang in TARGET_LANGS for kind in KINDS}
    head_total: dict[str, int] = {f: 0 for f in HEADLINE_FIELDS}
    head_done = {(lang, f): 0 for lang in TARGET_LANGS for f in HEADLINE_FIELDS}
    for kind in KINDS:
        for entry in entries_by_kind.get(kind, []):
            for path, mapping in iter_localized(entry):
                total[kind] += 1
                group = field_group(path)
                if group in head_total:
                    head_total[group] += 1
                for lang in TARGET_LANGS:
                    if lang in mapping:
                        done[(lang, kind)] += 1
                        if group in head_total:
                            head_done[(lang, group)] += 1
    grand = sum(total.values())
    stale_by_lang = {lang: 0 for lang in TARGET_LANGS}
    for item in report.stale:
        stale_by_lang[item.split("/", 1)[0]] += 1

    lines = [
        "# Bank translation coverage",
        "",
        "Generated by `scripts/build_catalog.py` from `translations/` — do not edit",
        "by hand. Source YAML is bilingual (`tr` + `en`, both required). Other Nova",
        "UI languages come from overlay files merged at build time; see",
        "[CONTRIBUTING — Translations](../CONTRIBUTING.md#translations-i18n).",
        "",
        "- **machine** = machine translation, not read by a human yet.",
        "- **reviewed** = a human who knows the language checked the file.",
        "- **stale** = the tr/en source changed after translation; the build skips",
        "  it and Nova falls back to `en` until it is re-translated.",
        "",
        "## By language",
        "",
        "| Language | Translated | of | Coverage | machine | reviewed | stale |",
        "|----------|-----------:|---:|---------:|--------:|---------:|------:|",
    ]
    for lang in TARGET_LANGS:
        n = sum(done[(lang, k)] for k in KINDS)
        lines.append(
            f"| `{lang}` {LANG_NAMES[lang]} | {n} | {grand} | {_pct(n, grand)} | "
            f"{report.by_status.get((lang, 'machine'), 0)} | "
            f"{report.by_status.get((lang, 'reviewed'), 0)} | {stale_by_lang[lang]} |"
        )
    lines += [
        "",
        "## By entry kind",
        "",
        "| Language | " + " | ".join(f"{KINDS[k]} ({total[k]})" for k in KINDS) + " |",
        "|----------|" + "|".join("---:" for _ in KINDS) + "|",
    ]
    for lang in TARGET_LANGS:
        lines.append(
            f"| `{lang}` | "
            + " | ".join(_pct(done[(lang, k)], total[k]) for k in KINDS)
            + " |"
        )
    lines += [
        "",
        "## Headline fields",
        "",
        "List and detail headers: `name`, `title`, `summary`, `intro`, `description`",
        "across all entry kinds.",
        "",
        "| Field | Strings | " + " | ".join(f"`{l}`" for l in TARGET_LANGS) + " |",
        "|-------|--------:|" + "|".join("---:" for _ in TARGET_LANGS) + "|",
    ]
    for f in HEADLINE_FIELDS:
        lines.append(
            f"| `{f}` | {head_total[f]} | "
            + " | ".join(_pct(head_done[(l, f)], head_total[f]) for l in TARGET_LANGS)
            + " |"
        )
    return "\n".join(lines) + "\n"
