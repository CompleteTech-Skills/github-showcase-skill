"""Portable Bash tests for examples/render_examples.sh using an isolated miniature checkout."""
import json
import os
import stat
import subprocess
from pathlib import Path

import pytest

from conftest import ROOT, find_bash

pytestmark = pytest.mark.requires_bash

SCRIPT_SOURCE = ROOT / "examples" / "render_examples.sh"
OWNED_CONTACT_SHEETS = (
    "contact-sheet-banners.on-github-dark.png",
    "contact-sheet-banners.on-github-light.png",
    "contact-sheet-cards.on-github-dark.png",
    "contact-sheet-cards.on-github-light.png",
    "contact-sheet-profile.on-github-dark.png",
    "contact-sheet-profile.on-github-light.png",
)


def _bash():
    bash = find_bash()
    if bash is None:
        pytest.skip("requires_bash: install Git for Windows (Windows) or bash (POSIX) to run shell tests")
    return bash


def _make_executable(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


def _make_checkout(base: Path) -> Path:
    checkout = base / "skill"
    (checkout / "examples" / "repos" / "northwind-support-triage-agent").mkdir(parents=True)
    (checkout / "examples" / "repos" / "northwind-support-triage-agent" / "README.md").write_text(
        "# Original\n", encoding="utf-8"
    )
    (checkout / "assets" / "examples").mkdir(parents=True)
    (checkout / "docs" / "images").mkdir(parents=True)
    (checkout / "scripts").mkdir(parents=True)
    (checkout / "scripts" / "showcase.py").write_text("# stub target\n", encoding="utf-8")
    target_script = checkout / "examples" / "render_examples.sh"
    target_script.write_bytes(SCRIPT_SOURCE.read_bytes())
    target_script.chmod(target_script.stat().st_mode | stat.S_IXUSR)
    return checkout


def _make_python_stub(base: Path, log_path: Path, *, has_resvg: bool = True, fail_scaffold: bool = False) -> Path:
    stub = base / "python with spaces" / "py-stub"
    # Use a small Bash wrapper so it works identically on POSIX and Git Bash without requiring
    # a specific interpreter path on the shebang line.
    resvg_rc = 0 if has_resvg else 1
    scaffold_rc = 42 if fail_scaffold else 0
    _make_executable(
        stub,
        f"""#!/usr/bin/env bash
set -euo pipefail
LOG={json.dumps(log_path.as_posix())}
printf '%s\\0' "$@" >> "$LOG"
printf '\\n--END--\\n' >> "$LOG"

if [ "${{1:-}}" = "-c" ] && [ "${{2:-}}" = "import resvg_py" ]; then
  exit {resvg_rc}
fi

args=("$@")
for ((i = 0; i < ${{#args[@]}}; i++)); do
  if [ "${{args[$i]}}" = "--repo-dir" ] && (( i + 1 < ${{#args[@]}} )); then
    repo_dir="${{args[$((i + 1))]}}"
  fi
  if [ "${{args[$i]}}" = "readme" ]; then
    if [ {scaffold_rc} -ne 0 ]; then
      exit {scaffold_rc}
    fi
    printf '# Scaffolded README\\n' > "$repo_dir/README.md"
  fi
  if [ "${{args[$i]}}" = "footer" ]; then
    printf '<footer>ok</footer>\\n'
  fi
  if [ "${{args[$i]}}" = "contact-sheet" ]; then
    for ((j = 0; j < ${{#args[@]}}; j++)); do
      if [ "${{args[$j]}}" = "--out" ] && (( j + 1 < ${{#args[@]}} )); then
        out="${{args[$((j + 1))]}}"
        stem="${{out%.png}}"
        printf 'dark' > "${{stem}}.on-github-dark.png"
        printf 'light' > "${{stem}}.on-github-light.png"
      fi
    done
  fi
done
exit 0
""",
    )
    return stub


def _read_calls(log_path: Path) -> list[list[str]]:
    if not log_path.exists():
        return []
    raw = log_path.read_bytes().split(b"\n--END--\n")
    calls = []
    for chunk in raw:
        if not chunk:
            continue
        calls.append([part.decode("utf-8") for part in chunk.split(b"\0") if part])
    return calls


def _run_script(checkout: Path, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [_bash(), (checkout / "examples" / "render_examples.sh").as_posix()],
        cwd=checkout,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def _base_env(tmpdir: Path, python_stub: Path) -> dict[str, str]:
    tmpdir.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["PYTHON"] = python_stub.as_posix()
    env["TMPDIR"] = tmpdir.as_posix()
    return env


def test_successful_render_routes_through_showcase_and_preserves_unrelated_files(tmp_path):
    checkout = _make_checkout(tmp_path)
    out = checkout / "assets" / "examples"
    for name in OWNED_CONTACT_SHEETS:
        (out / name).write_text("stale", encoding="utf-8")
    unrelated = {
        "contact-sheet-custom.png": "custom contact sheet",
        "custom.on-github-dark.png": "custom proofing image",
        "notes.txt": "user notes",
    }
    for name, text in unrelated.items():
        (out / name).write_text(text, encoding="utf-8")

    tmpdir = tmp_path / "scratch"
    log_path = tmp_path / "calls.log"
    stub = _make_python_stub(tmp_path, log_path, has_resvg=True)

    result = _run_script(checkout, _base_env(tmpdir, stub))
    assert result.returncode == 0, result.stdout + result.stderr

    calls = _read_calls(log_path)
    resvg_checks = [c for c in calls if c == ["-c", "import resvg_py"]]
    assert len(resvg_checks) == 1

    showcase_calls = [c for c in calls if c != ["-c", "import resvg_py"]]
    assert len(showcase_calls) == 26
    assert all(c[0] == "scripts/showcase.py" for c in showcase_calls)
    assert any("account-chart" in c and "render" in c for c in showcase_calls)
    assert any("contact-sheet-profile.png" in a for c in showcase_calls for a in c)
    assert any("docs/images/banner.png" in a for c in showcase_calls for a in c)
    assert any("docs/images/card.svg" in a for c in showcase_calls for a in c)

    assert (out / "readme-example.md").read_text(encoding="utf-8") == "# Scaffolded README\n"
    assert (out / "footer-example.md").read_text(encoding="utf-8") == "<footer>ok</footer>\n"
    for name in OWNED_CONTACT_SHEETS:
        assert (out / name).read_text(encoding="utf-8") in ("dark", "light")
    for name, text in unrelated.items():
        assert (out / name).read_text(encoding="utf-8") == text
    assert list(tmpdir.iterdir()) == []


def test_optional_resvg_absent_skips_profile_sheet_and_clears_owned_stale_files(tmp_path):
    checkout = _make_checkout(tmp_path)
    out = checkout / "assets" / "examples"
    for name in OWNED_CONTACT_SHEETS:
        (out / name).write_text("stale", encoding="utf-8")
    (out / "contact-sheet-other.png").write_text("keep", encoding="utf-8")

    tmpdir = tmp_path / "scratch"
    log_path = tmp_path / "calls.log"
    stub = _make_python_stub(tmp_path, log_path, has_resvg=False)

    result = _run_script(checkout, _base_env(tmpdir, stub))
    assert result.returncode == 0, result.stdout + result.stderr
    assert "resvg_py not installed" in result.stderr

    calls = _read_calls(log_path)
    assert not any("contact-sheet-profile.png" in a for c in calls for a in c)
    assert not (out / "contact-sheet-profile.on-github-dark.png").exists()
    assert not (out / "contact-sheet-profile.on-github-light.png").exists()
    assert (out / "contact-sheet-other.png").read_text(encoding="utf-8") == "keep"
    assert list(tmpdir.iterdir()) == []


def test_scaffold_failure_cleans_up_scratch_directory(tmp_path):
    checkout = _make_checkout(tmp_path)
    out = checkout / "assets" / "examples"
    (out / "notes.txt").write_text("keep", encoding="utf-8")

    tmpdir = tmp_path / "scratch"
    log_path = tmp_path / "calls.log"
    stub = _make_python_stub(tmp_path, log_path, fail_scaffold=True)

    result = _run_script(checkout, _base_env(tmpdir, stub))
    assert result.returncode == 42
    assert list(tmpdir.iterdir()) == []
    assert not (out / "readme-example.md").exists()
    assert (out / "notes.txt").read_text(encoding="utf-8") == "keep"


def test_scratch_creation_failure_exits_without_scaffold_or_cleanup(tmp_path):
    checkout = _make_checkout(tmp_path)
    out = checkout / "assets" / "examples"
    (out / "notes.txt").write_text("keep", encoding="utf-8")

    tmpdir = tmp_path / "scratch"
    log_path = tmp_path / "calls.log"
    stub = _make_python_stub(tmp_path, log_path)
    sentinel = tmpdir / "keep-existing"
    tmpdir.mkdir(parents=True, exist_ok=True)
    sentinel.write_text("do not touch", encoding="utf-8")

    fake_bin = tmp_path / "fake-bin"
    _make_executable(fake_bin / "mktemp", "#!/usr/bin/env bash\nexit 1\n")
    env = _base_env(tmpdir, stub)
    env["PATH"] = f"{fake_bin.as_posix()}{os.pathsep}{env['PATH']}"

    result = _run_script(checkout, env)
    assert result.returncode != 0
    calls = _read_calls(log_path)
    assert not any("readme" in c for c in calls)
    assert sentinel.read_text(encoding="utf-8") == "do not touch"
    assert (out / "notes.txt").read_text(encoding="utf-8") == "keep"


@pytest.mark.parametrize("link_rel", ("assets/examples", "assets", "docs/images"))
def test_refuses_redirected_output_directory(tmp_path, link_rel):
    checkout = _make_checkout(tmp_path)
    external = tmp_path / "external"
    external.mkdir()
    (external / "contact-sheet-banners.on-github-dark.png").write_text("external", encoding="utf-8")
    (external / "keep.txt").write_text("untouched", encoding="utf-8")

    link_path = checkout / link_rel
    if link_path.is_dir():
        for child in list(link_path.rglob("*"))[::-1]:
            if child.is_file():
                child.unlink()
            else:
                child.rmdir()
        link_path.rmdir()
    try:
        link_path.symlink_to(external, target_is_directory=True)
    except OSError as exc:
        pytest.skip(f"symlink creation unavailable: {exc}")

    tmpdir = tmp_path / "scratch"
    log_path = tmp_path / "calls.log"
    stub = _make_python_stub(tmp_path, log_path)

    result = _run_script(checkout, _base_env(tmpdir, stub))
    assert result.returncode != 0
    assert "refusing redirected output directory" in result.stderr
    assert _read_calls(log_path) == []
    assert (external / "contact-sheet-banners.on-github-dark.png").read_text(encoding="utf-8") == "external"
    assert (external / "keep.txt").read_text(encoding="utf-8") == "untouched"
