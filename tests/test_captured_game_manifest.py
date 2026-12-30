"""Regression coverage for a sanitized, inert public package manifest fixture.

The captured metadata is public repository test input. Its package.json value is
kept as nested JSON text because metadata consumers parse it just like a capture;
the embedded commands are declarative evidence only and are never executed.
"""
import json

from ctshowcase.detect import detect_type
from ctshowcase.facts import RepoFacts

from conftest import FIX


FIXTURE = FIX / "jevplay-games__jev-minesweeper.json"


def test_public_captured_game_manifest_is_valid_and_preserves_detection_evidence():
    meta = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert meta["owner"] == "jevplay-games"
    assert meta["repo"] == "jev-minesweeper"

    manifest_text = meta["manifests"]["package.json"]
    manifest = json.loads(manifest_text)
    assert manifest["name"] == "jev-safesweep"
    assert manifest["version"] == "1.0.0"
    assert manifest["type"] == "module"
    assert manifest["engines"] == {"node": ">=22.16.0"}
    assert manifest["scripts"] == {
        "start": "node server/main.js",
        "test": "node --test",
        "test:coverage": "node --experimental-test-coverage --test",
        "bench": "node bench/run.js",
        "bench:cpu": "node --no-warnings bench/cpu.js",
        "verify": "node scripts/verify-replay.js",
        "manifest": "node scripts/manifest.js",
        "discord:register": "node scripts/register-command.js",
        "backup": "node scripts/backup.js",
        "deploy": "npx wrangler@4.68.0 deploy",
        "db:local": "npx wrangler@4.68.0 d1 migrations apply DB --local",
        "db:remote": "npx wrangler@4.68.0 d1 migrations apply DB --remote",
        "deploy:godaddy": "node scripts/godaddy-deploy.js",
    }
    assert "dependencies" not in manifest
    assert "devDependencies" not in manifest

    # Retain independent captured file inventory evidence alongside the manifest.
    assert "package.json" in meta["files"]
    assert "package-lock.json" in meta["files"]
    assert "server/main.js" in meta["files"]
    assert meta["file_sizes"]["package.json"] > 0

    facts = RepoFacts(meta)
    assert facts.dependencies() == []
    assert detect_type(meta, facts) == ("game", 12)

