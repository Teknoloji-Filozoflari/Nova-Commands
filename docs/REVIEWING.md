# Reviewing draft entries

Most of the bank was written by agents and is still `draft`. Nova marks a
draft with a badge and hides it when the user turns on "hide command drafts".
This guide is how a
person turns a draft into `reviewed` (or `verified`) in about ten minutes per
command. The live numbers and the queue are on the
[review board](REVIEW_BOARD.md).

Türkçe özet: [aşağıda](#türkçe-özet).

## What the statuses mean

| Status | Meaning | Who sets it |
|--------|---------|-------------|
| `draft` | Written from man pages / tldr-pages, nobody checked it | Agents, new contributors |
| `reviewed` | A person compared flags, packages and examples with the sources | A human reviewer |
| `verified` | Reviewed **and** every flag confirmed, examples tried in a safe sandbox where they are safe to run | A human reviewer |

CI never promotes anything. An agent never marks its own work `reviewed` or
`verified` ([CONTRIBUTING.md](../CONTRIBUTING.md#verification-policy)).

## Pick an entry

1. Open [REVIEW_BOARD.md](REVIEW_BOARD.md) and take the first entry of the
   **Review queue** that matches a tool you know. Tier 1 (destructive /
   dangerous) goes first, because a wrong flag there costs the most.
2. Optional: say in an issue or PR draft which ids you are taking, so two
   people do not review the same file.

## Checklist for one command

Open the YAML file and its `verification.sources` side by side.

- [ ] **Summary / description** say what the tool does, in both `tr` and `en`,
      without promises the tool does not keep.
- [ ] **Flags:** each flag exists, its short/long form is right, and the
      meaning matches `man` or `--help`. Remove a flag you cannot confirm
      instead of keeping it as a guess.
- [ ] **Platforms / packages:** each `package_refs` entry names a real package
      in that manager (`pacman -Si`, `apt-cache show`, `dnf info`,
      `brew info`, search.nixos.org …). Delete a package name you cannot find.
- [ ] **Examples:** each command line is correct for the stated platform, its
      `risk` is at least the real danger, and wipe-class examples carry
      bilingual `warnings` ([safety.md](safety.md)). Do **not** run
      destructive or dangerous examples to test them.
- [ ] **Risk / `requires_elevated`** fit typical use.
- [ ] **Notes:** rewrite the note so it no longer says "draft"; keep any
      source credit (tldr-pages CC BY 4.0) it carries.

Fix what is wrong in the same PR. A review that only flips the status without
reading the file is worse than leaving it `draft`.

## Record the review

```bash
python scripts/mark_reviewed.py <id> [<id> ...] --reviewer "<your name or GitHub handle>" \
    --note "Checked against man 1 <cmd> (<version>)."
```

- Add `--flags` only when you confirmed **every** listed flag.
- Use `--status verified` only when the table above holds; the entry must
  already list `sources`.
- `--dry-run` shows what would change. The script touches only the
  `verification` block and the flags' `verified` marks, and refuses a note
  that still calls the entry a draft.

Then rebuild and refresh the board:

```bash
python scripts/validate_catalog.py
python scripts/build_catalog.py
python scripts/review_board.py
python -m pytest tests/
```

Refresh the count snapshots as
[CONTRIBUTING.md](../CONTRIBUTING.md) step 9 says (`verification (commands)`
row and `content_sha256`), then open a PR. Small batches (5–10 commands of one
category) are easiest to check.

## Concepts, tasks and profiles

The same script works for them (`mark_reviewed.py <concept-id> …`). For a
concept, read the whole teaching text; for a task or profile, check that each
referenced command fits the step it is listed under.

---

## Türkçe özet

Bankanın çoğu ajanlar tarafından yazıldı ve hâlâ `draft`. Bir taslağı
`reviewed` yapmak için:

1. [REVIEW_BOARD.md](REVIEW_BOARD.md) içindeki **Review queue** listesinden
   bildiğin bir aracı seç. Önce 1. grup (yıkıcı / tehlikeli).
2. YAML dosyasını ve `verification.sources` kaynaklarını yan yana aç;
   yukarıdaki kontrol listesini uygula: özet, bayraklar, paket adları,
   örnekler, risk, not. Yanlışı aynı PR'da düzelt; doğrulayamadığın bayrağı ya
   da paketi sil. Tehlikeli örnekleri denemek için çalıştırma.
3. İncelemeyi kaydet:
   `python scripts/mark_reviewed.py <id> --reviewer "<adın>" --note "…"`.
   Bayrakların hepsini doğruladıysan `--flags` ekle.
4. `validate_catalog.py`, `build_catalog.py`, `review_board.py` ve testleri
   çalıştır, sayım tablolarını güncelle, PR aç.

CI hiçbir girişi kendiliğinden yükseltmez; bir ajan kendi yazdığını
`reviewed` ya da `verified` yapmaz.
