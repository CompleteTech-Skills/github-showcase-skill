"""Behavioral tests for action_commit.sh's protected-branch PR fallback (explicit lease, no unconditional force)."""
import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

from conftest import ROOT, run_bash

pytestmark = pytest.mark.requires_bash

SCRIPT = ROOT / "scripts" / "action_commit.sh"
BASE_ENV = {
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@e",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@e",
}


def _env(extra=None):
    env = dict(os.environ)
    env.update(BASE_ENV)
    if extra:
        env.update(extra)
    return env


def _git(repo, *args, check=True, env=None):
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=check,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=_env(env),
    )


def _write_executable(path: Path, content: str) -> Path:
    path.write_text(content, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


def _make_fake_gh(bin_dir: Path, log_path: Path, open_prs: str = "0", create_exit: int = 0) -> None:
    _write_executable(
        bin_dir / "gh",
        f"""#!/usr/bin/env bash
set -euo pipefail
printf '%s\\n' "$*" >> {str(log_path)!r}
if [ "${{1:-}}" = "pr" ] && [ "${{2:-}}" = "list" ]; then
  echo {open_prs!r}
  exit 0
fi
if [ "${{1:-}}" = "pr" ] && [ "${{2:-}}" = "create" ]; then
  exit {create_exit}
fi
echo "unexpected gh invocation: $*" >&2
exit 99
""",
    )


def _make_git_wrapper(bin_dir: Path, log_path: Path, hook_snippet: str = "") -> None:
    real_git = shutil.which("git")
    assert real_git is not None
    _write_executable(
        bin_dir / "git",
        f"""#!/usr/bin/env bash
set -euo pipefail
REAL_GIT={real_git!r}
cmd="${{1:-}}"
if [ "$cmd" = "ls-remote" ] || [ "$cmd" = "push" ]; then
  printf '%s\\n' "$*" >> {str(log_path)!r}
fi
{hook_snippet}
exec "$REAL_GIT" "$@"
""",
    )


def _setup_repo_and_remote(tmp_path: Path, protect_main: bool = True):
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--bare", "-q", "-b", "main", str(remote)], check=True, env=_env())

    seed = tmp_path / "seed"
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True, env=_env())
    (seed / "README.md").write_text("# Demo\n", encoding="utf-8")
    _git(seed, "add", "README.md")
    _git(seed, "commit", "-q", "-m", "initial")
    _git(seed, "remote", "add", "origin", str(remote))
    _git(seed, "push", "-q", "origin", "main")
    if protect_main:
        _write_executable(
            remote / "hooks" / "pre-receive",
            """#!/usr/bin/env bash
while read -r old new ref; do
  if [ "$ref" = "refs/heads/main" ]; then
    echo "protected branch main rejected" >&2
    exit 1
  fi
done
""",
        )

    # Fresh checkout with no remote-tracking ref for showcase/regenerate.
    work = tmp_path / "work"
    subprocess.run(["git", "clone", "-q", "--branch", "main", str(remote), str(work)], check=True, env=_env())
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    return remote, work, bin_dir


def _run_action(work: Path, bin_dir: Path, mode: str = "pr", extra_env=None):
    env = _env({"PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"})
    if extra_env:
        env.update(extra_env)
    return run_bash(SCRIPT.read_text(encoding="utf-8"), "docs: regenerate [skip ci]", mode, cwd=work, env=env)


def _remote_ref(remote: Path, ref: str) -> str:
    p = _git(remote, "rev-parse", "--verify", "--quiet", ref, check=False)
    return p.stdout.strip() if p.returncode == 0 else ""


def _commit_on_remote_bot(tmp_path: Path, remote: Path, marker: str) -> str:
    other = tmp_path / f"other-{marker}"
    subprocess.run(["git", "clone", "-q", "--branch", "main", str(remote), str(other)], check=True, env=_env())
    (other / "README.md").write_text(f"# Concurrent {marker}\n", encoding="utf-8")
    _git(other, "add", "README.md")
    _git(other, "commit", "-q", "-m", f"concurrent {marker}")
    _git(other, "push", "-q", "--force", "origin", "HEAD:refs/heads/showcase/regenerate")
    return _remote_ref(remote, "refs/heads/showcase/regenerate")


