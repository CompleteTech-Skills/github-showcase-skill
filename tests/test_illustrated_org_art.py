"""Illustrated org-banner and org-tile coverage using scripts/showcase.py.

Exercises the documented --illustration path with synthetic portrait and
landscape PNGs against the bundled public brand configuration without
committed golden files.
"""
from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from PIL import Image, ImageChops, ImageDraw

from conftest import EX, run_cli
from ctshowcase import social, svglint

SVG_NS = {"svg": "http://www.w3.org/2000/svg"}

BANNER_SIZE = (1600, 400)
BANNER_ILLUST_BOX = (1040, 40, 1504, 360)  # (x0, y0, x1, y1)
BANNER_IDENTITY_RIGHT = 960  # covers brand master (96..576) and display name (96..956)
BANNER_JPEG_MARGIN = 8  # allow one 8x8 DCT block of spillover around edges

TILE_SVG_SIZE = (400, 160)
TILE_PREVIEW_SCALE = 2
TILE_ILLUST_BOX = (256, 16, 384, 144)
TILE_AVATAR_BOX = (16, 14, 104, 102)

BODY_RGB = (255, 110, 20)
ACCENT_RGB = (40, 235, 110)

ORIENTATIONS = [
    ("portrait", (200, 400)),
    ("landscape", (400, 200)),
]

BANNER_OWNERS = [
    ("CompleteTech-Skills", "brand-master"),
    ("Jev-Engineering", "display-name"),
]

TILE_OWNER = "Jev-Engineering"  # display name fits the 136 px column left of an illustration


def _make_illustration(path: Path, size: tuple[int, int]) -> Path:
    """Write an RGBA PNG with a distinctive outer frame and inner diamond."""
    w, h = size
    im = Image.new("RGBA", size, (*BODY_RGB, 255))
    draw = ImageDraw.Draw(im)
    cx, cy = w / 2, h / 2
    rx, ry = w * 0.3, h * 0.3
    draw.polygon(
        [(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)],
        fill=(*ACCENT_RGB, 255),
    )
    im.save(path, "PNG")
    return path


def _parse_json(proc) -> dict:
    assert proc.returncode == 0, proc.stderr or proc.stdout
    return json.loads(proc.stdout)


def _max_channel_diff_bbox(base: Image.Image, other: Image.Image, threshold: int, box=None):
    """Return (bbox, changed_pixel_count) where max RGB channel diff exceeds threshold."""
    a = base.convert("RGB")
    b = other.convert("RGB")
    if box is not None:
        a = a.crop(box)
        b = b.crop(box)
    diff = ImageChops.difference(a, b)
    r, g, bl = diff.split()
    mx = ImageChops.lighter(ImageChops.lighter(r, g), bl)
    mask = mx.point(lambda v: 255 if v > threshold else 0)
    bbox = mask.getbbox()
    if bbox is None:
        return None, 0
    if box is not None:
        bbox = (bbox[0] + box[0], bbox[1] + box[1], bbox[2] + box[0], bbox[3] + box[1])
    count = mask.histogram()[255]
    return bbox, count


def _color_bbox(img: Image.Image, target_rgb: tuple[int, int, int], tol: int, box=None):
    """Return (bbox, matching_pixel_count) for pixels within per-channel tolerance of target_rgb."""
    rgb = img.convert("RGB")
    if box is not None:
        rgb = rgb.crop(box)
    solid = Image.new("RGB", rgb.size, target_rgb)
    diff = ImageChops.difference(rgb, solid)
    r, g, bl = diff.split()
    mx = ImageChops.lighter(ImageChops.lighter(r, g), bl)
    mask = mx.point(lambda v: 255 if v <= tol else 0)
    bbox = mask.getbbox()
    if bbox is None:
        return None, 0
    if box is not None:
        bbox = (bbox[0] + box[0], bbox[1] + box[1], bbox[2] + box[0], bbox[3] + box[1])
    count = mask.histogram()[255]
    return bbox, count


def _expected_fit(src_size: tuple[int, int], box: tuple[int, int, int, int]) -> tuple[float, float, float, float]:
    sw, sh = src_size
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    k = min(bw / sw, bh / sh)
    w, h = sw * k, sh * k
    return (x0 + (bw - w) / 2, y0 + (bh - h) / 2, w, h)


def _assert_aspect_close(bbox: tuple[int, int, int, int], src_size: tuple[int, int], rel_tol: float = 0.08):
    bw = bbox[2] - bbox[0]
    bh = bbox[3] - bbox[1]
    assert bw > 0 and bh > 0
    actual_ratio = bw / bh
    expected_ratio = src_size[0] / src_size[1]
    assert abs(actual_ratio - expected_ratio) / expected_ratio <= rel_tol, (
        f"aspect ratio mismatch: bbox={bbox} ({actual_ratio:.3f}) vs src={src_size} ({expected_ratio:.3f})"
    )


def _scale_box(box: tuple[int, int, int, int], scale: int) -> tuple[int, int, int, int]:
    return (box[0] * scale, box[1] * scale, box[2] * scale, box[3] * scale)


