"""Rehearse the caller's checkout checks in ONBOARDING.md with disposable, offline repositories."""
import json
import os
import shutil
import subprocess
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from conftest import EX, run_cli

META = EX / "meta/northwind-support-triage-agent.json"
ORIGIN = "https://github.com/Northwind-Trading-Co/support-triage-agent.git"


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, encoding="utf-8").stdout.rstrip()


@pytest.fixture
def campaign(monkeypatch):
    for key in tuple(os.environ):
        if key.startswith("GIT_"):
            monkeypatch.delenv(key)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    with TemporaryDirectory() as scratch:
        primary = Path(scratch) / "primary"
        shutil.copytree(EX / "repos" / META.stem, primary)
        git(primary, "init", "--template=", "-b", "main")
        git(primary, "remote", "add", "origin", ORIGIN)
        git(primary, "config", "user.name", "Northwind")
        git(primary, "config", "user.email", "northwind@example.invalid")
        git(primary, "add", ".")
        git(primary, "commit", "-m", "Synthetic base")
        base = git(primary, "rev-parse", "HEAD")
        git(primary, "checkout", "--detach", base)
        yield primary, base


class Conflict(Exception):
    pass


def check_checkout(root, base):
    git_dir = Path(git(root, "rev-parse", "--absolute-git-dir"))
    markers = ("locked", "MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-apply",
               "rebase-merge", "sequencer", "BISECT_START")
    if any(git_dir.glob("*.lock")) or any((git_dir / marker).exists() for marker in markers):
        raise Conflict
    if (Path(git(root, "rev-parse", "--show-toplevel")).resolve() != root.resolve()
            or git(root, "remote", "get-url", "--all", "origin") != ORIGIN
            or git(root, "rev-parse", "--verify", "HEAD") != base
            or git(root, "branch", "--show-current")
            or git(root, "status", "--porcelain=v1", "--untracked-files=all", "--ignored")):
        raise Conflict


@contextmanager
def reserve(root, base):
    # The caller owns the lock. Only the disposable paths provisioned above take part.
    lock = root.with_suffix(".lock")
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise Conflict from exc
    check_checkout(root, base)
    yield
    check_checkout(root, base)
    lock.rmdir()


def propose(root, command):
    result = run_cli("--meta", META, command, cwd=root)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_clean_stages_and_retry_use_one_checkout(campaign):
    primary, base = campaign
    with reserve(primary, base):
        assert propose(primary, "describe")["command"] == "describe"
    with reserve(primary, base):
        proposal = propose(primary, "topics")
    with reserve(primary, base):
        assert propose(primary, "topics") == proposal
    assert git(primary, "worktree", "list", "--porcelain").count("worktree ") == 1


@pytest.mark.parametrize("change", ["origin", "unpublished", "untracked", "index.lock", "CHERRY_PICK_HEAD"])
def test_conflict_preserves_work(campaign, change):
    primary, base = campaign
    if change == "origin":
        git(primary, "remote", "set-url", "origin", "https://github.com/Northwind-Trading-Co/other.git")
    elif change == "unpublished":
        git(primary, "commit", "--allow-empty", "-m", "Unpublished repair")
    elif change == "untracked":
        (primary / "draft").write_text("Unique repair", encoding="utf-8")
    else:
        (primary / ".git" / change).write_text(base, encoding="ascii")
        assert not git(primary, "status", "--porcelain=v1")
    head = git(primary, "rev-parse", "HEAD")
    with pytest.raises(Conflict), reserve(primary, base):
        pytest.fail("must stop before the next stage")
    assert git(primary, "rev-parse", "HEAD") == head
    if change == "untracked":
        assert (primary / "draft").read_text(encoding="utf-8") == "Unique repair"
    if change in {"index.lock", "CHERRY_PICK_HEAD"}:
        assert (primary / ".git" / change).read_text(encoding="ascii") == base


def test_overlapping_jobs_share_objects_but_isolate_work(campaign):
    primary, base = campaign
    second = primary.parent / "second"
    git(primary, "worktree", "add", "--detach", second, base)
    with reserve(primary, base):
        with pytest.raises(Conflict), reserve(primary, base):
            pytest.fail("cannot take an active checkout")
        with reserve(second, base):
            assert Path(git(second, "rev-parse", "--git-common-dir")).resolve() == (primary / ".git").resolve()
            draft = second / "draft"
            draft.write_text("Work in progress", encoding="utf-8")
            assert not (primary / "draft").exists()
            assert propose(primary, "topics")["command"] == "topics"
            assert draft.read_text(encoding="utf-8") == "Work in progress"
            draft.unlink()