def test_pr_fallback_creates_bot_branch_when_absent_without_tracking_ref(tmp_path):
    remote, work, bin_dir = _setup_repo_and_remote(tmp_path, protect_main=True)
    gh_log = tmp_path / "gh.log"
    git_log = tmp_path / "git.log"
    _make_fake_gh(bin_dir, gh_log, open_prs="0", create_exit=0)
    _make_git_wrapper(bin_dir, git_log)
    assert _remote_ref(remote, "refs/heads/showcase/regenerate") == ""
    assert _git(work, "show-ref", "--verify", "refs/remotes/origin/showcase/regenerate", check=False).returncode != 0

    (work / "README.md").write_text("# Updated\n", encoding="utf-8")
    res = _run_action(work, bin_dir, mode="pr")
    assert res.returncode == 0, res.stdout + res.stderr
    local_commit = _git(work, "rev-parse", "HEAD").stdout.strip()
    assert _remote_ref(remote, "refs/heads/showcase/regenerate") == local_commit
    assert _remote_ref(remote, "refs/heads/main") != local_commit

    git_calls = git_log.read_text(encoding="utf-8").splitlines()
    assert any(c.startswith("ls-remote ") and "refs/heads/showcase/regenerate" in c for c in git_calls)
    bot_pushes = [c for c in git_calls if c.startswith("push ") and "refs/heads/showcase/regenerate" in c]
    assert len(bot_pushes) == 1
    assert "--force-with-lease=refs/heads/showcase/regenerate:" in bot_pushes[0]
    assert " --force " not in f" {bot_pushes[0]} "

    gh_calls = gh_log.read_text(encoding="utf-8").splitlines()
    assert len(gh_calls) == 2
    assert gh_calls[0].startswith("pr list ") and gh_calls[1].startswith("pr create ")


def test_pr_fallback_updates_existing_bot_branch_and_detects_open_pr(tmp_path):
    remote, work, bin_dir = _setup_repo_and_remote(tmp_path, protect_main=True)
    old_tip = _commit_on_remote_bot(tmp_path, remote, "old")
    assert _git(work, "show-ref", "--verify", "refs/remotes/origin/showcase/regenerate", check=False).returncode != 0

    gh_log = tmp_path / "gh.log"
    git_log = tmp_path / "git.log"
    _make_fake_gh(bin_dir, gh_log, open_prs="1", create_exit=0)
    _make_git_wrapper(bin_dir, git_log)

    (work / "README.md").write_text("# Regenerated\n", encoding="utf-8")
    res = _run_action(work, bin_dir, mode="pr")
    assert res.returncode == 0, res.stdout + res.stderr
    assert "pull request already open" in res.stdout
    local_commit = _git(work, "rev-parse", "HEAD").stdout.strip()
    assert _remote_ref(remote, "refs/heads/showcase/regenerate") == local_commit
    assert local_commit != old_tip

    bot_pushes = [c for c in git_log.read_text(encoding="utf-8").splitlines()
                  if c.startswith("push ") and "refs/heads/showcase/regenerate" in c]
    assert len(bot_pushes) == 1
    assert f"--force-with-lease=refs/heads/showcase/regenerate:{old_tip}" in bot_pushes[0]

    gh_calls = gh_log.read_text(encoding="utf-8").splitlines()
    assert len(gh_calls) == 1 and gh_calls[0].startswith("pr list ")


def test_pr_fallback_updates_existing_bot_branch_and_creates_pr_when_none_open(tmp_path):
    remote, work, bin_dir = _setup_repo_and_remote(tmp_path, protect_main=True)
    old_tip = _commit_on_remote_bot(tmp_path, remote, "old")

    gh_log = tmp_path / "gh.log"
    git_log = tmp_path / "git.log"
    _make_fake_gh(bin_dir, gh_log, open_prs="0", create_exit=0)
    _make_git_wrapper(bin_dir, git_log)

    (work / "README.md").write_text("# Regenerated 2\n", encoding="utf-8")
    res = _run_action(work, bin_dir, mode="pr")
    assert res.returncode == 0, res.stdout + res.stderr
    local_commit = _git(work, "rev-parse", "HEAD").stdout.strip()
    assert _remote_ref(remote, "refs/heads/showcase/regenerate") == local_commit

    bot_pushes = [c for c in git_log.read_text(encoding="utf-8").splitlines()
                  if c.startswith("push ") and "refs/heads/showcase/regenerate" in c]
    assert len(bot_pushes) == 1
    assert f"--force-with-lease=refs/heads/showcase/regenerate:{old_tip}" in bot_pushes[0]

    gh_calls = gh_log.read_text(encoding="utf-8").splitlines()
    assert len(gh_calls) == 2 and gh_calls[0].startswith("pr list ") and gh_calls[1].startswith("pr create ")


