"""Privacy and process-environment regression checks for the full-run prompt example."""
from __future__ import annotations

import os
import re
from pathlib import Path

from conftest import ROOT

DOC = ROOT / "references" / "full-run-prompt.md"
ESSENTIALS = {"PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT", "TEMP", "TMP", "TMPDIR"}


def _example() -> str:
    text = DOC.read_text(encoding="utf-8")
    match = re.search(r"```python\n(.*?)```", text, re.S)
    assert match, "copy-ready Python environment example is missing"
    code = match.group(1)
    assert "ENV =" in code and "SELECTED_ESTATE" in code
    return code


def _run_example(tmp_path: Path, monkeypatch, *, brand: str = "", estate: str = ""):
    skill = tmp_path / "skill"
    (skill / "references").mkdir(parents=True)
    (skill / "references" / "brand.yaml").write_text("synthetic: true\n", encoding="utf-8")
    workspace = tmp_path / "scratch"
    workspace.mkdir()
    values = {
        "PATH": "/synthetic/bin",
        "SYSTEMROOT": "C:/synthetic/windows",
        "WINDIR": "C:/synthetic/windows",
        "COMSPEC": "C:/synthetic/windows/cmd.exe",
        "PATHEXT": ".EXE;.BAT",
        "TEMP": "/synthetic/tmp",
        "TMP": "/synthetic/tmp",
        "TMPDIR": "/synthetic/tmp",
        "SHOWCASE_ESTATE_ROOT": "/sentinel/inherited-estate",
        "SHOWCASE_T3_SIGNOFF_FILE": "/sentinel/inherited-consent.yaml",
        "SHOWCASE_ALLOW_T3": "sentinel-consent",
        "UNRELATED_SENTINEL": "must-not-inherit",
        "HOME": "/sentinel/private-home",
        "PYTHONPATH": "/sentinel/private-pythonpath",
    }
    with monkeypatch.context() as patcher:
        patcher.setattr(os, "environ", values.copy())
        code = _example()
        code = code.split("# Invocation example only", 1)[0]
        code = code.replace('r"<PY>"', repr("/synthetic/venv/bin/python"))
        code = code.replace('r"<SKILL_DIR>"', repr(str(skill)))
        code = code.replace('r"<SCRATCH_DIR>"', repr(str(workspace)))
        code = code.replace('r"<BRAND_CONFIG>"', repr(brand))
        code = code.replace('r"<ESTATE_ROOT>"', repr(estate))
        namespace = {"OWNER": "synthetic-owner", "REPO": "synthetic-repo"}
        exec(compile(code, str(DOC), "exec"), namespace)
        return namespace, values


def test_environment_selects_explicit_estate_and_filters_inherited_values(tmp_path, monkeypatch):
    estate = tmp_path / "chosen-estate"
    (estate / "registry").mkdir(parents=True)
    (estate / "registry" / "estate.yaml").write_text("synthetic: true\n", encoding="utf-8")
    ns, source = _run_example(tmp_path, monkeypatch, estate=str(estate))

    assert Path(ns["SELECTED_ESTATE"]) == estate.resolve()
    assert ns["ENV"]["SHOWCASE_ESTATE_ROOT"] == str(estate.resolve())
    assert set(ns["ENV"]) <= ESSENTIALS | {"SHOWCASE_ESTATE_ROOT"}
    assert ns["ENV"].get("PATH") == source["PATH"]
    if os.name == "nt":
        assert ns["ENV"].get("SYSTEMROOT") == source["SYSTEMROOT"]
    else:
        assert ns["ENV"].get("TMPDIR") == source["TMPDIR"]
    for key in ("SHOWCASE_T3_SIGNOFF_FILE", "SHOWCASE_ALLOW_T3", "UNRELATED_SENTINEL", "HOME", "PYTHONPATH"):
        assert key not in ns["ENV"]


def test_empty_estate_uses_isolated_decisions_directory(tmp_path, monkeypatch):
    ns, _ = _run_example(tmp_path, monkeypatch)
    selected = Path(ns["SELECTED_ESTATE"])

    assert selected.parent == (tmp_path / "scratch").resolve()
    assert selected.name.startswith("no-estate-")
    assert set(selected.iterdir()) == {selected / "decisions"}
    assert (selected / "decisions").is_dir()
    assert ns["ENV"]["SHOWCASE_ESTATE_ROOT"] == str(selected)
    assert set(ns["ENV"]) <= ESSENTIALS | {"SHOWCASE_ESTATE_ROOT"}


def test_prompt_privacy_guidance_sits_with_public_facts_rule():
    text = DOC.read_text(encoding="utf-8")
    public_rule = text.index("Only public facts may leave the machine.")
    privacy = text[public_rule: text.index("6. Keep a scratch ledger", public_rule)]
    assert "raw generation events" in privacy.lower()
    assert "session identifier" in privacy.lower() or "session id" in privacy.lower()
    assert "private scratch" in privacy.lower()
    assert "relative asset name" in privacy.lower()
    assert "local reference" in privacy.lower()

