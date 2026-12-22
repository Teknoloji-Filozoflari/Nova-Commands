# Changelog

All notable **catalog / schema / tooling** changes for Nova-Commands.
Dates are UTC merge days when known. Digests are `metadata/manifest.json`
`content_sha256` values.

## Unreleased

- Review board and reviewer guide for the draft backlog: `scripts/review_board.py`
  writes `docs/REVIEW_BOARD.md` (draft share per kind and category, plus a
  review queue that puts destructive/dangerous drafts first, then beginner
  ones), and a test fails when the committed board is stale.
  `docs/REVIEWING.md` is the per-command checklist (EN + TR), and
  `scripts/mark_reviewed.py` records a human review by editing only the
  `verification` block and, with `--flags`, the flags' `verified` marks; it
  needs a reviewer name and refuses notes that still say "draft". No entry
  changed status; digest unchanged.

- Bank translations, third batch: command flag meanings and examples
  (`flags[].meaning`, `examples[].title`, `explanation`, `output_note`,
  `warnings`) in **ru, az, uz, kk and tk** (3129 strings each), all
  `status: machine`. Every language now covers 72.2% of the bank's
  strings (commands 87.1%); concept and task bodies still fall back to `en`.
  Digest
  `48e7f1aeab2b729f2749fff6dcb7cf447278d471baf8a5e1b83232ead3f02ee8`.

