"""CLI contract tests for ``lint prose`` (CQ-17)."""
import json

import showcase


def _run(capsys, *args, global_args=()):
    code = showcase.main([*map(str, global_args), "lint", "prose", *map(str, args)])
    lines = capsys.readouterr().out.splitlines()
    return code, [json.loads(line) for line in lines]


def test_prose_cli_emits_ordered_json_for_files_and_repeated_text(tmp_path, capsys, monkeypatch):
    from ctshowcase import prose

    monkeypatch.setattr(prose, "_codespell_dictionary", lambda: {"teh": "the"})
    first = tmp_path / "first.md"
    second = tmp_path / "second.md"
    first.write_text("Café tool.", encoding="utf-8")
    second.write_text("Teh tool.", encoding="utf-8")

    code, rows = _run(capsys, first, tmp_path / "missing.md", second,
                      "--text", "First inline text.", "--text", "Teh inline text.")

    assert code == 1
    assert [row["file"] for row in rows] == [str(first), str(tmp_path / "missing.md"), str(second),
                                             "--text", "--text"]
    assert [row["result"] for row in rows] == ["pass", "fail", "fail", "pass", "fail"]
    assert all(row["kind"] == "text" for row in rows)
    assert rows[0]["logs"] == []
    assert rows[1]["fails"] == ["file not found"] and rows[1]["warns"] == []
    assert "typo:Teh" in rows[2]["logs"]
    assert "typo:Teh" in rows[4]["logs"]


def test_preserved_only_downgrades_brand_emoji_and_typos(capsys, monkeypatch):
    from ctshowcase import prose

    monkeypatch.setattr(prose, "_codespell_dictionary", lambda: {"teh": "the"})
    code, rows = _run(capsys, "--preserved", "--text",
                      "Complete Tech Teh launch 🚀. TODO: fill in details.")

    assert code == 1
    row, = rows
    assert row["result"] == "fail"
    assert row["fails"] == ["placeholder text: TODO"]
    assert any("Complete Tech" in warning for warning in row["warns"])
    assert any("typo Teh->the" in warning for warning in row["warns"])
    assert "emoji present" in row["warns"]
    assert {"brand:Complete Tech", "typo:Teh", "emoji", "placeholder"} <= set(row["logs"])


def test_description_and_tagline_rules_with_and_without_repository_metadata(tmp_path, capsys, monkeypatch):
    from ctshowcase import prose

    monkeypatch.setattr(prose, "_codespell_dictionary", lambda: {})
    meta = tmp_path / "meta.json"
    meta.write_text(json.dumps({
        "owner": "Northwind-Trading-Co", "repo": "support-triage-agent",
        "description": "Build reliable support triage tools for teams.", "topics": [],
        "visibility": "public", "language": "Python", "license": "MIT", "labels": [],
    }), encoding="utf-8")

    # These pass the format-only checks, but a repository explicitly typed as
    # an agent skill must start with one of the configured action verbs.
    sentence = "Support triage teams with reliable tools."
    code, generic = _run(capsys, "--prose-kind", "description", "--text", sentence)
    assert code == 0 and generic[0]["result"] == "pass"

    code, specific = _run(capsys, "--prose-kind", "description", "--text", sentence,
                          global_args=("--meta", meta, "--type", "agent-skills"))
    assert code == 1 and specific[0]["result"] == "fail"
    assert any(failure.startswith("§4.1 V1") for failure in specific[0]["fails"])

    tagline = "Support triage teams with reliable tools."
    code, generic_tagline = _run(capsys, "--prose-kind", "tagline", "--text", tagline)
    assert code == 0 and generic_tagline[0]["result"] == "pass"
    code, specific_tagline = _run(capsys, "--prose-kind", "tagline", "--text", tagline,
                                  global_args=("--meta", meta, "--type", "agent-skills"))
    assert code == 1 and specific_tagline[0]["result"] == "fail"
    assert any(failure.startswith("§4.1 V1") for failure in specific_tagline[0]["fails"])


def test_allow_is_case_insensitive_and_missing_optional_dictionary_is_logged(capsys, monkeypatch):
    from ctshowcase import prose

    monkeypatch.setattr(prose, "_codespell_dictionary", lambda: {"teh": "the", "wrod": "word"})
    code, rows = _run(capsys, "--allow", "WROD", "--allow", "TeH", "--text", "Teh wrod tool.")
    assert code == 0 and rows[0]["result"] == "pass"
    assert "typo-check:skipped (pip install codespell to enable)" not in rows[0]["logs"]

    monkeypatch.setattr(prose, "_codespell_dictionary", lambda: None)
    code, rows = _run(capsys, "--text", "Teh tool.")
    assert code == 0 and rows[0]["result"] == "pass"
    assert "typo-check:skipped (pip install codespell to enable)" in rows[0]["logs"]
