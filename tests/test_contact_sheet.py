from pathlib import Path

from PIL import Image

from conftest import ROOT, run_cli

EXA = ROOT / "assets" / "examples"


def test_stack_and_grid(tmp_path):
    p = run_cli("contact-sheet", EXA / "banner-php2shell.png", "--mode", "stack", "--widths", "1012,390", "--out", tmp_path / "s.png")
    assert p.returncode == 0, p.stderr
    dark = Image.open(tmp_path / "s.on-github-dark.png").convert("RGB")
    light = Image.open(tmp_path / "s.on-github-light.png").convert("RGB")
    assert dark.getpixel((2, 2)) == (13, 17, 23) and light.getpixel((2, 2)) == (255, 255, 255)
    assert dark.width == 24 + 1012 + 24
    p = run_cli("contact-sheet", EXA / "card-example.svg", EXA / "card-jev-minesweeper.svg", "--cols", "2", "--out", tmp_path / "g.png")
    assert p.returncode == 0 and Image.open(tmp_path / "g.on-github-dark.png").width == 24 + 2 * (400 + 24)


def test_avatar_masks_and_svg_without_preview(tmp_path):
    av = tmp_path / "a.png"
    Image.new("RGB", (500, 500), (0, 31, 63)).save(av)
    p = run_cli("contact-sheet", av, "--mode", "avatar", "--mask", "circle", "--out", tmp_path / "av.png")
    assert p.returncode == 0
    im = Image.open(tmp_path / "av.on-github-light.png").convert("RGB")
    assert im.getpixel((24, 24)) == (255, 255, 255)  # circle corner shows the page
    (tmp_path / "x.svg").write_text("<svg")  # no PNG sibling and not renderable: usage error, never a traceback
    assert run_cli("contact-sheet", tmp_path / "x.svg", "--out", tmp_path / "x.png").returncode == 2


def test_cross_surface_complete_review_order_and_determinism(tmp_path):
    import json

    # Distinct, deliberately simple fixtures make every rendered surface easy to
    # identify after the contact sheet's palette quantization.
    fixtures = {
        "avatar": ((80, 80), (220, 35, 45)),
        "banner": ((600, 100), (35, 190, 65)),
        "card": ((400, 200), (40, 80, 220)),
        "social": ((640, 320), (220, 180, 35)),
        "org-banner": ((600, 120), (180, 45, 190)),
    }
    paths = {}
    for name, (size, color) in fixtures.items():
        path = tmp_path / f"{name}.png"
        Image.new("RGB", size, color).save(path)
        paths[name] = path

    def render(out):
        return run_cli(
            "--format", "json", "contact-sheet", "--org", "CompleteTech-Skills",
            "--cross-surface", "--out", out,
            "--avatar", paths["avatar"], "--banner", paths["banner"],
            "--card", paths["card"], "--social", paths["social"],
            "--org-banner", paths["org-banner"],
        )

    out = tmp_path / "review.png"
    p = render(out)
    assert p.returncode == 0, p.stderr
    result = json.loads(p.stdout)
    assert result["result"] == "ok" and result["logs"] == []
    assert len(result["outputs"]) == 2
    dark_path, light_path = map(Path, result["outputs"])
    assert dark_path.name == "review.on-github-dark.png"
    assert light_path.name == "review.on-github-light.png"

    expected = [fixtures[k][1] for k in ("avatar", "banner", "card", "social", "org-banner")]
    dimensions = [(32, 32), (1012, 169), (400, 200), (640, 320), (1012, 202)]
    for path, background in ((dark_path, (13, 17, 23)), (light_path, (255, 255, 255))):
        with Image.open(path) as opened:
            image = opened.convert("RGB")
        assert image.getpixel((2, 2)) == background
        # Each colored interior must occur at the documented row's center.
        y = 24 + 36
        for color, (width, height) in zip(expected, dimensions):
            y += 22
            pixel = image.getpixel((24 + width // 2, y + height // 2))
            assert max(abs(a - b) for a, b in zip(pixel, color)) <= 24
            y += height + 24
        # Rounded 32 px avatar: its corner shows the page and its center the art.
        avatar_top = 24 + 36 + 22
        assert image.getpixel((24, avatar_top)) == background
        avatar_center = image.getpixel((24 + 16, avatar_top + 16))
        assert max(abs(a - b) for a, b in zip(avatar_center, expected[0])) <= 24

    second = render(tmp_path / "repeat" / "review.png")
    assert second.returncode == 0, second.stderr
    repeated_paths = list(map(Path, json.loads(second.stdout)["outputs"]))
    assert [path.read_bytes() for path in repeated_paths] == [dark_path.read_bytes(), light_path.read_bytes()]

    empty = run_cli("--format", "json", "contact-sheet", "--org", "CompleteTech-Skills",
                    "--cross-surface", "--out", tmp_path / "empty.png")
    assert empty.returncode == 2
