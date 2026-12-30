"""Inventory checks for captured README specimens used as inert text inputs.

Setup snippets and local environment references in these captured READMEs are
test data. They are read and materialized as temporary README.md files, never
executed or followed as instructions by this test.
"""


from conftest import FIX, ROOT


EXPECTED_SPECIMENS = {
    "CompleTetech-Security__netscaler-cve-2026-19489-check",
    "CompleTetech-Security__php2shell-check",
    "CompleteTech-DiscordApps__guildboard",
    "CompleteTech-LLC-AI-Research__ai-self-replication-study",
    "CompleteTech-LLC-AI-Research__beyond-the-token-bottleneck",
    "CompleteTech-LLC__LoL_OBS_Overlay",
    "CompleteTech-LLC__build-ai-workflows-in-5-steps",
    "CompleteTech-ManageEngine__sdp-cloud-readiness",
    "CompleteTech-Skills__agentic-email-skill",
    "CompleteTech-Skills__agentic-invoice-skill",
    "Jev-Engineering__TypeCheck",
    "Jev-Engineering__TypeWright",
    "jevplay-games__jev-minesweeper",
}


def test_readme_specimen_inventory_and_representative_relative_links():
    specimens = ROOT / "tests" / "fixtures" / "readmes"
    specimen_paths = sorted(specimens.glob("*.txt"))
    assert {path.stem for path in specimen_paths} == EXPECTED_SPECIMENS
    assert {path.stem for path in FIX.glob("*.json")} == EXPECTED_SPECIMENS

    # These links intentionally point into the specimens' original checkouts.
    # They remain captured input and must not be rewritten to this repository.
    expected_links = {
        "CompleteTech-DiscordApps__guildboard": "planning/guildboard-backlog.json",
        "CompleteTech-LLC-AI-Research__beyond-the-token-bottleneck": "wiki/overview-state-of-field.md",
        "CompleteTech-Skills__agentic-email-skill": "assets/diagrams/workflow.mmd",
        "Jev-Engineering__TypeCheck": "docs/COSTS.md",
        "jevplay-games__jev-minesweeper": "docs/DEPLOYMENT.md",
    }
    by_stem = {path.stem: path.read_text(encoding="utf-8") for path in specimen_paths}
    for stem, link in expected_links.items():
        assert f"]({link})" in by_stem[stem]

    # Keep the template's historical footer URLs available to the legacy migration test.
    template = ROOT / "tests" / "fixtures" / "template-README.txt"
    assert template.is_file()
    assert "https://raw.githubusercontent.com/CompleteTech-LLC/.github/main/brand/logo.png" in template.read_text(
        encoding="utf-8"
    )