@pytest.mark.parametrize("owner,layout_kind", BANNER_OWNERS)
@pytest.mark.parametrize("orient,src_size", ORIENTATIONS)
def test_org_banner_illustration_visibility_proportions_and_diagnostics(tmp_path, owner, layout_kind, orient, src_size):
    illust = _make_illustration(tmp_path / f"{orient}.png", src_size)
    plain_path = tmp_path / f"{owner}-plain.jpg"
    illust_path = tmp_path / f"{owner}-{orient}.jpg"

    plain_meta = _parse_json(run_cli("--format", "json", "org-banner", "--org", owner, "--out", plain_path))
    illust_meta = _parse_json(
        run_cli("--format", "json", "org-banner", "--org", owner, "--illustration", illust, "--out", illust_path)
    )

    assert plain_meta["result"] == "ok", layout_kind
    assert illust_meta["result"] == "ok", layout_kind
    assert "needs-input:org-illustration" in plain_meta["logs"]
    assert "needs-input:org-illustration" not in illust_meta["logs"]

    for path, meta in ((plain_path, plain_meta), (illust_path, illust_meta)):
        raw_size = path.stat().st_size
        assert meta["bytes"] == raw_size
        assert raw_size <= social.ORG_BUDGET
        with Image.open(path) as im:
            assert im.format == "JPEG"
            assert im.size == BANNER_SIZE

    assert plain_path.read_bytes() != illust_path.read_bytes()

    with Image.open(plain_path) as plain_im, Image.open(illust_path) as illust_im:
        # Identity area on the left must remain undisturbed.
        id_bbox, id_changed = _max_channel_diff_bbox(
            plain_im, illust_im, threshold=25, box=(0, 0, BANNER_IDENTITY_RIGHT, BANNER_SIZE[1])
        )
        assert id_changed == 0, f"{owner} ({layout_kind}) identity area altered: {id_bbox} ({id_changed} px)"

        # Illustration must be visible inside its target box with matching proportions.
        diff_bbox, diff_count = _max_channel_diff_bbox(plain_im, illust_im, threshold=25)
        assert diff_bbox is not None and diff_count > 5_000
        x0, y0, x1, y1 = BANNER_ILLUST_BOX
        assert diff_bbox[0] >= x0 - BANNER_JPEG_MARGIN
        assert diff_bbox[1] >= y0 - BANNER_JPEG_MARGIN
        assert diff_bbox[2] <= x1 + BANNER_JPEG_MARGIN
        assert diff_bbox[3] <= y1 + BANNER_JPEG_MARGIN
        _assert_aspect_close(diff_bbox, src_size)

        # Both the body frame and inner diamond accent should survive JPEG compression.
        _, body_px = _color_bbox(illust_im, BODY_RGB, tol=45, box=BANNER_ILLUST_BOX)
        _, accent_px = _color_bbox(illust_im, ACCENT_RGB, tol=45, box=BANNER_ILLUST_BOX)
        assert body_px > 5_000
        assert accent_px > 1_000


@pytest.mark.parametrize("owner,_layout_kind", BANNER_OWNERS)
def test_org_banner_illustration_byte_stability(tmp_path, owner, _layout_kind):
    illust = _make_illustration(tmp_path / "landscape.png", (400, 200))
    out1 = tmp_path / f"{owner}-1.jpg"
    out2 = tmp_path / f"{owner}-2.jpg"

    _parse_json(run_cli("--format", "json", "org-banner", "--org", owner, "--illustration", illust, "--out", out1))
    _parse_json(run_cli("--format", "json", "org-banner", "--org", owner, "--illustration", illust, "--out", out2))

    assert out1.read_bytes() == out2.read_bytes()


AVATAR = EX / "orgs" / "CompleteTech-Skills" / "avatar-500.png"


