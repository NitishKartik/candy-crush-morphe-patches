# Contributing

Thanks for helping with the candy-only Morphe patch bundle. This document is the short human
version; [AGENTS.md](AGENTS.md) has the full rule set used by AI agents, and the
[docs](docs/) folder explains the internals.

## Before you change anything

- The bundle intentionally supports only **Candy Crush Saga**, **Candy Crush Soda Saga** and
  **Blossom Blast Saga**.
- Only the `main` branch exists. Morphe Manager reads `patches-bundle.json` from `main`.
- The patch namespace is `app.hxreborn`; the native libraries export those symbols.

## Useful commands

```bash
./gradlew :patches:test :testExtensions :checkExtensions
./gradlew :patches:generatePatchesList :patches:buildAndroid -Pversion=<version>
```

The first command works without the Android SDK. The second one needs Java 21, the Android SDK and
a GitHub token with `read:packages`.

## Making a change

1. Create a short-lived branch (optional) and make the change.
2. Keep patches scoped to the three games.
3. If you touch Java/JNI code under `extensions/candycrushsaga`, rebuild the native
   `libccsmodifiers.so` for **both** Saga and Soda and commit both files.
4. Run the tests you can. If you have no Android SDK, push and let the **Build** workflow run.
5. Commit with a clear conventional message (`fix:`, `feat:`, `docs:`, `chore:`).
6. For non-release work, add a work report: `python3 tools/new_report.py "<short title>"`, fill it in,
   and commit it with the change. Releases are reported automatically. See
   [reports/README.md](reports/README.md).

## Releasing

Maintainers release with:

```bash
python3 tools/release.py <version> --notes-file notes.md
```

Or start the **Release** workflow from the Actions tab. The workflow:

1. runs the tests and builds the `.mpp`,
2. regenerates `patches-list.json`, `PATCHES.md` and the issue-form dropdowns,
3. publishes `v<version>` with `patches-<version>.mpp`,
4. writes an automatic report to `reports/`,
5. updates `patches-bundle.json` and commits everything to `main`.

See [docs/RELEASING.md](docs/RELEASING.md) for the manual fallback and version rules.

## Supporting old releases

A normal Add to Morphe link always installs the latest release. If an old release should stay
installable, create a pinned bundle with `tools/new_legacy.py` and point that release's button at
`.../tree/main/legacy/<version>`. See [docs/SOURCES.md](docs/SOURCES.md).

## Code of conduct

Be respectful. This project is not affiliated with King, Morphe, Google or ReVanced, and it
distributes no APKs.
