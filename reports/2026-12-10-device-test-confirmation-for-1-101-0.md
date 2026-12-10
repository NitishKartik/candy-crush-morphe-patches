# Device test confirmation for 1.101.0

- **Date:** 2026-12-10
- **Author:** NitishKartik (reported), recorded by AI
- **Version:** 1.101.0-candy-crush.1
- **Related:** release `v1.101.0-candy-crush.1`

## What changed

No code change. The published `1.101.0-candy-crush.1` bundle was installed and tested on a device,
and the patched game runs correctly.

## Why

This closes the last verification gap for the release: CI proved the bundle builds, and the device
test proves the patches apply and the game works after patching.

## Details

- Bundle: `patches-1.101.0-candy-crush.1.mpp`
- Source added through Morphe Manager
- Patches applied and the game launched normally
- No crash, freeze or broken feature reported
- Game and exact version were not specified in the report; the bundle targets Candy Crush Saga
  `1.340.0.1` and `1.341.2.1`, Soda `1.331.3`/`1.332.6`, and Blossom `100.234.0.1`/`100.235.1.0`

## Verification

- [x] User confirmed the patched game works on device
- [x] Build workflow passed for the same commit
- [ ] Automated device test (not available; manual confirmation)

## Breaking changes / migration

None.

## Follow-ups

When reporting future device tests, include the game and exact version so the report records exactly
which target was verified.
