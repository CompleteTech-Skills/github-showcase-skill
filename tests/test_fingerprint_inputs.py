"""The documented metadata and local checkout inputs determine the fingerprint."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import ROOT, meta_dict, run_cli


def _write_target(root: Path, **metadata) -> tuple[Path, Path]:
    checkout = root / "checkout with spaces"
    (checkout / ".github").mkdir(parents=True)
    (checkout / "assets").mkdir()
    (checkout / "assets" / "icon.png").write_bytes(b"synthetic Northwind icon v1")
    meta = root / "northwind metadata.json"
    details = meta_dict(topics=["python", "triage"])
    details.update(metadata)
    meta.write_text(json.dumps(details), encoding="utf-8")
    return meta, checkout


def _fingerprint(meta: Path, checkout: Path) -> str:
    result = run_cli("--meta", meta, "--repo-dir", checkout, "fingerprint", "--out-dir", "outputs")
    assert result.returncode == 0, result.stdout + result.stderr
    return json.loads(result.stdout)["fingerprint"]


@pytest.mark.parametrize(
    ("change", "override"),
    [
        ("description", {"description": "Route Northwind customer requests."}),
        ("topic membership", {"topics": ["python", "triage", "support"]}),
        ("visibility", {"visibility": "private"}),
        ("license", {"license": "Apache-2.0"}),
        ("language", {"language": "Rust"}),
    ],
)
def test_documented_metadata_changes_change_fingerprint(tmp_path, change, override):
    meta, checkout = _write_target(tmp_path)
    baseline = _fingerprint(meta, checkout)
    changed_meta = json.loads(meta.read_text(encoding="utf-8"))
    changed_meta.update(override)
    changed_path = tmp_path / f"{change}.json"
    changed_path.write_text(json.dumps(changed_meta), encoding="utf-8")

    assert _fingerprint(changed_path, checkout) != baseline


def test_topic_reordering_does_not_change_fingerprint(tmp_path):
    meta, checkout = _write_target(tmp_path)
    baseline = _fingerprint(meta, checkout)
    reordered = json.loads(meta.read_text(encoding="utf-8"))
    reordered["topics"].reverse()
    changed_path = tmp_path / "reordered topics.json"
    changed_path.write_text(json.dumps(reordered), encoding="utf-8")

    assert _fingerprint(changed_path, checkout) == baseline


def test_selected_icon_bytes_change_fingerprint(tmp_path):
    meta, checkout = _write_target(tmp_path)
    (checkout / ".github" / "showcase.yml").write_text('icon: "assets/custom icon.png" # selected icon\n', encoding="utf-8")
    (checkout / "assets" / "custom icon.png").write_bytes(b"Northwind selected icon v1")
    baseline = _fingerprint(meta, checkout)
    (checkout / "assets" / "custom icon.png").write_bytes(b"Northwind selected icon v2")

    assert _fingerprint(meta, checkout) != baseline


def test_repository_override_changes_fingerprint(tmp_path):
    meta, checkout = _write_target(tmp_path)
    override = checkout / ".github" / "showcase.yml"
    override.write_text("subtitle: First synthetic subtitle.\n", encoding="utf-8")
    baseline = _fingerprint(meta, checkout)
    override.write_text("subtitle: Second synthetic subtitle.\n", encoding="utf-8")

    assert _fingerprint(meta, checkout) != baseline


def test_stdlib_cli_accepts_quoted_override_path_and_appends_github_output(tmp_path):
    meta, checkout = _write_target(tmp_path)
    (checkout / ".github" / "showcase.yml").write_text(
        'icon: "assets/icon with spaces.png" # keep the path quoted\n', encoding="utf-8"
    )
    (checkout / "assets" / "icon with spaces.png").write_bytes(b"Northwind quoted icon")
    output = tmp_path / "GitHub output.txt"
    output.write_text("prior=value\n", encoding="utf-8")
    env = dict(os.environ, GITHUB_OUTPUT=str(output))
    args = ["--meta", str(meta), "--repo-dir", str(checkout), "fingerprint", "--github-output", "--out-dir", "outputs"]
    script = ROOT / "scripts" / "showcase.py"

    regular = run_cli(*args)
    stdlib = subprocess.run(
        [sys.executable, "-S", str(script), *args], capture_output=True, text=True, encoding="utf-8", env=env
    )

    assert regular.returncode == 0, regular.stdout + regular.stderr
    assert stdlib.returncode == 0, stdlib.stdout + stdlib.stderr
    regular_payload = json.loads(regular.stdout)
    stdlib_payload = json.loads(stdlib.stdout)
    assert stdlib_payload["fingerprint"] == regular_payload["fingerprint"]
    assert stdlib_payload["changed"] == regular_payload["changed"]
    assert output.read_text(encoding="utf-8").splitlines() == [
        "prior=value",
        f"changed={'true' if stdlib_payload['changed'] else 'false'}",
        f"fingerprint={stdlib_payload['fingerprint']}",
    ]
