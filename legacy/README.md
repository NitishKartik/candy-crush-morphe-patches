# Legacy pinned bundles

Each folder here freezes one old release so its **Add to Morphe** button keeps installing that
release instead of the latest one.

```
legacy/<version>/patches-bundle.json
```

Morphe resolves the pinned deep link

```
https://morphe.software/add-source?github=<owner>/<repo>/tree/main/legacy/<version>
```

to this JSON file, and the file's `download_url` points at that release's `.mpp`.

## Add a new one

The upstream sync pins the release it supersedes automatically: after a successful release its
`finalize` job runs

```bash
python3 tools/pin_old_releases.py
```

which creates every missing `legacy/<tag>/` folder and rewrites that release's notes to the pinned
link. Run the same command after a manual release, then commit:

```bash
python3 tools/pin_old_releases.py
git add legacy && git commit -m "feat: pin legacy bundles for older releases" && git push
```

To pin by hand instead:

```bash
python3 tools/new_legacy.py <version>
git add legacy && git commit -m "feat: pin legacy bundle <version>" && git push
```

Then edit the release and use the pinned link printed by the script.

## Rules

- Never change a folder after it is published; that is what keeps the old version stable.
- The folder name must be the release tag without the leading `v`.
- `download_url` must point at an existing asset.
- Keep `version` equal to the folder name.
