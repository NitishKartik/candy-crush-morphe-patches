# Work reports

This folder is the project's memory. Every person or AI that changes the repository writes one short
report here, so the next contributor can see **what changed, why, and how it was verified** without
reading the whole git history.

`CHANGELOG.md` is upstream hxreborn's release history. It is not the place for this fork's work.
These reports are.

## Add a report

Releases are reported automatically. The Release workflow writes
`reports/YYYY-MM-DD-release-<version>.md` from the release notes, the commits and the files changed
since the previous tag, then commits it with the release. You do not need to write one by hand for a
release.

For any other work (fixes, docs, refactors, experiment), write a manual report:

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

## Scripts

| Script | Who runs it | Output |
|---|---|---|
| `tools/new_report.py` | a person or AI, for non-release work | `reports/YYYY-MM-DD-<slug>.md` |
| `tools/auto_report.py` | the Release workflow automatically | `reports/YYYY-MM-DD-release-<version>.md` |

`auto_report.py` can be previewed locally:

```bash
python3 tools/auto_report.py --version <version> --notes-file notes.md --dry-run
```

## Rules

- **Automatic release reports cannot be replaced.** The release reporter writes them; do not rename
  or edit them. Add a follow-up manual report instead.
- **One manual report per task or session**, not one per commit.
- **Newest first** in the table.
- **Never rewrite an old report.** Add a new one that supersedes it, and link back.
- Be concrete: name files, versions, release tags and commands.
- Record the verification you actually ran. "Not tested" is a valid answer; a guess is not.
- Keep it short. A few paragraphs and a list of files is enough.

## Reports

| Date | Report | Scope |
|---|---|---|
| 2026-12-14 | [Survive Maven Central rate limits in CI](2026-12-14-survive-maven-central-rate-limits-in-ci.md) | build reliability |
| 2026-12-14 | [Production hardening for the auto-sync](2026-12-14-production-hardening-for-the-auto-sync.md) | Production hardening for the auto-sync |
| 2026-12-14 | [Release 1.104.0-candy-crush.1](2026-12-14-release-1-104-0-candy-crush-1.md) | Automatic release report |
| 2026-12-14 | [Review fixes for the upstream auto-sync bot](2026-12-14-review-fixes-for-the-upstream-auto-sync-bot.md) | CI / automation |
| 2026-12-14 | [Automated upstream Candy Crush sync bot](2026-12-14-automated-upstream-candy-crush-sync-bot.md) | CI / automation |
| 2026-12-14 | [Fix App updates failure emails](2026-12-14-fix-app-updates-failure-emails.md) | CI workflow |
| 2026-12-10 | [Device test: Candy Crush Saga 1.341.2.1](2026-12-10-device-test-candy-crush-saga-1-341-2-1.md) | Device test, no code change |
| 2026-12-10 | [Device test confirmation for 1.101.0](2026-12-10-device-test-confirmation-for-1-101-0.md) | Device test, no code change |
| 2026-12-10 | [Repository restructure and release automation](2026-12-10-repository-restructure.md) | Rebase to 1.101.0, docs, CI, legacy pins, templates |