- Bank translations, second batch: the same headline fields (`name`,
  `title`, `summary`, `intro`, `description`) in **ru and tk** (1055 strings
  each), all `status: machine`. All five Nova UI languages now have every
  headline string (#55). Digest
  `92c032febdb4c970e6f4191241a4ac30cc619f37fc50c853e711ab37fb086348`.

- Bank translations for Nova's other UI languages. Localized text can now
  carry `ru` / `az` / `uz` / `kk` / `tk` next to `tr` / `en` in the built
  catalog (Nova already reads them). Translations live in
  `translations/<lang>/` overlay files, pinned to the tr/en text they came
  from, and are merged by `build_catalog.py`; stale ones are skipped. New
  `scripts/translate_bank.py` (todo / apply), validator checks, per-entry
  `translations` status and a generated `docs/I18N_COVERAGE.md`. First batch:
  `name`, `title`, `summary`, `intro` and `description` of every command,
  concept, task and profile in **az, uz and kk** (1055 strings each), all
  `status: machine` — not reviewed by a speaker yet (#54). Digest
  `2c5dd4c8568a7a5824b85d1508ef89fb61a54387dfc39141fcff3aae8f63bf54`.

- 74 everyday Linux commands that were missing from the bank, picked from the
  tldr-pages gap list: text (tr, paste, comm, nl, column, split, tac, base64,
  sha256sum, md5sum, iconv, strings, dos2unix), files (rmdir, realpath,
  basename, dirname, readlink, mktemp, truncate, shred, chattr, lsattr), search
  and help (fzf, fd, man, apropos, whatis), processes (nohup, pidof, killall,
  pstree, fuser, jobs, fg, bg), system (shutdown, reboot, sysctl, modprobe,
  lsmod, localectl, locale, at), shell (alias, source, type, clear, seq, sleep,
  bc, xdg-open, screen), users (groupadd, w), archives (bzip2, zstd), network
  (nslookup, whois, iw, iftop, nethogs), monitoring/hardware (btop, sensors,
  dmidecode, lshw), disks (ncdu, mkswap, swapon, losetup, smartctl, resize2fs)
  and development (nano, shellcheck). Each has TR/EN text, `learning_level`,
  intent phrases, package refs and a PowerShell equivalent where one exists.
  Status `draft`; examples adapted from tldr-pages (CC BY 4.0, credited in
  README). Digest `92f5356ee8b6844b489f27268de35a4d69e38318384cce613bbfa5ae0aa0f0da`.

- Review the 14 advanced commands (gdb, perf, ltrace, socat, parallel, chroot,
  unshare, nsenter, setfacl, getfacl, crontab, taskset, ionice, systemd-run):
  flags and examples run on Ubuntu 24.04, status `draft` → `reviewed`; Ubuntu
  perf package (`linux-tools-generic`) and Fedora util-linux refs added.
- PowerShell equivalents ("Windows'ta (PowerShell)" example, `shell: powershell`,
  `platforms: [windows]`) on 53 everyday Linux commands.
- Natural-language `intent` phrases (TR/EN) on 53 common commands for intent search.
- New optional `practice` field (schema v2) + `metadata/practice-sandbox.json`
  seed + `tests/test_practice.py`; 29 exercises on 25 beginner commands
  ([docs/practice.md](docs/practice.md)). Digest `404288bd50b27a8e5fffd6758165948cdfa46ac9cd21a26fb8c18388a7c42a87`.

- PDF-depth topic guides (Komut Rehberi): deepen permissions (rwx/octal tables, chmod/chown/chgrp/umask/visudo),
  terminal basics, pipes, path, find, processes, text, archives, networking; add
  **Linux dizin yapısı** (`linux-directory-structure`). Paragraph-friendly `body`
  sections + richer graded examples/callouts/exercises. Teachable fields on
  chmod/chown/chgrp/umask/visudo (+ related_topics on ls/tree/du). Curriculum
  inserts the new guide after terminal-basics. No status promotions; no PDF
  verbatim copy (man/FHS-oriented original wording). Digest
  `e6466b7f777fe49019c2cc7d6d4bcf279857d76a209e7ca68b7292f5f945ec06`.

- NV-123 teachable topic catalog: concepts gain optional `format: topic-guide`
  structured sections (`intro`, `learning_path`, `subtopics`, `command_table`,
  `graded_examples`, `callouts`, `safe_exercises`, `next_steps`); commands gain
  optional `when_to_use` / `syntax` / `expected_effect` / `common_mistakes` /
  `related_topics`. Eight new category topic guides; existing articles upgraded;
  start-curriculum expanded. No status promotions; PDF not in env (bank + man
  oriented). See `docs/TEACHABLE_TOPICS.md`. Digest bumped on rebuild.
- NV-119 security checklist content audit: replace invented
  `freebsd-update show` with `fetch` (+ download warning); correct NixOS
  `dry-build` wording (evaluate/show, does not build/switch); prefer
  `winget list --upgrade-available` over bare `winget upgrade`; fix
  misplaced macOS Docker notes. Task schema allows example `warnings[]`.
  Add `tests/test_security_checklist.py` (never auto-run wording, platform
  match/no-match, draft-only). No status promotions. Digest
  `92e69b0cd8278b5685cf6d748769c1a22cc61bbd02924e5eee7267122d7e4a4b`.
- NV-110 / NV-109: additive `learning_level` on commands (`beginner` \|
  `intermediate` \| `advanced` \| `unspecified`) and optional
  `examples[].difficulty` — pedagogy independent of `risk`. Missing
  `learning_level` normalizes to `unspecified` at catalog build (no silent
  map from risk). Schema stays **v2** (compatible additive fields). Curated
  population leaves niche tools unspecified; `rm` stays `beginner` +
  `destructive`. Digest bumped on rebuild.
- NV-103 Komut Rehberi content bank: coverage matrix
  (`docs/COVERAGE_MATRIX.md`), high-priority command fills/enrichments
  (shell/users/ops + git/openssl/ip/docker/systemctl/journalctl/PM/SSH),
  sequential **Sunucu güvenlik kontrolü** (10 `security-check-*` tasks,
  profile + concept + `docs/SERVER_SECURITY_CHECKLIST.md`). No schema bump;
  new rows stay `draft` / enrichments keep prior status; examples not executed.
  Bank: **267** commands · **21** concepts · **36** tasks · **14** profiles;
  `content_sha256=406fe04002c47c592009c71f6d9dbb1f0ec7c9faa6c19165f58bebe29265b716`.
- Beginner trust audit: demote agent-authored concept articles that lacked
  human review proof (`reviewed` → `draft`); keep `storage` as the sole
  concept still `reviewed` (`last_reviewed` present). Add bilingual
  `warnings[]` on destructive `fdisk` / `parted` / `rm` / `userdel`
  examples (soft security notices cleared). Sync live-catalog counts in
  README / README.tr / ROADMAP / PLATFORM_SUPPORT after #30.
  Bank: **256** commands · **20** concepts · **26** tasks · **13** profiles;
  concepts reviewed **1** / draft **19**;
  `content_sha256=e17437d67113603c4e7e7cd46b7b5ad1ebb1043d032b4a38b651c3cd189b8169`.
  No `draft`→`reviewed`/`verified` promotions; no new desktop profiles;
  examples not executed.
- Komut Rehberi IA content fill (Nova #58 / [#30](https://github.com/Teknoloji-Filozoflari/Nova-Commands/pull/30)):
  start-safe concept `related_commands`, task safe examples + bank-sourced
  explanations, profile↔task wiring, five new tasks, `metadata/start-curriculum.yaml`.
  Prior digest `ee1e5d186bdc7885cd18b945446a2d34673c7f7499d08f7da165fc011d5ae4db`.
- Faz 11 documentation: `README.tr.md`, `docs/ROADMAP.md`,
  `docs/SECURITY_MODEL.md`; PLATFORM_SUPPORT / SCHEMA_MIGRATION_V2 / README
  aligned with post-#23 `main`. No catalog YAML or digest change intended.

## 2026-11-04 — Cross-platform Faz 0–10 on `main`

Baseline before expansion (Linux-era signed bank era, NC #13): **143** commands,
**12** concept articles, catalog `schema_version: 1`,
`content_sha256=7331be6b…`.

| Merge | PR | Summary | Bank digest (when content changed) |
|-------|-----|---------|--------------------------------------|
| Faz 1 | [#14](https://github.com/Teknoloji-Filozoflari/Nova-Commands/pull/14) | Platform metadata registries + schemas | (additive metadata) |
| Faz 2 | [#15](https://github.com/Teknoloji-Filozoflari/Nova-Commands/pull/15) | Command schema v2 dual-path / fixtures | — |
| Faz 3 | [#16](https://github.com/Teknoloji-Filozoflari/Nova-Commands/pull/16) | Live v1→v2 migrate; catalog schema 2 | digest bumped with v2 |
| Faz 4 | [#17](https://github.com/Teknoloji-Filozoflari/Nova-Commands/pull/17) | Broader Linux PM command banks | — |
| Faz 5 | [#18](https://github.com/Teknoloji-Filozoflari/Nova-Commands/pull/18) | Windows + macOS command banks | — |
| Faz 6 | [#19](https://github.com/Teknoloji-Filozoflari/Nova-Commands/pull/19) | BSD family command banks | — |
| Faz 7 | [#20](https://github.com/Teknoloji-Filozoflari/Nova-Commands/pull/20) | Server / network / DevOps banks | — |
| Faz 8 | [#21](https://github.com/Teknoloji-Filozoflari/Nova-Commands/pull/21) | `tasks/` + `profiles/` trees | — |
| Faz 9 | [#22](https://github.com/Teknoloji-Filozoflari/Nova-Commands/pull/22) | Index tasks/profiles into catalog/search | `f08edacc…` |
| Faz 10 | [#23](https://github.com/Teknoloji-Filozoflari/Nova-Commands/pull/23) | Security validator + SHA-pinned multi-OS CI | `7b24390e…` |

### Post-#23 snapshot

- Commands **256** · concepts **20** · tasks **21** · profiles **13**
- Search entries **310** · OS **11** · package managers **60**
- verification: verified **26** / reviewed **105** / draft **125** (unchanged by Faz 10)
- `content_sha256=7b24390eb92de6cda76b330d61fd34dcdb304afe27c1595355621717b653bf54`
- LICENSE + `keys/minisign.pub` unchanged; publish still dry-runs without secret

## Notes

- Do not invent changelog rows for unsigned Releases until a `catalog-v*` tag
  actually ships.
- Nova re-vendors are tracked in the Nova repository, not here.
