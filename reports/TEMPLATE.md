# <Short title>

- **Date:** YYYY-MM-DD
- **Author:** <name, or AI model and tool>
- **Version:** <bundle version before → after, if relevant>
- **Related:** <commit SHAs, PRs, issues or release tags>

## What changed

One short paragraph. What is different now?

## Why

The reason for the change: bug, upstream update, request, refactor.

## Details

- Files or folders touched:
  - `path/to/file`
- Behaviour changes:
  - ...
- Generated files regenerated:
  - `patches-list.json`, `PATCHES.md`, issue forms (say which)

## Verification

What you actually ran or checked. Include the command and the result.

```bash
./gradlew :patches:test :testExtensions :checkExtensions
```

- [ ] Build workflow passed
- [ ] Release dry run passed
- [ ] Device test on <game> <version>
- [ ] Not tested, reason:

## Breaking changes / migration

Anything a user or the next contributor must do. Write "None" if nothing.

## Follow-ups

Known gaps or next steps. Write "None" if nothing.
