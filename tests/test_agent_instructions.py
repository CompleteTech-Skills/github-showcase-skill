from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / "agents" / "README.md"
OPENAI_YAML = ROOT / "agents" / "openai.yaml"
SKILL_MD = ROOT / "SKILL.md"
MANIFEST = ROOT / "skill-package.json"


def _skill_frontmatter() -> dict:
    text = SKILL_MD.read_text(encoding="utf-8")
    match = re.match(r"\A---\n(.*?)\n---(?:\n|\Z)", text, re.S)
    assert match, "SKILL.md must start with YAML frontmatter"
    data = yaml.safe_load(match.group(1))
    assert isinstance(data, dict)
    return data


def _markdown_link_targets(text: str) -> list[str]:
    text = re.sub(r"(?ms)^([`~]{3,})[^\n]*\n.*?^\1[^\n]*(?:\n|$)", "", text)
    text = re.sub(r"(`+).*?\1", "", text)
    pattern = r'''\[[^\]\n]*\]\([ \t]*(?:<([^>\n]+)>|([^\s()]+))(?:[ \t]+(?:"[^"\n]*"|'[^'\n]*'|\([^\n)]*\)))?[ \t]*\)'''
    return [m.group(1) or m.group(2) for m in re.finditer(pattern, text)]


def test_guide_covers_required_harnesses_and_topics() -> None:
    text = GUIDE.read_text(encoding="utf-8")
    for harness in ("Codex", "Hermes", "OpenClaw", "OpenCode"):
        assert harness in text, f"Missing harness section/mention: {harness}"
    for term in (
        "github-showcase-skill",
        "SKILL.md",
        "openai.yaml",
        "metadata.openclaw",
        "CLAW_HUB_PUBLISHING.md",
        "t3-signoffs.yaml",
        "--allow-t3",
        "scripts/writer.py",
        "no claim of tested runtime compatibility",
    ):
        assert term in text, f"Missing expected guidance term: {term}"


def test_guide_local_links_resolve_inside_repo() -> None:
    text = GUIDE.read_text(encoding="utf-8")
    targets = _markdown_link_targets(text)
    assert targets, "agents/README.md should contain local documentation links"
    root_resolved = ROOT.resolve()
    for target in targets:
        parsed = urlsplit(target)
        if target.startswith("#") or parsed.scheme in ("https", "http", "mailto"):
            continue
        assert not parsed.scheme and not parsed.netloc, f"Unsupported link: {target}"
        resolved = (GUIDE.parent / unquote(parsed.path)).resolve()
        assert resolved.is_relative_to(root_resolved), f"Link escapes repo: {target}"
        assert resolved.is_file(), f"Broken local link in agents/README.md: {target}"


def test_activation_key_agrees_across_guide_yaml_skill_and_manifest() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    skill = _skill_frontmatter()
    openai = yaml.safe_load(OPENAI_YAML.read_text(encoding="utf-8"))
    guide_text = GUIDE.read_text(encoding="utf-8")

    key = manifest["skill_name"]
    assert key == "github-showcase-skill"
    assert skill["name"] == key
    assert skill["metadata"]["openclaw"]["skillKey"] == key
    assert f"${key}" in openai["interface"]["default_prompt"]
    assert f"**`{key}`**" in guide_text
    assert openai["policy"] == {"allow_implicit_invocation": True}


def test_documented_offline_example_runs_without_registry_or_network(tmp_path: Path) -> None:
    guide_text = GUIDE.read_text(encoding="utf-8")
    cmd = "python3 scripts/showcase.py --meta examples/meta/northwind-support-triage-agent.json --no-repo-dir describe"
    assert cmd in guide_text, "Expected offline synthetic example command missing from agents/README.md"

    env = os.environ.copy()
    env["SHOWCASE_ESTATE_ROOT"] = str(tmp_path / "missing-estate")
    env["SHOWCASE_STATE_DIR"] = str(tmp_path / "state")
    env.pop("SHOWCASE_T3_SIGNOFF_FILE", None)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/showcase.py",
            "--meta",
            "examples/meta/northwind-support-triage-agent.json",
            "--no-repo-dir",
            "describe",
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert result.returncode == 0, f"stderr: {result.stderr}\nstdout: {result.stdout}"
    payload = json.loads(result.stdout)
    assert payload["command"] == "describe"
    assert payload["result"] == "pass"
    assert payload["action"] == "keep"
    assert payload["owner"] == "Northwind-Trading-Co"
