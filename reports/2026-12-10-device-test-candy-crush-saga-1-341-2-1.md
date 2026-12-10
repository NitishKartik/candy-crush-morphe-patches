# Device test: Candy Crush Saga 1.341.2.1

- **Date:** 2026-12-10
- **Author:** NitishKartik (reported), recorded by AI
- **Version:** 1.101.0-candy-crush.1
- **Related:** release `v1.101.0-candy-crush.1`, [earlier device test report](2026-12-10-device-test-confirmation-for-1-101-0.md)

## What changed

No code change. This pins down the device test from the earlier report: the game tested was
**Candy Crush Saga 1.341.2.1**, not one of the other supported targets.

## Why

The first report recorded a successful device test without naming the game and version. This follow-up
records the exact target so support and future rebases know which version was actually verified.

## Details

- Game: Candy Crush Saga (`com.king.candycrushsaga`)
- Version: `1.341.2.1`
- Bundle: `patches-1.101.0-candy-crush.1.mpp`
- Installed and patched through Morphe Manager
- Patched game launched and worked normally

The other targets remain CI-verified only:

- Candy Crush Saga `1.340.0.1`
- Candy Crush Soda Saga `1.331.3`, `1.332.6`
- Blossom Blast Saga `100.234.0.1`, `100.235.1.0`

## Verification

- [x] Candy Crush Saga 1.341.2.1 confirmed working on device by the user
- [x] Build workflow passed for bundle `1.101.0-candy-crush.1`

## Breaking changes / migration

None.

## Follow-ups

Device-test the remaining targets when convenient, especially Soda and the older Saga `1.340.0.1`
build.