def test_pr_fallback_preserves_concurrent_change_on_existing_branch(tmp_path):
    remote, work, bin_dir = _setup_repo_and_remote(tmp_path, protect_main=True)
    old_tip = _commit_on_remote_bot(tmp_path, remote, "tip-a")

    other = tmp_path / "racer"
    subprocess.run(["git", "clone", "-q", "--branch", "main", str(remote), str(other)], check=True, env=_env())
    (other / "README.md").write_text("# Racer commit\n", encoding="utf-8")
    _git(other, "add", "README.md")
    _git(other, "commit", "-q", "-m", "racer tip-b")
    racer_tip = _git(other, "rev-parse", "HEAD").stdout.strip()

    gh_log = tmp_path / "gh.log"
    git_log = tmp_path / "git.log"
    flag = tmp_path / "raced"
    _make_fake_gh(bin_dir, gh_log, open_prs="0", create_exit=0)
    _make_git_wrapper(
        bin_dir,
        git_log,
        hook_snippet=f"""
if [ "$cmd" = "push" ] && [[ "$*" == *"refs/heads/showcase/regenerate"* ]] && [ ! -e {str(flag)!r} ]; then
  touch {str(flag)!r}
  "$REAL_GIT" -C {str(other)!r} push -q --force origin HEAD:refs/heads/showcase/regenerate
fi
""",
    )

    (work / "README.md").write_text("# Action update\n", encoding="utf-8")
    res = _run_action(work, bin_dir, mode="pr")
    assert res.returncode != 0
    assert "::error" in res.stdout
    assert _remote_ref(remote, "refs/heads/showcase/regenerate") == racer_tip
    assert racer_tip != old_tip

    bot_pushes = [c for c in git_log.read_text(encoding="utf-8").splitlines()
                  if c.startswith("push ") and "refs/heads/showcase/regenerate" in c]
    assert len(bot_pushes) == 1
    assert f"--force-with-lease=refs/heads/showcase/regenerate:{old_tip}" in bot_pushes[0]
    assert not gh_log.exists()


def test_pr_fallback_preserves_concurrent_create_when_initially_absent(tmp_path):
    remote, work, bin_dir = _setup_repo_and_remote(tmp_path, protect_main=True)
    assert _remote_ref(remote, "refs/heads/showcase/regenerate") == ""

    other = tmp_path / "creator"
    subprocess.run(["git", "clone", "-q", "--branch", "main", str(remote), str(other)], check=True, env=_env())
    (other / "README.md").write_text("# Concurrent creator\n", encoding="utf-8")
    _git(other, "add", "README.md")
    _git(other, "commit", "-q", "-m", "concurrent create")
    racer_tip = _git(other, "rev-parse", "HEAD").stdout.strip()

    gh_log = tmp_path / "gh.log"
    git_log = tmp_path / "git.log"
    flag = tmp_path / "created"
    _make_fake_gh(bin_dir, gh_log, open_prs="0", create_exit=0)
    _make_git_wrapper(
        bin_dir,
        git_log,
        hook_snippet=f"""
if [ "$cmd" = "push" ] && [[ "$*" == *"refs/heads/showcase/regenerate"* ]] && [ ! -e {str(flag)!r} ]; then
  touch {str(flag)!r}
  "$REAL_GIT" -C {str(other)!r} push -q origin HEAD:refs/heads/showcase/regenerate
fi
""",
    )

    (work / "README.md").write_text("# Action create\n", encoding="utf-8")
    res = _run_action(work, bin_dir, mode="pr")
    assert res.returncode != 0
    assert "::error" in res.stdout
    assert _remote_ref(remote, "refs/heads/showcase/regenerate") == racer_tip

    bot_pushes = [c for c in git_log.read_text(encoding="utf-8").splitlines()
                  if c.startswith("push ") and "refs/heads/showcase/regenerate" in c]
    assert len(bot_pushes) == 1
    assert "--force-with-lease=refs/heads/showcase/regenerate:" in bot_pushes[0]
    assert not gh_log.exists()


def test_pr_fallback_stops_on_lookup_failure(tmp_path):
    remote, work, bin_dir = _setup_repo_and_remote(tmp_path, protect_main=True)
    gh_log = tmp_path / "gh.log"
    git_log = tmp_path / "git.log"
    _make_fake_gh(bin_dir, gh_log)
    _make_git_wrapper(
        bin_dir,
        git_log,
        hook_snippet="""
if [ "$cmd" = "ls-remote" ]; then
  echo "fatal: simulated remote failure" >&2
  exit 128
fi
""",
    )

    (work / "README.md").write_text("# Updated\n", encoding="utf-8")
    res = _run_action(work, bin_dir, mode="pr")
    assert res.returncode != 0
    assert "::error" in res.stdout
    assert _remote_ref(remote, "refs/heads/showcase/regenerate") == ""
    assert not any("refs/heads/showcase/regenerate" in c and c.startswith("push ")
                   for c in git_log.read_text(encoding="utf-8").splitlines())
    assert not gh_log.exists()


