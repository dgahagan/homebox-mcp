"""view_photos and the default save_to cache dir (PR #33 review cases)."""
from __future__ import annotations

from pathlib import Path

import httpx
import pytest

import homebox_mcp as hb


@pytest.fixture
def saw(box):
    return box.add_item("Saw", assetId="000-001")


def _heic_bytes() -> bytes:
    """A real (tiny) HEIF file, encoded in-test — pillow-heif is a dependency."""
    import io

    import pillow_heif
    from PIL import Image

    pillow_heif.register_heif_opener()
    if hasattr(pillow_heif, "register_heif_encoder"):
        pillow_heif.register_heif_encoder()
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), "red").save(buf, "HEIF")
    return buf.getvalue()


# --- view_photos ----------------------------------------------------------

def test_view_photos_downloads_every_photo_and_skips_the_rest(box, saw, tmp_path):
    box.add_attachment(saw, "Front", content=b"jpg1", type="photo",
                       mime="image/jpeg")
    box.add_attachment(saw, "Back", content=b"jpg2", type="photo",
                       mime="image/jpeg")
    box.add_attachment(saw, "Manual", content=b"pdf", type="manual",
                       mime="application/pdf")
    out = hb.view_photos("Saw", str(tmp_path))
    assert out["count"] == 2
    assert out["photos"][0]["path"] == str(tmp_path / f"{out['photos'][0]['id']}.jpg")
    contents = sorted(Path(p["path"]).read_bytes() for p in out["photos"])
    assert contents == [b"jpg1", b"jpg2"]
    assert not (tmp_path / "Manual.pdf").exists()


def test_view_photos_converts_heic_to_jpeg(box, saw, tmp_path):
    box.add_attachment(saw, "iPhone shot", content=_heic_bytes(), type="photo",
                       mime="image/heic")
    out = hb.view_photos("Saw", str(tmp_path))
    (photo,) = out["photos"]
    # the re-encoded file is a .jpg, so the reported type must say so
    assert photo["path"].endswith(".jpg")
    assert photo["mimeType"] == "image/jpeg"
    assert Path(photo["path"]).read_bytes().startswith(b"\xff\xd8")


def test_view_photos_link_photo_comes_back_as_its_url(box, saw, tmp_path):
    url = "https://example.com/spec.pdf"
    real = box.add_attachment(saw, "Front", content=b"jpg", type="photo",
                              mime="image/jpeg")
    link = box.add_attachment(saw, "Spec sheet", content=url.encode(),
                              type="photo", mime="link/url")
    out = hb.view_photos("Saw", str(tmp_path))
    by_id = {p["id"]: p for p in out["photos"]}
    # Homebox answers a link with a 302 — it has no file to download
    assert by_id[link["id"]]["url"] == url
    assert by_id[real["id"]]["path"] == str(tmp_path / f"{real['id']}.jpg")


def test_view_photos_one_failed_download_does_not_abort_the_call(router, tmp_path):
    from fake_homebox import FakeHomebox

    # respx resolves FIRST-registered routes first, so the 500 must be
    # registered before the fake's catch-all. Ids come from one shared
    # counter: item e1, attachments att2 and att3 (bad = the second).
    router.get("/entities/e1/attachments/att3").mock(
        return_value=httpx.Response(500, json={"error": "boom"}))
    box = FakeHomebox(router)
    saw = box.add_item("Saw", assetId="000-001")
    good = box.add_attachment(saw, "Front", content=b"jpg", type="photo",
                              mime="image/jpeg")
    bad = box.add_attachment(saw, "Back", content=b"jpg", type="photo",
                             mime="image/jpeg")
    assert (good["id"], bad["id"]) == ("att2", "att3")
    out = hb.view_photos("Saw", str(tmp_path))
    assert out["count"] == 1
    assert out["photos"][0]["id"] == good["id"]
    assert any(bad["id"] in e for e in out["errors"])


# --- get_attachment's default save_to -------------------------------------

def test_get_attachment_default_dir_is_created_on_first_use(
        box, saw, monkeypatch, tmp_path):
    cache = tmp_path / "cache"  # deliberately does not exist yet
    monkeypatch.setenv("HOMEBOX_ATTACHMENT_DIR", str(cache))
    att = box.add_attachment(saw, "Manual", content=b"abc")
    out = hb.get_attachment("Saw", att["id"])
    # first use must make the cache dir a DIRECTORY, not a file of that name
    assert cache.is_dir()
    # default path is keyed by entity id AND attachment id
    assert out["path"] == str(cache / saw["id"] / f"{att['id']}_Manual.pdf")
    assert Path(out["path"]).read_bytes() == b"abc"
    # and view_photos must still be able to create photos/<entity id>/ under it
    box.add_attachment(saw, "Front", content=b"jpg", type="photo",
                       mime="image/jpeg")
    out2 = hb.view_photos("Saw")
    assert out2["count"] == 1


def test_get_attachment_default_dir_does_not_collide(box, tmp_path, monkeypatch):
    monkeypatch.setenv("HOMEBOX_ATTACHMENT_DIR", str(tmp_path / "cache"))
    saw = box.add_item("Saw", assetId="000-001")
    drill = box.add_item("Drill", assetId="000-002")
    att_saw = box.add_attachment(saw, "Manual", content=b"saw")
    att_drill = box.add_attachment(drill, "Manual", content=b"drill")
    out_saw = hb.get_attachment("Saw", att_saw["id"])
    out_drill = hb.get_attachment("Drill", att_drill["id"])
    # same title on two items must not overwrite each other
    assert out_saw["path"] != out_drill["path"]
    assert Path(out_saw["path"]).read_bytes() == b"saw"
    assert Path(out_drill["path"]).read_bytes() == b"drill"
