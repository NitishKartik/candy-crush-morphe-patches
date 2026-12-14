# Security

## Who can change `main`

- The repository owner, and the `github-actions[bot]` token from the workflows.
- A ruleset **`protect-main`** blocks branch deletion and force-pushes on `main`. It deliberately
  does not require pull requests, because the sync and Release workflows push commits directly.
- **Secret scanning**, **push protection** and **Dependabot alerts** are enabled on the public repo.

## Tokens

| Token | Scope | Where it lives | Rotation |
|---|---|---|---|
| `GITHUB_TOKEN` | per-run, automatic | GitHub Actions | none |
| cron-job.org PAT | `repo` (classic) or fine-grained `Actions: write` on this repo | cron-job.org job 9076226 only | replace the `Authorization` header |
| GitHub Packages read | `read:packages` | `GITHUB_TOKEN` in the build step | none |

Rules:

1. No personal token is stored in the repository, in Actions secrets, or in reports.
2. The cron token is only able to start a workflow; it cannot push, release or read code beyond the
   `repo` scope a classic token has. A fine-grained token limited to this repository with
   `Actions: write` is the preferred shape.
3. Set an expiry (90 days for fine-grained) and rotate before it lapses. An expired token makes the
   timer fail with `401`; cron-job.org sends a failure e-mail.
4. If a token may have leaked, revoke it immediately at
   <https://github.com/settings/tokens>, create a replacement, and update only the cron job's
   `Authorization` header.

## What the automation is allowed to do

- Push commits to `main` and publish releases, only after tests, the bundle build, the bundle version
  check and the exact-target check pass.
- Rewrite the three Candy `Compatibility` blocks and copy upstream Candy files. It refuses
  fork-owned files and shared helpers; see [UPSTREAM.md](UPSTREAM.md).
- Never touches other apps, other branches, issues or discussions.

## Reporting

Open a private security advisory on the repository (Security → Advisories) rather than a public
issue for anything involving tokens, releases or the automation.