@pytest.mark.parametrize(
    "ls_exit,ls_output",
    [
        (0, f"{'a' * 40}\\trefs/heads/showcase/regenerate\\n{'b' * 40}\\trefs/heads/showcase/regenerate"),
        (0, f"{'a' * 40}\\trefs/heads/showcase/regenerate-extra"),
        (0, "not-an-oid\\trefs/heads/showcase/regenerate"),
        (2, f"{'a' * 40}\\trefs/heads/showcase/regenerate"),
    ],
    ids=["multiple-lines", "wrong-ref", "malformed-oid", "absent-with-output"],
)
def test_pr_fallback_stops_on_ambiguous_lookup_output(tmp_path, ls_exit, ls_output):
    remote, work, bin_dir = _setup_repo_and_remote(tmp_path, protect_main=True)
    gh_log = tmp_path / "gh.log"
    git_log = tmp_path / "git.log"
    _make_fake_gh(bin_dir, gh_log)
    _make_git_wrapper(
        bin_dir,
        git_log,
        hook_snippet=f"""
if [ "$cmd" = "ls-remote" ]; then
  printf '{ls_output}\\n'
  exit {ls_exit}
fi
""",
    )

    (work / "README.md").write_text("# Updated\n", encoding="utf-8")
    res = _run_action(work, bin_dir, mode="pr")
    assert res.returncode != 0
    assert "::error" in res.stdout
    assert "ambiguous" in res.stdout
    assert _remote_ref(remote, "refs/heads/showcase/regenerate") == ""
    assert not any("refs/heads/showcase/regenerate" in c and c.startswith("push ")
                   for c in git_log.read_text(encoding="utf-8").splitlines())
    assert not gh_log.exists()


def test_pr_fallback_pr_create_failure_is_actionable(tmp_path):
    remote, work, bin_dir = _setup_repo_and_remote(tmp_path, protect_main=True)
    gh_log = tmp_path / "gh.log"
    _make_fake_gh(bin_dir, gh_log, open_prs="0", create_exit=1)

    (work / "README.md").write_text("# Updated\n", encoding="utf-8")
    res = _run_action(work, bin_dir, mode="pr")
    assert res.returncode != 0
    assert "Allow GitHub Actions to create and approve pull requests" in res.stdout
    assert "on-protected: fail" in res.stdout
    assert _remote_ref(remote, "refs/heads/showcase/regenerate") == _git(work, "rev-parse", "HEAD").stdout.strip()


def test_fail_mode_does_not_push_bot_branch_or_call_gh(tmp_path):
    remote, work, bin_dir = _setup_repo_and_remote(tmp_path, protect_main=True)
    gh_log = tmp_path / "gh.log"
    _make_fake_gh(bin_dir, gh_log)

    (work / "README.md").write_text("# Updated\n", encoding="utf-8")
    res = _run_action(work, bin_dir, mode="fail")
    assert res.returncode != 0
    assert "on-protected: fail" in res.stdout
    assert _remote_ref(remote, "refs/heads/showcase/regenerate") == ""
    assert not gh_log.exists()


def test_normal_push_succeeds_without_fallback(tmp_path):
    remote, work, bin_dir = _setup_repo_and_remote(tmp_path, protect_main=False)
    gh_log = tmp_path / "gh.log"
    _make_fake_gh(bin_dir, gh_log)

    (work / "README.md").write_text("# Updated\n", encoding="utf-8")
    res = _run_action(work, bin_dir, mode="pr")
    assert res.returncode == 0, res.stdout + res.stderr
    assert "showcase: pushed to main" in res.stdout
    assert _remote_ref(remote, "refs/heads/main") == _git(work, "rev-parse", "HEAD").stdout.strip()
    assert _remote_ref(remote, "refs/heads/showcase/regenerate") == ""
    assert not gh_log.exists()


def test_dry_run_performs_no_remote_work_or_gh_calls(tmp_path):
    remote, work, bin_dir = _setup_repo_and_remote(tmp_path, protect_main=True)
    initial_main = _remote_ref(remote, "refs/heads/main")
    gh_log = tmp_path / "gh.log"
    git_log = tmp_path / "git.log"
    _make_fake_gh(bin_dir, gh_log)
    _make_git_wrapper(
        bin_dir,
        git_log,
        hook_snippet="""
if [ "$cmd" = "ls-remote" ] || [ "$cmd" = "push" ]; then
  echo "unexpected remote call in dry run: $*" >&2
  exit 98
fi
""",
    )

    (work / "README.md").write_text("# Dry run edit\n", encoding="utf-8")
    res = _run_action(work, bin_dir, mode="pr", extra_env={"SHOWCASE_DRY_RUN": "1"})
    assert res.returncode == 0, res.stdout + res.stderr
    assert "showcase: dry run; would push" in res.stdout
    assert _remote_ref(remote, "refs/heads/main") == initial_main
    assert _remote_ref(remote, "refs/heads/showcase/regenerate") == ""
    assert not git_log.exists()
    assert not gh_log.exists()
