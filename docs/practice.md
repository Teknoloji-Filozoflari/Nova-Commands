# Practice exercises (`practice`)

Nova's **Pratik modu** lets a learner try a command in a throwaway folder and
checks the result. Exercises live on the command record:

```yaml
practice:
- task: {tr: "...", en: "..."}
  hint: {tr: "...", en: "..."}      # optional
  solution: grep ERROR app.log > hatalar.txt
  check:
    kind: contains                   # exists | dir | missing | contains | executable | symlink
    path: hatalar.txt                # relative to the sandbox, no "..", no leading /
    text: zaman aşımı                # contains: must appear
    absent: INFO                     # contains: must not appear (optional)
```

Rules:

- Every exercise starts from the same sandbox, listed in
  [`metadata/practice-sandbox.json`](../metadata/practice-sandbox.json)
  (`notlar.txt`, `isimler.txt`, `app.log`, `veri.csv`, `a.txt`, `b.txt`,
  `eski.txt`, `script.sh`, `.gizli`, `proje/…`, `fotograflar/…`).
  Nova keeps a copy of this seed; change both together.
- The check must be **false** on a fresh sandbox and **true** after running
  `solution` there. `tests/test_practice.py` enforces this.
- Only harmless, local commands: no `sudo`, no network, nothing outside the
  sandbox folder.