@pytest.mark.parametrize("orient,src_size", ORIENTATIONS)
def test_org_tile_illustration_visibility_proportions_svg_lint_and_preview(tmp_path, orient, src_size):
    owner = TILE_OWNER
    illust = _make_illustration(tmp_path / f"tile-{orient}.png", src_size)
    plain_svg = tmp_path / "plain.svg"
    plain_png = tmp_path / "plain.png"
    illust_svg = tmp_path / f"{orient}.svg"
    illust_png = tmp_path / f"{orient}.png"

    plain_meta = _parse_json(
        run_cli("--format", "json", "org-tile", "--org", owner, "--avatar", AVATAR, "--out", plain_svg, "--png", plain_png)
    )
    illust_meta = _parse_json(
        run_cli(
            "--format",
            "json",
            "org-tile",
            "--org",
            owner,
            "--avatar",
            AVATAR,
            "--illustration",
            illust,
            "--out",
            illust_svg,
            "--png",
            illust_png,
        )
    )

    assert plain_meta["lint"]["result"] == "PASS"
    assert illust_meta["lint"]["result"] == "PASS"
    assert svglint.lint_file("tile", plain_svg)["result"] == "PASS"
    assert svglint.lint_file("tile", illust_svg)["result"] == "PASS"
    assert str(illust_svg) in illust_meta["outputs"]
    assert str(illust_png) in illust_meta["outputs"]
    assert "needs-input:org-avatar" not in plain_meta["logs"]
    assert "needs-input:org-avatar" not in illust_meta["logs"]
    assert plain_svg.read_bytes() != illust_svg.read_bytes()

    # Check SVG <image> geometry matches the centered aspect-preserving fit inside TILE_ILLUST_BOX.
    exp_x, exp_y, exp_w, exp_h = _expected_fit(src_size, TILE_ILLUST_BOX)
    root = ET.fromstring(illust_svg.read_text(encoding="utf-8"))
    images = root.findall(".//svg:image", SVG_NS)
    assert len(images) >= 2  # avatar + illustration
    matched = []
    for node in images:
        x = float(node.attrib["x"])
        y = float(node.attrib["y"])
        w = float(node.attrib["width"])
        h = float(node.attrib["height"])
        if x >= TILE_ILLUST_BOX[0] - 0.5:
            matched.append((x, y, w, h))
    assert len(matched) == 1
    ix, iy, iw, ih = matched[0]
    assert abs(ix - exp_x) <= 0.5
    assert abs(iy - exp_y) <= 0.5
    assert abs(iw - exp_w) <= 0.5
    assert abs(ih - exp_h) <= 0.5

    scaled_box = _scale_box(TILE_ILLUST_BOX, TILE_PREVIEW_SCALE)
    scaled_avatar = _scale_box(TILE_AVATAR_BOX, TILE_PREVIEW_SCALE)
    expected_png_size = (TILE_SVG_SIZE[0] * TILE_PREVIEW_SCALE, TILE_SVG_SIZE[1] * TILE_PREVIEW_SCALE)

    with Image.open(plain_png) as plain_im, Image.open(illust_png) as illust_im:
        assert plain_im.format == "PNG" and plain_im.size == expected_png_size
        assert illust_im.format == "PNG" and illust_im.size == expected_png_size

        # Plain tile has none of the distinctive illustration colors in the target box.
        _, plain_body_px = _color_bbox(plain_im, BODY_RGB, tol=30, box=scaled_box)
        assert plain_body_px == 0

        # Illustrated tile shows both distinctive colors strictly inside the target box with right proportions.
        body_bbox, body_px = _color_bbox(illust_im, BODY_RGB, tol=30)
        _, accent_px = _color_bbox(illust_im, ACCENT_RGB, tol=30, box=scaled_box)
        assert body_bbox is not None and body_px > 2_000 and accent_px > 500
        assert body_bbox[0] >= scaled_box[0] - 2
        assert body_bbox[1] >= scaled_box[1] - 2
        assert body_bbox[2] <= scaled_box[2] + 2
        assert body_bbox[3] <= scaled_box[3] + 2
        _assert_aspect_close(body_bbox, src_size)

        # Avatar region stays unchanged when --illustration is added.
        _, avatar_changed = _max_channel_diff_bbox(plain_im, illust_im, threshold=5, box=scaled_avatar)
        assert avatar_changed == 0


@pytest.mark.parametrize("with_avatar", [False, True])
@pytest.mark.parametrize("with_illust", [False, True])
def test_org_tile_missing_avatar_and_optional_png_diagnostics(tmp_path, with_avatar, with_illust):
    owner = TILE_OWNER
    out_svg = tmp_path / f"a{int(with_avatar)}-i{int(with_illust)}.svg"
    cmd = ["--format", "json", "org-tile", "--org", owner, "--out", out_svg]
    if with_avatar:
        cmd.extend(["--avatar", AVATAR])
    if with_illust:
        cmd.extend(["--illustration", _make_illustration(tmp_path / "illust.png", (200, 400))])

    meta = _parse_json(run_cli(*cmd))

    assert meta["result"] == "ok"
    assert meta["lint"]["result"] == "PASS"
    assert meta["outputs"] == [str(out_svg)]
    assert svglint.lint_file("tile", out_svg)["result"] == "PASS"
    if with_avatar:
        assert "needs-input:org-avatar" not in meta["logs"]
    else:
        assert "needs-input:org-avatar" in meta["logs"]


def test_org_tile_illustration_byte_stability(tmp_path):
    owner = TILE_OWNER
    illust = _make_illustration(tmp_path / "portrait.png", (200, 400))
    svg1, png1 = tmp_path / "t1.svg", tmp_path / "t1.png"
    svg2, png2 = tmp_path / "t2.svg", tmp_path / "t2.png"

    _parse_json(
        run_cli("--format", "json", "org-tile", "--org", owner, "--avatar", AVATAR, "--illustration", illust, "--out", svg1, "--png", png1)
    )
    _parse_json(
        run_cli("--format", "json", "org-tile", "--org", owner, "--avatar", AVATAR, "--illustration", illust, "--out", svg2, "--png", png2)
    )

    assert svg1.read_bytes() == svg2.read_bytes()
    assert png1.read_bytes() == png2.read_bytes()
