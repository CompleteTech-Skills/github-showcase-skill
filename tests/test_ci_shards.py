"""Synthetic checks for deterministic whole-file CI sharding."""
from __future__ import annotations

import json
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "scripts" / "run_ci_tests.py"
SPEC = importlib.util.spec_from_file_location("run_ci_tests", RUNNER)
RUNNER_MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUNNER_MODULE)


def make_suite(root: Path, *, reverse=False, failing=False, missing_receipt=False):
    root.mkdir(parents=True)
    files = {
        "test area/test_alpha.py": "def test_one():\n    assert True\n",
        "test_beta.py": (
            "import pytest\n"
            "@pytest.mark.parametrize('value', [1, 2, 3])\n"
            "def test_many(value):\n"
            f"    assert value {'== 0' if failing else '> 0'}\n"
        ),
        "test_gamma.py": "def test_last():\n    assert True\n",
    }
    (root / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
    for name in reversed(list(files)) if reverse else files:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(files[name], encoding="utf-8")
    if missing_receipt:
        (root / "conftest.py").write_text(
            "import os\n"
            "def pytest_sessionfinish(session, exitstatus):\n"
            "    if not session.config.option.collectonly:\n"
            "        os._exit(0)\n",
            encoding="utf-8",
        )
    (root / "scripts").mkdir()
    shutil.copy2(RUNNER, root / "scripts" / "run_ci_tests.py")


def invoke(root: Path, *args):
    env = dict(os.environ)
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    env.pop("PYTEST_ADDOPTS", None)
    return subprocess.run(
        [sys.executable, str(root / "scripts" / "run_ci_tests.py"), *map(str, args)],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )


def shard_run(root: Path, index: int, count: int):
    report = root / f"report-{index}"
    result = invoke(root, "--report-dir", report, "--shard-index", index, "--shard-count", count)
    return result, report


def test_weighted_partition_keeps_files_whole_and_is_order_stable():
    inventory = {
        "test with spaces.py": ["space::one", "space::two", "space::three"],
        "test_a.py": ["a::one", "a::two"],
        "test_b.py": ["b::one", "b::two"],
        "test_c.py": ["c::one"],
        "test_d.py": ["d::one"],
    }
    reordered = dict(reversed(list(inventory.items())))
    first = RUNNER_MODULE.partition_files(inventory, 3)
    second = RUNNER_MODULE.partition_files(reordered, 3)
    assert [sorted(group) for group in first] == [sorted(group) for group in second]
    assert all(first)
    assigned = [
        RUNNER_MODULE.select_shard(inventory, index, 3)
        for index in range(3)
    ]
    assert sorted(file for files in assigned for file in files) == sorted(inventory)
    assert len({file for files in assigned for file in files}) == len(inventory)
    for shard_files in assigned:
        assert len(shard_files) == len(set(shard_files))


def test_shards_complete_full_inventory_once_with_whole_files_and_spaces(tmp_path):
    root = tmp_path / "synthetic suite"
    make_suite(root)
    full = invoke(root, "--report-dir", root / "full")
    assert full.returncode == 0, full.stdout + full.stderr
    expected = json.loads((root / "full" / "collection.json").read_text(encoding="utf-8"))["collected"]
    expected_ids = [item["nodeid"] for item in expected]
    assert any("test area/test_alpha.py" in item["file"] for item in expected)
    assert any("[" in node for node in expected_ids)

    results = [shard_run(root, index, 3) for index in range(3)]
    for index, (result, report) in enumerate(results):
        assert result.returncode == 0, result.stdout + result.stderr
        summary = json.loads((report / "summary.json").read_text(encoding="utf-8"))
        assert summary["shard"] == {"index": index, "count": 3}
        assert summary["assigned_files"] > 0
        assert summary["total_files"] == 3
        assert summary["assigned_tests"] > 0
        assert summary["total_tests"] == len(expected)
    completed = []
    memberships = []
    for _, report in results:
        summary = json.loads((report / "summary.json").read_text(encoding="utf-8"))
        memberships.append(tuple(sorted(file for row in summary["results"] for file in row["files"])))
        for row in summary["results"]:
            receipt = json.loads((report / f"batch-{row['batch']:02d}.json").read_text(encoding="utf-8"))
            completed.extend(receipt["finished"])
            assert receipt["finished"] == [node["nodeid"] for node in receipt["collected"]]
    assert len(set(memberships)) == 3
    assert sorted(completed) == sorted(expected_ids)


def test_shard_membership_is_independent_of_collection_order(tmp_path):
    roots = [tmp_path / "first", tmp_path / "reversed"]
    for root, reverse in zip(roots, (False, True)):
        make_suite(root, reverse=reverse)
    memberships = []
    for root in roots:
        result, report = shard_run(root, 1, 2)
        assert result.returncode == 0, result.stdout + result.stderr
        summary = json.loads((report / "summary.json").read_text(encoding="utf-8"))
        memberships.append(sorted(file for row in summary["results"] for file in row["files"]))
    assert memberships[0] == memberships[1]


@pytest.mark.parametrize(
    "options",
    [
        ("--shard-index", "0"),
        ("--shard-count", "2"),
        ("--shard-index", "-1", "--shard-count", "2"),
        ("--shard-index", "2", "--shard-count", "2"),
        ("--shard-index", "0", "--shard-count", "0"),
        ("--shard-index", "3", "--shard-count", "4"),
    ],
)
def test_invalid_shard_options_are_rejected(tmp_path, options):
    root = tmp_path / "suite"
    make_suite(root)
    result = invoke(root, *options)
    assert result.returncode != 0


@pytest.mark.parametrize("failure", ["test", "receipt"])
def test_failed_child_or_missing_receipt_fails_shard(tmp_path, failure):
    root = tmp_path / "suite"
    make_suite(root, failing=failure == "test", missing_receipt=failure == "receipt")
    result, _ = shard_run(root, 0, 1)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "FAILED" in result.stdout
