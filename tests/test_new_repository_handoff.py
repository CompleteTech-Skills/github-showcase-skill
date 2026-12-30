"""Offline CLI contract for creating a private repository and handing it to adopt."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import run_cli


def json_lines(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_new_default_template_smoke_has_private_create_and_adoption_jobs(tmp_path):
    result = run_cli("new", "CompleteTech-Skills/northwind-smoke", "--type", "library")
    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    assert plan["template"] == "CompleteTech-LLC/completetech-repo-template"
    assert len(plan["jobs"]) == 3
    create, *adoption = plan["jobs"]
    assert create["kind"] == "create-repo"
    assert create["argv"][:6] == ["gh", "repo", "create", "CompleteTech-Skills/northwind-smoke",
                                 "--template", "CompleteTech-LLC/completetech-repo-template"]
    assert "--private" in create["argv"]
    assert all(job["repo"] == "CompleteTech-Skills/northwind-smoke" for job in adoption)
    assert all("--public" not in job["argv"] for job in plan["jobs"])
    assert not any("security" in job["kind"] for job in plan["jobs"])
    assert "readme --bootstrap" in plan["checklist"][0]


@pytest.mark.parametrize("sink", ["records", "jobs"])
def test_new_custom_template_appends_plan_data_and_keeps_prior_entries(tmp_path, sink):
    records = tmp_path / "changes.jsonl"
    jobs = tmp_path / "writer.jsonl"
    sentinel = {"prior": "unrelated"}
    records.write_text(json.dumps(sentinel) + "\n", encoding="utf-8")
    jobs.write_text(json.dumps(sentinel) + "\n", encoding="utf-8")
    description = "Northwind Trading Co. — support triage & café tools"
    template = "Northwind-Labs/repository-starter"
    args = ["new", "CompleteTech-Skills/northwind-handoff", "--type", "library", "--template", template,
            "--description", description, "--approval-id", "approval-northwind"]
    args += ["--records", str(records)] if sink == "records" else ["--jobs", str(jobs)]
    result = run_cli(*args)
    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    create = plan["jobs"][0]
    assert create["argv"][create["argv"].index("--description") + 1] == description
    assert create["argv"][create["argv"].index("--template") + 1] == template
    assert all(job["approval_id"] == "approval-northwind" for job in plan["jobs"])
    assert all(job["repo"] == "CompleteTech-Skills/northwind-handoff" for job in plan["jobs"])
    target = records if sink == "records" else jobs
    appended = json_lines(target)
    assert appended[0] == sentinel
    assert appended[1:] == (plan["records"] if sink == "records" else plan["jobs"])


def test_new_omitted_optional_arguments_work_and_still_plan_adoption(tmp_path):
    result = run_cli("new", "CompleteTech-Skills/northwind-no-options", "--type", "library")
    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    assert plan["jobs"] and plan["jobs"][0]["kind"] == "create-repo"
    assert "--description" not in plan["jobs"][0]["argv"]
    assert all(job["repo"] == "CompleteTech-Skills/northwind-no-options" for job in plan["jobs"])


@pytest.mark.parametrize("template", ["bad", "owner/", "/repo", "owner/repo/extra", "bad owner/repo"])
def test_new_malformed_template_refuses_without_touching_outputs(tmp_path, template):
    records = tmp_path / "records.jsonl"
    jobs = tmp_path / "jobs.jsonl"
    before_records = b'{"prior":"record"}\n'
    before_jobs = b'{"prior":"job"}\n'
    records.write_bytes(before_records)
    jobs.write_bytes(before_jobs)
    result = run_cli("new", "CompleteTech-Skills/northwind-refused", "--type", "library", "--template", template,
                     "--records", str(records), "--jobs", str(jobs))
    assert result.returncode != 0
    assert records.read_bytes() == before_records
    assert jobs.read_bytes() == before_jobs

