<div align="center">

# Candy Crush Morphe Patches

Patches for **Candy Crush Saga**, **Candy Crush Soda Saga** and **Blossom Blast Saga**, with patch-time options to choose your own booster quantity, unlimited-lives duration and extra moves.

[![Upstream sync](https://github.com/NitishKartik/candy-crush-morphe-patches/actions/workflows/upstream_sync.yml/badge.svg)](https://github.com/NitishKartik/candy-crush-morphe-patches/actions/workflows/upstream_sync.yml)
[![Latest release](https://img.shields.io/github/v/release/NitishKartik/candy-crush-morphe-patches?label=release)](https://github.com/NitishKartik/candy-crush-morphe-patches/releases)
[![License](https://img.shields.io/github/license/NitishKartik/candy-crush-morphe-patches)](https://github.com/NitishKartik/candy-crush-morphe-patches/blob/main/LICENSE)

<a href="https://morphe.software/add-source?github=NitishKartik/candy-crush-morphe-patches&amp;app=com.king.candycrushsaga&amp;name=Candy%20Crush%20Custom" title="Add this source to Morphe">
  <img alt="Add to Morphe" src="https://img.shields.io/badge/Morphe-Add%20this%20source-00A8FF?style=for-the-badge" height="32"/>
</a>

</div>

## Custom options

**Add this Candy Crush source to Morphe:**  
[![Add to Morphe](https://img.shields.io/badge/Morphe-Add%20this%20source-00A8FF?style=for-the-badge)](https://morphe.software/add-source?github=NitishKartik/candy-crush-morphe-patches&app=com.king.candycrushsaga&name=Candy%20Crush%20Custom)

[Latest release](https://github.com/NitishKartik/candy-crush-morphe-patches/releases)

Open the option for **Add boosters**, **Unlimited lives**, or **Add extra moves** on the patch selection screen and enter a custom value:

| Patch | Option | Default |
|---|---|---|
| Add boosters | Quantity of each booster | 1,000 |
| Unlimited lives | Duration in hours | 24 |
| Add extra moves | Extra moves per level | 5 |

Use the original ARM64 split APKs for Candy Crush Saga **1.340.0.1** or **1.341.2.1** in Standard install mode.

Every release also ships `patches-<version>.mpp.sha256`; check a download with
`sha256sum -c patches-<version>.mpp.sha256` before installing it.

This fork is based on [hxreborn's patches](https://github.com/hxreborn/morphe-patches).

Upstream Candy Crush changes are mirrored and released automatically every week; see
[docs/UPSTREAM.md](docs/UPSTREAM.md).

## Patches list

<!-- PATCHES_START -->
> **[v1.104.0-candy-crush.1](https://github.com/NitishKartik/candy-crush-morphe-patches/releases/tag/v1.104.0-candy-crush.1)**&nbsp;&nbsp;&middot;&nbsp;&nbsp;`main`&nbsp;&nbsp;&middot;&nbsp;&nbsp;**17 patches**&nbsp;&nbsp;&middot;&nbsp;&nbsp;[Full details](PATCHES.md)

### Hot apps

<table align="center">
<tr>
<td align="center" valign="top" width="100"><a href="PATCHES.md#candy-crush-saga-comkingcandycrushsaga"><img src="https://publicmetadata.co.uk/com.king.candycrushsaga" width="40" height="40" align="top" alt=""><br>Candy Crush Saga</a><br><sub>12&nbsp;new&nbsp;patches<br>6&nbsp;fixed<br>1&nbsp;new&nbsp;version</sub></td>
<td align="center" valign="top" width="100"><a href="PATCHES.md#candy-crush-soda-saga-comkingcandycrushsodasaga"><img src="https://publicmetadata.co.uk/com.king.candycrushsodasaga" width="40" height="40" align="top" alt=""><br>Candy Crush Soda Saga</a><br><sub>12&nbsp;new&nbsp;patches<br>1&nbsp;new&nbsp;version</sub></td>
<td align="center" valign="top" width="100"><a href="PATCHES.md#blossom-blast-saga-comkingblossomblast"><img src="https://publicmetadata.co.uk/com.king.blossomblast" width="40" height="40" align="top" alt=""><br>Blossom Blast Saga</a><br><sub>5&nbsp;new&nbsp;patches<br>1&nbsp;new&nbsp;version</sub></td>
</tr>
</table>

### All apps

<details>
<summary>Tap to reveal all 3 apps</summary>

| # | App | Patches | Version | Package |
|---|---|---|---|---|
| 1 | <img src="https://publicmetadata.co.uk/com.king.blossomblast" width="24" height="24" align="top" alt=""> [**Blossom Blast Saga**](PATCHES.md#blossom-blast-saga-comkingblossomblast) | 5 | `100.234.0.1`&nbsp;+1 | [`com.king.blossomblast`](https://play.google.com/store/apps/details?id=com.king.blossomblast) |
| 2 | <img src="https://publicmetadata.co.uk/com.king.candycrushsaga" width="24" height="24" align="top" alt=""> [**Candy Crush Saga**](PATCHES.md#candy-crush-saga-comkingcandycrushsaga) | 12 | `1.340.0.1`&nbsp;+1 | [`com.king.candycrushsaga`](https://play.google.com/store/apps/details?id=com.king.candycrushsaga) |
| 3 | <img src="https://publicmetadata.co.uk/com.king.candycrushsodasaga" width="24" height="24" align="top" alt=""> [**Candy Crush Soda…**](PATCHES.md#candy-crush-soda-saga-comkingcandycrushsodasaga "Candy Crush Soda Saga") | 12 | `1.331.3`, `1.332.6` | [`com.king.candycrushsoda…`](https://play.google.com/store/apps/details?id=com.king.candycrushsodasaga "com.king.candycrushsodasaga") |
| 4 | [**Universal**](PATCHES.md#universal) | 1 | - | - |

</details>

<!-- PATCHES_END -->

## Installing

If the button does not open Morphe Manager, manually add this repository URL in Morphe Manager:
`https://github.com/NitishKartik/candy-crush-morphe-patches`

<a href="https://morphe.software/add-source?github=NitishKartik/candy-crush-morphe-patches&amp;app=com.king.candycrushsaga&amp;name=Candy%20Crush%20Custom" title="Add Candy Crush patches to Morphe">
  <img src=".github/assets/add-to-morphe.svg" alt="Add to Morphe" height="48">
</a>

Manager needs Android 8.0 or later.

### Older releases

The **Add to Morphe** button always adds the latest release and keeps updating it. To install an
older build, open that release and use its **pinned** Add to Morphe button, or download its `.mpp`
and import it with **Sources → + → Local files**. Pinned sources live under `legacy/` and never
auto-update.

## Building

You need Java 21, the Android SDK (`ANDROID_HOME` or `sdk.dir` in `local.properties`) and a GitHub
token with `read:packages`:

```bash
./gradlew buildAndroid
```

The build writes the bundle to `patches/build/libs/`. See the
[Morphe documentation](https://github.com/MorpheApp/morphe-documentation) for setup instructions.

## Working on this repository

- [AGENTS.md](AGENTS.md) — rules and workflow for AI agents and maintainers.
- [CONTRIBUTING.md](CONTRIBUTING.md) — human contributor guide.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — how patches, extensions and native libraries fit together.
- [docs/BUILDING.md](docs/BUILDING.md) — local and CI builds, rebuilding the native library.
- [docs/RELEASING.md](docs/RELEASING.md) — one-command release and the manual fallback.
- [docs/SOURCES.md](docs/SOURCES.md) — how Morphe resolves sources, `main`, and pinned `legacy` bundles.
- [docs/UPSTREAM.md](docs/UPSTREAM.md) — rebasing onto a newer hxreborn release without losing the fork's changes.
- [docs/AUTOMATION.md](docs/AUTOMATION.md) — which workflows and scripts are required, and which are optional upstream leftovers.
- [reports/](reports/) — dated reports of every change, newest first. Read these before changing something.

Quick release, from any device with `gh`:

```bash
python3 tools/release.py 1.101.0-candy-crush.2 --notes-file notes.md
```

## Disclaimer

These patches are provided as is, without warranty of any kind, for **educational and personal
use only**.

- **Use them only on apps you legally own.** They are for studying, accessibility tweaks and
  personal customization of software you already own or that is free. They are not a piracy
  tool: do not use them to obtain paid apps, subscriptions or content you have not licensed, and
  do not redistribute patched copies of anyone's apps
- **No apps are distributed here.** This repository holds patch source code and the scripts that
  build it. It hosts no APKs
- **Non-commercial project.** There are no paid tiers, no ads and nothing for sale. Do not sell
  these patches or patched apps, and be wary of anyone who does
- **Use at your own risk.** Modifying apps can violate their terms of service and may lead to
  account restrictions, bans, data loss or apps that no longer work. The authors accept no
  liability for any consequence of using these patches and give no guarantee that they work on
  any particular app or version
- **No affiliation.** This project is not affiliated with, endorsed by or connected to Google,
  Morphe, ReVanced, King or any app developer. All trademarks belong to their respective owners
- **Takedown requests.** If you are a rights holder and believe something here infringes your
  rights, open an issue naming the exact file or patch and describing the concern. It will be
  reviewed promptly and in good faith

## License

These patches are licensed under the [GNU General Public License v3.0](LICENSE), with
additional conditions under GPLv3 Section 7 inherited from Morphe:

- **Attribution (7b):** all original notices and disclaimers are preserved.
- **Name & branding (7c & 7e):** the **"Morphe"** name, logos, and trademarks are not used to
  brand this project, which is a third-party bundle *for use with* Morphe.

See [NOTICE](NOTICE) for the full conditions.

Based on [hxreborn's patches](https://github.com/hxreborn/morphe-patches) and prior work by
[ReVanced](https://github.com/ReVanced). Changes and their dates are recorded in the Git history.
