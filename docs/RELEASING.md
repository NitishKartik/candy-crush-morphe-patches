# Releasing

## Version scheme

Use a base version plus a fork suffix:

```
1.101.0-candy-crush.1
1.101.0-candy-crush.2
```

- The first part tracks the upstream hxreborn version the fork is based on.
- The suffix increments for every fork release.
- The release tag is `v<version>`, the asset is `patches-<version>.mpp`.

## Automated release (recommended)

From any device with `git` and an authenticated `gh`:

```bash
git pull
python3 tools/release.py 1.101.0-candy-crush.2 --notes-file notes.md
```

`tools/release.py` starts `.github/workflows/release.yml` on `main` and watches it.

The workflow performs:

1. writes the version into `gradle.properties`;
2. runs `:patches:test`, `:testExtensions`, `:checkExtensions`;
3. runs `:patches:generatePatchesList` and `:patches:buildAndroid`;
4. regenerates `patches-list.json`, `PATCHES.md` and the issue-form dropdowns;
5. updates `patches-bundle.json` (version, timestamp, download URL);
6. writes an automatic work report to `reports/` with the commits and files changed since the
   previous release tag;
7. commits the metadata and the report to `main`;
8. creates or updates the `v<version>` release with the `.mpp`.

Use a dry run first when changing the workflow itself:

```bash
python3 tools/release.py 1.101.0-candy-crush.2 --dry-run
```

## Manual fallback

If Actions are unavailable, the same sequence can be run locally (Android SDK required):

```bash
version=1.101.0-candy-crush.2

# 1. Version
sed -i "s/^version *=.*/version = $version/" gradle.properties

# 2. Build
./gradlew :patches:test :testExtensions :checkExtensions \
  :patches:generatePatchesList :patches:buildAndroid -Pversion="$version"

# 3. Metadata
python3 .github/scripts/generate_issue_forms.py patches-list.json
python3 .github/scripts/generate_patches_readme.py \
  NitishKartik/candy-crush-morphe-patches main

# 4. patches-bundle.json: set version, created_at, download_url
#    download_url = https://github.com/<repo>/releases/download/v$version/patches-$version.mpp

# 5. Automatic work report
python3 tools/auto_report.py --version "$version" --notes-file notes.md

# 6. Release
gh release create "v$version" "patches/build/libs/patches-$version.mpp" \
  --target main --title "Candy Crush patches $version" --notes-file notes.md

# 7. Commit metadata and the report
git add gradle.properties patches-list.json patches-bundle.json PATCHES.md README.md .github/ISSUE_TEMPLATE reports
git commit -m "chore(release): $version"
git push origin main
```

## Release notes

Start with a working Add to Morphe button:

```markdown
[**Add to Morphe**](https://morphe.software/add-source?github=NitishKartik/candy-crush-morphe-patches&app=com.king.candycrushsaga&name=Candy%20Crush%20Custom)
```

For an old release, use its pinned link instead:

```markdown
[**Add to Morphe (pinned)**](https://morphe.software/add-source?github=NitishKartik/candy-crush-morphe-patches/tree/main/legacy/<version>&name=Candy%20Crush%20<version>)
```

## Pinning an old release

When a release must stay installable forever, give it a frozen bundle:

```bash
python3 tools/new_legacy.py 1.87.0-candy-crush.2
git add legacy && git commit -m "feat: pin legacy bundle 1.87.0-candy-crush.2" && git push
```

Then edit that release and point its Add to Morphe button at
`.../tree/main/legacy/1.87.0-candy-crush.2`.

## Post-release checklist

1. `curl https://raw.githubusercontent.com/<repo>/main/patches-bundle.json` shows the new version.
   Remember the raw CDN caches for about five minutes.
2. The release has exactly one asset named `patches-<version>.mpp`.
3. `unzip -p <asset> bundle-version.txt` equals the version.
4. In Morphe Manager, remove and re-add the source and confirm the new version and target appear.
