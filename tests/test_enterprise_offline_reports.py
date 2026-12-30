"""Offline CLI contract for enterprise seat-check and diff reports."""
import copy
import json

import pytest

from conftest import ROOT, run_cli

FIXTURE = ROOT / "tests" / "fixtures" / "enterprise" / "snapshot-before.json"


def snapshot():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def write_snapshot(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def cli_json(*args):
    result = run_cli("enterprise", *args)
    assert result.stdout.strip(), result.stderr
    return result, json.loads(result.stdout)


def test_seat_check_cli_selection_matching_and_grants(tmp_path):
    data = snapshot()
    data["sections"]["members"].append({"login": "OtherUser", "organizations": {"edges": [
        {"role": "OWNER", "node": {"login": "Unrelated-Org"}}]}})
    data["sections"]["outside_collaborators"].append({"node": {"login": "OtherUser"}, "repositories": {
        "nodes": [{"nameWithOwner": "Private/one", "isPrivate": True}]}})
    data["sections"]["profile"]["ownerInfo"]["pendingMemberInvitations"]["nodes"].append(
        {"invitee": {"login": "OtherUser"}, "organization": {"login": "Unrelated-Org"}})
    source = tmp_path / "seat.json"
    original = json.dumps(data, indent=2) + "\n"
    source.write_text(original, encoding="utf-8")

    failed, report = cli_json("seat-check", "--snapshot", source, "--user", "ROMGENIE")
    assert failed.returncode == 1
    assert report["result"] == "fail"
    assert report["user"] == "ROMGENIE"
    assert report["blockers"] == [
        "org-role:CompleteTech-LLC:OWNER",
        "collaborator:CompleteTech-Data/ohio-index",
        "invitation:CompleteTech-Data",
    ]

    data["sections"]["members"][1]["organizations"]["edges"] = []
    data["sections"]["outside_collaborators"][0]["repositories"]["nodes"] = [
        {"nameWithOwner": "CompleteTech-LLC/site", "isPrivate": False}]
    data["sections"]["profile"]["ownerInfo"]["pendingMemberInvitations"]["nodes"] = []
    write_snapshot(source, data)
    passed, report = cli_json("seat-check", "--snapshot", source, "--user", "RomGenie")
    assert passed.returncode == 0
    assert report["result"] == "pass" and report["blockers"] == []
    assert source.read_text(encoding="utf-8") == json.dumps(data, indent=2) + "\n"


def test_seat_check_cli_usage_errors_are_distinct_and_read_only(tmp_path):
    missing = tmp_path / "missing.json"
    no_baseline, no_report = cli_json("seat-check", "--snapshot", missing)
    assert no_baseline.returncode == 2
    assert "cannot read" in no_report["error"].lower()

    invalid = tmp_path / "invalid.json"
    invalid.write_text("{bad json", encoding="utf-8")
    bad_json, bad_report = cli_json("seat-check", "--snapshot", invalid)
    assert bad_json.returncode == 2 and "cannot read" in bad_report["error"].lower()
    assert invalid.read_text(encoding="utf-8") == "{bad json"

    omitted, omitted_report = cli_json("seat-check")
    assert omitted.returncode == 2
    assert "needs --snapshot FILE" in omitted_report["error"]


@pytest.mark.parametrize("change, expected", [
    ("same", {"changed": False}),
    ("identity", {"identity_changed": True}),
    ("seats", {"seats": [2, 3]}),
    ("orgs", {"orgs_added": ["Added-Org", "Zulu-Org"],
              "orgs_removed": ["CompleteTech-LLC", "MetatronAngelAgent"]}),
    ("admins", {"admins": {"CompleteDotTech": ["OWNER", "MEMBER"]}}),
    ("domains", {"domains": {"complete.tech": [False, True]}}),
    ("settings", {"settings": {"twoFactorRequiredSetting": ["NO_POLICY", "ENABLED"]}}),
])
def test_diff_cli_reports_direction_and_success_for_isolated_changes(tmp_path, change, expected):
    old = snapshot()
    new = copy.deepcopy(old)
    if change == "identity":
        new["slug"] = "renamed"
        new["id"] = "E_other"
    elif change == "seats":
        new["sections"]["profile"]["billingInfo"]["allLicensableUsersCount"] = 3
    elif change == "orgs":
        new["sections"]["organizations"] = [
            o for o in new["sections"]["organizations"]
            if o["login"] not in {"CompleteTech-LLC", "MetatronAngelAgent"}]
        new["sections"]["organizations"].extend([{"login": "Zulu-Org"}, {"login": "Added-Org"}])
    elif change == "admins":
        new["sections"]["profile"]["ownerInfo"]["admins"]["edges"][0]["role"] = "MEMBER"
    elif change == "domains":
        new["sections"]["profile"]["ownerInfo"]["domains"]["nodes"][0]["isVerified"] = True
    elif change == "settings":
        new["sections"]["profile"]["ownerInfo"]["twoFactorRequiredSetting"] = "ENABLED"

    old_path, new_path = tmp_path / "old.json", tmp_path / "new.json"
    write_snapshot(old_path, old)
    write_snapshot(new_path, new)
    old_text, new_text = old_path.read_text(), new_path.read_text()
    result, report = cli_json("diff", "--baseline", old_path, "--snapshot", new_path)
    assert result.returncode == 0
    assert report["result"] == ("unchanged" if change == "same" else "changed")
    for key, value in expected.items():
        assert report[key] == value
    assert old_path.read_text() == old_text and new_path.read_text() == new_text
    assert not list(tmp_path.glob("*.jsonl"))


def test_diff_cli_requires_baseline_and_reports_input_errors(tmp_path):
    source = tmp_path / "snapshot.json"
    write_snapshot(source, snapshot())
    omitted, omitted_report = cli_json("diff", "--snapshot", source)
    assert omitted.returncode == 2 and "needs --baseline OLD" in omitted_report["error"]

    absent, absent_report = cli_json("diff", "--baseline", tmp_path / "absent.json", "--snapshot", source)
    assert absent.returncode == 2 and "cannot read" in absent_report["error"].lower()

    invalid = tmp_path / "bad.json"
    invalid.write_text("not json", encoding="utf-8")
    malformed, malformed_report = cli_json("diff", "--baseline", invalid, "--snapshot", source)
    assert malformed.returncode == 2 and "cannot read" in malformed_report["error"].lower()
    assert invalid.read_text(encoding="utf-8") == "not json"
