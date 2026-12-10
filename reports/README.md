# Work reports

This folder is the project's memory. Every person or AI that changes the repository writes one short
report here, so the next contributor can see **what changed, why, and how it was verified** without
reading the whole git history.

`CHANGELOG.md` is upstream hxreborn's release history. It is not the place for this fork's work.
These reports are.

## Add a report

Fastest way:

```bash
python3 tools/new_report.py "Fix Soda crash on 1.332.6" --author "Jane"
```

It creates `reports/YYYY-MM-DD-<slug>.md` from the template and adds the row below.

Or do it by hand:

1. Copy [`TEMPLATE.md`](TEMPLATE.md).
2. Name it `YYYY-MM-DD-short-slug.md`, for example `2026-12-11-fix-soda-crash.md`.
3. Fill it in and add a row to the table below.
4. Commit it together with the change it describes.

```bash
cp reports/TEMPLATE.md "reports/$(date +%F)-my-change.md"
```

## Rules

- **One report per task or session**, not one per commit.
- **Newest first** in the table.
- **Never rewrite an old report.** Add a new one that supersedes it, and link back.
- Be concrete: name files, versions, release tags and commands.
- Record the verification you actually ran. "Not tested" is a valid answer; a guess is not.
- Keep it short. A few paragraphs and a list of files is enough.

## Reports

| Date | Report | Scope |
|---|---|---|
| 2026-12-10 | [Repository restructure and release automation](2026-12-10-repository-restructure.md) | Rebase to 1.101.0, docs, CI, legacy pins, templates |
