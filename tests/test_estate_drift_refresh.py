"""Offline CLI tests for `doctor --estate` template drift, diagnostics, and proposal refreshes.

Uses only temporary synthetic Northwind Trading Co. fixtures; no network or live GitHub calls.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from conftest import ROOT

WORKFLOW_REL = ".github/workflows/showcase.yml"
POLICY_REL = ".github/showcase/LICENSE-POLICY.md"
EDITORCONFIG_REL = ".editorconfig"
GITATTRIBUTES_REL = ".gitattributes"

WORKFLOW_TEXT = "name: Showcase\non: workflow_dispatch\n"
POLICY_TEXT = "# License Policy\n\nKeep license metadata current.\n"
EDITORCONFIG_TEXT = "root = true\n\n[*]\nend_of_line = lf\n"
GITATTRIBUTES_TEXT = "* text=auto eol=lf\n"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _snapshot_tree(root: Path) -> dict[str, bytes]:
    return {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def _run_estate_cli(estate_root: Path, *args: object) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, SHOWCASE_ESTATE_ROOT=str(estate_root))
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "showcase.py"), "doctor", "--estate", *map(str, args)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )


def _write_registry(path: Path, final_repos: list[str]) -> None:
    data = {
        "version": "synthetic",
        "orgs": {
            "Northwind-Trading-Co": {
                "tier": "T1",
                "final_repos": final_repos,
            }
        },
    }
    _write(path, yaml.safe_dump(data, sort_keys=False))


def _write_meta(meta_dir: Path, repo: str, *, description: str = "Synthetic Northwind repository.") -> None:
    data = {
        "owner": "Northwind-Trading-Co",
        "repo": repo,
        "visibility": "public",
        "default_branch": "main",
        "description": description,
        "files": ["README.md"],
    }
    _write(meta_dir / f"Northwind-Trading-Co__{repo}.json", json.dumps(data))


def _build_fixture(tmp_path: Path) -> dict[str, Path]:
    estate_root = tmp_path / "estate"
    registry = estate_root / "registry" / "estate.yaml"
    meta_dir = tmp_path / "meta"
    template_dir = tmp_path / "template"
    checkouts_dir = tmp_path / "checkouts"
    proposals_file = tmp_path / "NEW_PROPOSALS.yaml"

    _write_registry(registry, ["support-triage-agent", "order-ledger", "inventory-sync"])
    for repo in ("support-triage-agent", "order-ledger", "inventory-sync", "receipt-parser"):
        _write_meta(meta_dir, repo)

    # Template intentionally omits POLICY_REL on the first run to exercise template diagnostics.
    _write(template_dir / WORKFLOW_REL, WORKFLOW_TEXT)
    _write(template_dir / EDITORCONFIG_REL, EDITORCONFIG_TEXT)
    _write(template_dir / GITATTRIBUTES_REL, GITATTRIBUTES_TEXT)

    # 1. Clean managed checkout: all present template files match byte-for-byte.
    clean_co = checkouts_dir / "Northwind-Trading-Co__support-triage-agent"
    _write(clean_co / WORKFLOW_REL, WORKFLOW_TEXT)
    _write(clean_co / EDITORCONFIG_REL, EDITORCONFIG_TEXT)
    _write(clean_co / GITATTRIBUTES_REL, GITATTRIBUTES_TEXT)

    # 2. Managed checkout with multiple drift findings in a single repository.
    order_co = checkouts_dir / "Northwind-Trading-Co__order-ledger"
    _write(order_co / WORKFLOW_REL, "name: Showcase (outdated)\n")
    _write(order_co / GITATTRIBUTES_REL, "* text=auto\n")
    # EDITORCONFIG_REL intentionally missing.

    # 3. Second managed checkout with one differing file (sorts before order-ledger in bump).
    inv_co = checkouts_dir / "Northwind-Trading-Co__inventory-sync"
    _write(inv_co / WORKFLOW_REL, WORKFLOW_TEXT)
    _write(inv_co / EDITORCONFIG_REL, "root = true\n")
    _write(inv_co / GITATTRIBUTES_REL, GITATTRIBUTES_TEXT)

    # 4. Checkout without the Showcase workflow: ignored by template drift checks.
    unmanaged_co = checkouts_dir / "Northwind-Trading-Co__unmanaged-repo"
    _write(unmanaged_co / EDITORCONFIG_REL, "indent_size = 2\n")
    _write(unmanaged_co / "README.md", "# Unmanaged\n")

    unrelated = {
        "proposals": [
            {"id": "manual-1", "kind": "keep", "repo": "support-triage-agent", "source": "human"},
            {"id": "other-2", "kind": "archive", "repo": "legacy-tool", "source": "audit"},
        ]
    }
    _write(proposals_file, yaml.safe_dump(unrelated, sort_keys=False))

    return {
        "estate_root": estate_root,
        "registry": registry,
        "meta_dir": meta_dir,
        "template_dir": template_dir,
        "checkouts_dir": checkouts_dir,
        "proposals_file": proposals_file,
    }


def test_doctor_estate_drift_diagnostics_and_clean_refresh(tmp_path: Path) -> None:
    fx = _build_fixture(tmp_path)
    unrelated_before = yaml.safe_load(fx["proposals_file"].read_text(encoding="utf-8"))["proposals"]

    template_before = _snapshot_tree(fx["template_dir"])
    checkouts_before = _snapshot_tree(fx["checkouts_dir"])

    first = _run_estate_cli(
        fx["estate_root"],
        "--registry", fx["registry"],
        "--meta-dir", fx["meta_dir"],
        "--template-dir", fx["template_dir"],
        "--checkouts", fx["checkouts_dir"],
        "--out", fx["proposals_file"],
    )
    assert first.returncode == 0, first.stdout + first.stderr
    payload = json.loads(first.stdout)

    assert payload["command"] == "doctor"
    assert payload["action"] == "estate"
    assert payload["result"] == "proposals"
    assert payload["unregistered"] == ["Northwind-Trading-Co/receipt-parser"]
    assert payload["logs"] == [f"template-missing:{POLICY_REL}"]

    expected_drift = [
        {"repo": "Northwind-Trading-Co/inventory-sync", "file": EDITORCONFIG_REL, "status": "differs"},
        {"repo": "Northwind-Trading-Co/order-ledger", "file": WORKFLOW_REL, "status": "differs"},
        {"repo": "Northwind-Trading-Co/order-ledger", "file": EDITORCONFIG_REL, "status": "missing"},
        {"repo": "Northwind-Trading-Co/order-ledger", "file": GITATTRIBUTES_REL, "status": "differs"},
    ]
    assert payload["drift"] == expected_drift
    assert payload["bump"] == [
        "Northwind-Trading-Co/inventory-sync",
        "Northwind-Trading-Co/order-ledger",
    ]

    assert len(payload["proposals"]) == 1
    assert payload["proposals"][0]["repo"] == "receipt-parser"
    assert payload["proposals"][0]["source"] == "showcase.py doctor --estate"

    saved_first = yaml.safe_load(fx["proposals_file"].read_text(encoding="utf-8"))["proposals"]
    assert saved_first[:2] == unrelated_before
    assert saved_first[2:] == payload["proposals"]

    # Command must be strictly read-only toward template and checkout directories.
    assert _snapshot_tree(fx["template_dir"]) == template_before
    assert _snapshot_tree(fx["checkouts_dir"]) == checkouts_before

    # Repair drifted copies, restore the missing template source, and register the outstanding repo.
    _write(fx["template_dir"] / POLICY_REL, POLICY_TEXT)
    for managed in ("support-triage-agent", "order-ledger", "inventory-sync"):
        co = fx["checkouts_dir"] / f"Northwind-Trading-Co__{managed}"
        _write(co / WORKFLOW_REL, WORKFLOW_TEXT)
        _write(co / POLICY_REL, POLICY_TEXT)
        _write(co / EDITORCONFIG_REL, EDITORCONFIG_TEXT)
        _write(co / GITATTRIBUTES_REL, GITATTRIBUTES_TEXT)
    _write_registry(
        fx["registry"],
        ["support-triage-agent", "order-ledger", "inventory-sync", "receipt-parser"],
    )

    repaired_template = _snapshot_tree(fx["template_dir"])
    repaired_checkouts = _snapshot_tree(fx["checkouts_dir"])

    second = _run_estate_cli(
        fx["estate_root"],
        "--registry", fx["registry"],
        "--meta-dir", fx["meta_dir"],
        "--template-dir", fx["template_dir"],
        "--checkouts", fx["checkouts_dir"],
        "--out", fx["proposals_file"],
    )
    assert second.returncode == 0, second.stdout + second.stderr
    clean = json.loads(second.stdout)

    assert clean["result"] == "clean"
    assert clean["unregistered"] == []
    assert clean["proposals"] == []
    assert clean["drift"] == []
    assert clean["bump"] == []
    assert clean["logs"] == []

    saved_second = yaml.safe_load(fx["proposals_file"].read_text(encoding="utf-8"))["proposals"]
    assert saved_second == unrelated_before

    assert _snapshot_tree(fx["template_dir"]) == repaired_template
    assert _snapshot_tree(fx["checkouts_dir"]) == repaired_checkouts


@pytest.mark.parametrize("only_flag", ["--template-dir", "--checkouts"])
def test_doctor_estate_refuses_incomplete_drift_flags_without_modifying_proposals(
    tmp_path: Path, only_flag: str
) -> None:
    fx = _build_fixture(tmp_path)
    seeded = {
        "proposals": [
            {"id": "manual-keep", "kind": "keep", "repo": "support-triage-agent", "source": "human"},
            {
                "id": "intake-001",
                "kind": "keep",
                "repo": "receipt-parser",
                "source": "showcase.py doctor --estate",
            },
        ]
    }
    _write(fx["proposals_file"], yaml.safe_dump(seeded, sort_keys=False))

    proposals_before = fx["proposals_file"].read_bytes()
    template_before = _snapshot_tree(fx["template_dir"])
    checkouts_before = _snapshot_tree(fx["checkouts_dir"])

    target = fx["template_dir"] if only_flag == "--template-dir" else fx["checkouts_dir"]
    proc = _run_estate_cli(
        fx["estate_root"],
        "--registry", fx["registry"],
        "--meta-dir", fx["meta_dir"],
        only_flag, target,
        "--out", fx["proposals_file"],
    )
    assert proc.returncode == 2
    combined = proc.stdout + proc.stderr
    assert "--template-dir" in combined and "--checkouts" in combined

    assert fx["proposals_file"].read_bytes() == proposals_before
    assert _snapshot_tree(fx["template_dir"]) == template_before
    assert _snapshot_tree(fx["checkouts_dir"]) == checkouts_before
