"""Focused regressions for bounded Action helper waits and summary diagnostics."""
from types import SimpleNamespace

import pytest

import action_prepare


def test_staged_index_git_reads_use_named_timeout(monkeypatch):
    calls = []

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return SimpleNamespace(stdout=b"", stderr=b"", returncode=0)

    monkeypatch.setattr(action_prepare.subprocess, "run", fake_run)

    assert action_prepare.has_staged_index() is False
    assert len(calls) == 2
    assert all(call[1]["timeout"] == action_prepare.GIT_TIMEOUT_SECONDS == 30 for call in calls)


def test_summary_clips_long_diagnostics_to_named_limit(tmp_path, monkeypatch):
    summary_path = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary_path))
    diagnostic = "x" * (action_prepare.SUMMARY_DIAGNOSTIC_LIMIT + 97)
    calls = []

    def fake_run(command, **kwargs):
        calls.append(command)
        return SimpleNamespace(stdout="not-json", stderr=diagnostic)

    monkeypatch.setattr(action_prepare.subprocess, "run", fake_run)

    action_prepare.summary("metadata.json")

    output = summary_path.read_text(encoding="utf-8")
    assert len(calls) == 2
    assert output.count("x" * action_prepare.SUMMARY_DIAGNOSTIC_LIMIT) == 2
    assert diagnostic not in output
    assert "x" * (action_prepare.SUMMARY_DIAGNOSTIC_LIMIT + 1) not in output


def test_staged_index_propagates_git_failures(monkeypatch):
    failure = action_prepare.subprocess.CalledProcessError(128, ["git", "diff"], stderr=b"git failed")

    def fail_run(*_args, **_kwargs):
        raise failure

    monkeypatch.setattr(action_prepare.subprocess, "run", fail_run)

    with pytest.raises(action_prepare.subprocess.CalledProcessError) as raised:
        action_prepare.has_staged_index()
    assert raised.value is failure
