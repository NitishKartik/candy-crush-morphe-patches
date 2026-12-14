#!/usr/bin/env python3
"""Tests for tools/pin_old_releases.py."""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import pin_old_releases as pin  # noqa: E402

REPO = "NitishKartik/candy-crush-morphe-patches"
BODY = (
    "[**Add to Morphe**](https://morphe.software/add-source?github=NitishKartik/candy-crush-morphe-patches&app=com.king.candycrushsaga&name=Candy%20Crush%20Custom)\n"
    "\n"
    "This button adds the latest release and keeps itself updated. To install an older build, open that old release and use its pinned button instead.\n"
    "\n"
    "Candy Crush Saga, Candy Crush Soda Saga and Blossom Blast Saga only.\n"
)


def test_pins_the_source_link_and_replaces_the_latest_sentence():
    out = pin.pinned_body(BODY, REPO, "1.101.0-candy-crush.1")
    assert f"github={REPO}/tree/main/legacy/v1.101.0-candy-crush.1&app=" in out
    assert "This button adds the latest release" not in out
    assert "pinned 1.101.0-candy-crush.1 build" in out
    assert "[**Add to Morphe (pinned)**]" in out
    assert out.endswith("Candy Crush Saga, Candy Crush Soda Saga and Blossom Blast Saga only.\n")


def test_inserts_the_pinned_sentence_when_the_notes_do_not_have_one():
    body = (
        "[**Add to Morphe**](https://morphe.software/add-source?github=NitishKartik/candy-crush-morphe-patches)\n"
        "\n"
        "Bundle notes.\n"
    )
    out = pin.pinned_body(body, REPO, "1.99.0-candy-crush.2")
    assert f"legacy/v1.99.0-candy-crush.2)" in out
    assert "pinned 1.99.0-candy-crush.2 build" in out
    assert out.index("pinned 1.99.0-candy-crush.2 build") < out.index("Bundle notes.")


def test_is_idempotent():
    once = pin.pinned_body(BODY, REPO, "1.101.0-candy-crush.1")
    assert pin.pinned_body(once, REPO, "1.101.0-candy-crush.1") == once


def test_leaves_notes_without_a_source_link_alone():
    body = "No button here.\n"
    assert pin.pinned_body(body, REPO, "1.0-candy-crush.1") == body


def test_legacy_bundle_matches_the_morphe_shape():
    bundle = pin.legacy_bundle(
        "1.101.0-candy-crush.1",
        "https://example.test/patches-1.101.0-candy-crush.1.mpp",
        "2026-12-10T05:07:12Z",
        "pinned",
    )
    assert bundle == {
        "created_at": "2026-12-10T05:07:12",
        "description": "pinned",
        "download_url": "https://example.test/patches-1.101.0-candy-crush.1.mpp",
        "signature_download_url": "",
        "version": "1.101.0-candy-crush.1",
    }


def test_release_version_strips_the_v():
    assert pin.release_version("v1.87.0-candy-crush.2") == "1.87.0-candy-crush.2"
    assert pin.release_version("1.2.3") == "1.2.3"


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
    print("pin_old_releases: OK")
