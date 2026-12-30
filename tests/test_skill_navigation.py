"""Navigation, byte-budget, link integrity, and command-coverage checks for SKILL.md and its references."""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]
MAX_SKILL_BYTES = 20_000
DOCS = ("SKILL.md", "references/showcase-commands.md", "references/showcase-workflow.md")
LINK_RE = re.compile(r'''\[[^\]\n]*\]\([ \t]*(?:<([^>\n]+)>|([^\s()]+))(?:[ \t]+(?:"[^"\n]*"|'[^'\n]*'|\([^\n)]*\)))?[ \t]*\)''')


def _load_validate_quality():
    spec = importlib.util.spec_from_file_location("validate_quality_nav", ROOT / "scripts" / "validate_quality.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def _markdown_targets(text: str) -> list[str]:
    text = re.sub(r"(?ms)^([`~]{3,})[^\n]*\n.*?^\1[^\n]*(?:\n|$)", "", text)
    text = re.sub(r"(`+).*?\1", "", text)
    return [m.group(1) or m.group(2) for m in LINK_RE.finditer(text)]


def test_skill_byte_budget():
    raw = (ROOT / "SKILL.md").read_bytes()
    assert len(raw) < MAX_SKILL_BYTES, f"SKILL.md is {len(raw)} UTF-8 bytes (limit < {MAX_SKILL_BYTES})"


def test_skill_links_split_references():
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    targets = set(_markdown_targets(skill))
    assert "references/showcase-commands.md" in targets
    assert "references/showcase-workflow.md" in targets


@pytest.mark.parametrize("doc_rel", DOCS)
def test_local_relative_links_resolve(doc_rel: str):
    doc = ROOT / doc_rel
    assert doc.is_file(), f"missing {doc_rel}"
    root_resolved = ROOT.resolve()
    broken = []
    for raw_target in _markdown_targets(doc.read_text(encoding="utf-8")):
        parsed = urlsplit(raw_target)
        if raw_target.startswith("#") or parsed.scheme in ("http", "https", "mailto"):
            continue
        assert not parsed.scheme and not parsed.netloc, f"{doc_rel}: unsupported link {raw_target}"
        target = (doc.parent / unquote(parsed.path)).resolve()
        try:
            target.relative_to(root_resolved)
        except ValueError:
            broken.append(f"{raw_target} (escapes repo root)")
            continue
        if not target.exists():
            broken.append(raw_target)
    assert not broken, f"{doc_rel} has broken local links: {broken}"


def test_command_reference_covers_all_commands_and_groups():
    vq = _load_validate_quality()
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    ref = skill[skill.index("## Command Reference"):]
    synopsis = next(ln for ln in ref.splitlines() if ln.startswith("python3 <skill-dir>/scripts/showcase.py"))
    assert "[--allow-t3] [--t3-signoff-file PATH] [--version] <command> [options]" in synopsis
    for sub in vq.SUBCOMMANDS:
        assert re.search(rf"^{re.escape(sub)}\b", ref, re.M), f"SKILL.md Command Reference missing {sub}"
    for group, actions in vq.GROUP_ACTIONS.items():
        for action in actions:
            assert re.search(rf"^{group} [^\n]*\b{re.escape(action)}\b", ref, re.M), (
                f"SKILL.md Command Reference missing {group} {action}"
            )
    assert "\nsocial-preview " not in ref
    assert "content social" in ref


def test_contracts_and_exceptions_preserved():
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    assert "group?" in skill and "labels:OWNER/REPO" in skill
    adopt_row = next(ln for ln in skill.splitlines() if ln.startswith("| `adopt`"))
    assert "archived" in adopt_row and "pending" in adopt_row
    assert "Shipped resources" in skill and "Generated outputs" in skill and "External writer paths" in skill
    assert "config --write-lock" in skill and "brand.lock.json" in skill and "#215" in skill

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "`SKILL.md` documents every option" not in readme
    assert "references/showcase-commands.md" in readme

    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    unreleased = changelog[changelog.index("## Unreleased"):changelog.index("\n## ", 10)]
    assert "behaviour change for every T3 run" not in unreleased
