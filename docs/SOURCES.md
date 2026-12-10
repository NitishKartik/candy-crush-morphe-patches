# Patch sources and how Morphe resolves them

This document records the rules that caused several "why is it still the old version?" issues, so
nobody has to rediscover them.

## `patches-bundle.json`

Morphe reads a small JSON file to know what the source contains:

```json
{
  "created_at": "2026-12-10T05:06:26",
  "description": "Short text shown on the source card",
  "download_url": "https://github.com/<repo>/releases/download/v<version>/patches-<version>.mpp",
  "signature_download_url": "",
  "version": "<version>"
}
```

`download_url` can point at any public `.mpp`. There is no requirement that it matches the JSON's
own location.

## Repository sources

An Add to Morphe link is:

```
https://morphe.software/add-source?github=<owner>/<repo>
```

Optional parameters:

| Parameter | Effect |
|---|---|
| `name` | Display name of the source |
| `app` | Add the source scoped to one package |

The website hands the repository to Morphe Manager. The manager always resolves a repository source
to:

```
https://raw.githubusercontent.com/<owner>/<repo>/main/patches-bundle.json
```

So a plain repository source means **latest release**, always. There is no `&tag=` or `&version=`
parameter.

## Pinned sources

The manager does accept a branch, tag or commit when the link names one with `tree` or `blob`:

```
https://github.com/<owner>/<repo>/tree/<ref>/<path>
```

It normalises that to:

```
https://raw.githubusercontent.com/<owner>/<repo>/<ref>/<path>/patches-bundle.json
```

This repository uses that for old releases:

```
legacy/<version>/patches-bundle.json
```

and the pinned link is:

```
https://morphe.software/add-source?github=<owner>/<repo>/tree/main/legacy/<version>
```

The bundle is frozen, so the source never updates past that version. The latest release keeps the
plain repository link.

## Deep links and managers

`morphe.software/add-source` only carries a repository (`github=`, `gitlab=`, `codeberg=`). The
website lowercases the value, which is why the repository owner and the `legacy` paths must be
lowercase-safe. A path that names a branch is passed through unchanged.

## Caching and duplicates

- `raw.githubusercontent.com` caches for `max-age=300` (five minutes). After editing
  `patches-bundle.json`, wait before debugging.
- The manager keeps a source keyed by its normalised endpoint. Two sources with the same endpoint
  are rejected as duplicates; different endpoints (for example latest vs. `legacy/<version>`) can
  coexist.
- Morphe Manager may also cache the HTTP response. Force-stop it or remove and re-add the source
  after a metadata change.
- Auto-update only works for repository sources. Pinned `legacy` sources deliberately stay put.

## Direct JSON sources

The Add Source dialog also accepts any URL ending in `.json`. That is useful for a self-hosted
bundle or a one-off test, but a raw GitHub JSON link does not give the "share" button or the
prerelease toggle that repository sources get.
