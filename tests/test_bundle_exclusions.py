"""Exercise the local ClawHub bundle ignore model with empty synthetic files."""

from pathlib import Path

from scripts import validate_quality


def test_bundle_exclusions_on_synthetic_tree(tmp_path, monkeypatch):
    repo = Path(__file__).resolve().parents[1]
    (tmp_path / ".clawhubignore").write_text(
        (repo / ".clawhubignore").read_text(encoding="utf-8"), encoding="utf-8"
    )
    monkeypatch.setattr(validate_quality, "ROOT", tmp_path)
    patterns = validate_quality.ignore_patterns()

    excluded = {
        ".env",
        ".env.local",
        "services/api/.env.production",
        "secrets.json",
        "config/client_secret.ini",
        "services/api/host_local.ini",
        "scratch.tmp",
        "preview/banner.png",
        "assets/preview.webp",
        ".showcase-cache/render.svg",
        "__pycache__/module.pyc",
        ".pytest_cache/state",
        ".ruff_cache/state",
        ".venv/pyvenv.cfg",
        "env/settings.ini",
        "ENV/settings.ini",
    }
    eligible = {
        "SKILL.md",
        "scripts/showcase.py",
        "scripts/ctshowcase/card.py",
        "references/brand.yaml",
        "references/brand.schema.json",
        "config.env",
        "env.example",
        "secrets-example.json",
        "client_secret.example.ini",
        "host_local.example.ini",
        "scratch.template",
        "assets/preview.svg",
        "references/standard/topics.yaml",
    }

    for rel in excluded | eligible:
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()

    for rel in excluded:
        assert validate_quality.ignored(rel, patterns), rel
    for rel in eligible:
        assert not validate_quality.ignored(rel, patterns), rel

    candidates = {
        path.relative_to(tmp_path).as_posix()
        for path in validate_quality.publish_candidate_files(patterns)
    }
    assert candidates.isdisjoint(excluded)
    assert eligible <= candidates
