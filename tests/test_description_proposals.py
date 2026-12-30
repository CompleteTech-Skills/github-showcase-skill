"""CLI handoff tests for GitHub About description proposals (X1)."""
import hashlib
import json

import pytest

from conftest import run_cli
from ctshowcase.describe import propose


@pytest.fixture
def about_inputs(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    readme = repo / "README.md"
    original_readme = b"# Synthetic Repository\r\n\r\nKeep this README byte for byte.\r\n"
    readme.write_bytes(original_readme)
    meta = tmp_path / "meta.json"
    records = tmp_path / "records.jsonl"
    return repo, readme, original_readme, meta, records


def describe(inputs, text, *, records=False):
    repo, _, _, meta, record_path = inputs
    meta.write_text(json.dumps({"owner": "Northwind-Trading-Co", "repo": "invoice-helper",
                                "visibility": "public", "description": text,
                                "created_at": "2026-01-01T00:00:00Z"}), encoding="utf-8")
    args = ["--format", "json", "--meta", meta, "--repo-dir", repo, "describe"]
    if records:
        args += ["--records", record_path]
    return run_cli(*args), record_path


@pytest.mark.parametrize("disclaimer", [
    "Not affiliated with Northwind.",
    "Unofficial Northwind tool.",
    "Independent and not endorsed by Northwind.",
])
def test_cli_proposes_supported_trailing_disclaimers(about_inputs, disclaimer):
    original = f"Create invoice reports for small teams; {disclaimer}"
    helper = propose(original, slug="invoice-helper", type_="cli", has_brand_assets=False)
    assert helper["text"] == "Create invoice reports for small teams."
    proc, _ = describe(about_inputs, original, records=True)
    assert proc.returncode == 1
    result = json.loads(proc.stdout)
    assert result["result"] == "fail"
    assert result["text"] == original  # CLI's current/original About value
    assert result["proposed"] == "Create invoice reports for small teams."
    assert result["edits"] == ["remove-disclaimer"]
    assert next(c for c in result["checks"] if c["rule"] == "X1")["result"] == "fail"

    record = json.loads(about_inputs[4].read_text(encoding="utf-8"))
    assert record["before_sha256"] == hashlib.sha256(original.encode()).hexdigest()
    assert record["after"] == result["proposed"]
    assert record["rule"] == "§4.1 keep-or-edit"
    assert about_inputs[2] == about_inputs[1].read_bytes()


def test_removal_cleans_trailing_punctuation(about_inputs):
    original = "Create invoice reports for small teams., Not affiliated with Northwind."
    proc, record_path = describe(about_inputs, original, records=True)
    result = json.loads(proc.stdout)
    assert proc.returncode == 1
    assert result["text"] == original
    assert result["proposed"] == "Create invoice reports for small teams."
    assert "remove-disclaimer" in result["edits"]
    record = json.loads(record_path.read_text(encoding="utf-8"))
    assert record["after"] == result["proposed"]
    assert about_inputs[2] == about_inputs[1].read_bytes()


def test_ordinary_description_is_kept_and_never_appended(about_inputs):
    original = "Create invoice reports for small teams."
    proc, record_path = describe(about_inputs, original, records=True)
    result = json.loads(proc.stdout)
    assert proc.returncode == 0
    assert result["action"] == "keep"
    assert result["text"] == original
    assert "proposed" not in result
    assert not record_path.exists()
    assert about_inputs[2] == about_inputs[1].read_bytes()


def test_removal_that_leaves_rule_failure_needs_writer_without_append(about_inputs):
    original = "The invoice tool for small teams; Not affiliated with Northwind."
    proc, record_path = describe(about_inputs, original, records=True)
    result = json.loads(proc.stdout)
    assert proc.returncode == 1
    assert result["action"] == "needs-writer"
    assert result["text"] == original
    assert "proposed" not in result
    assert "D4" in result["failing"]
    assert not record_path.exists()
    assert about_inputs[2] == about_inputs[1].read_bytes()
