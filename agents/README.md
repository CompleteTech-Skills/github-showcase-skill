# Operator Guide for Agent Harnesses

This guide covers manual and metadata-assisted use of `github-showcase-skill` in **Codex**, **Hermes**, **OpenClaw**, and **OpenCode**. It describes only checked-in repository files and local CLI behavior; this repository makes no claim of tested runtime compatibility with any specific harness version.

## Activation and Reading Order

The skill's activation key is **`github-showcase-skill`**, matching `SKILL.md` (`name`), `skill-package.json` (`skill_name`), `agents/openai.yaml` (`default_prompt`), and `metadata.openclaw.skillKey` in `SKILL.md`.

1. Activate or select `github-showcase-skill` using your agent's own skill mechanism. Follow your product's documentation for discovery and installation paths; this repository does not define a single global install path.
2. Read [`../SKILL.md`](../SKILL.md) first for scope, boundaries, the core workflow, and the CLI contract.
3. If a harness truncates `SKILL.md` (currently 398 lines, ~69.6 KB), do not guess omitted rules. Open the relevant direct reference file under `references/` instead:
   - Descriptions: [`../references/descriptions.md`](../references/descriptions.md)
   - Topics and type detection: [`../references/topics.md`](../references/topics.md)
   - Labels: [`../references/labels.md`](../references/labels.md)
   - README variants and headers: [`../references/readme-variants.md`](../references/readme-variants.md)
   - Banners and cards: [`../references/banner-layout.md`](../references/banner-layout.md) and [`../references/art-direction.md`](../references/art-direction.md)
   - Organizations, projects, enterprise, and content: [`../references/org.md`](../references/org.md), [`../references/projects.md`](../references/projects.md), [`../references/enterprise.md`](../references/enterprise.md), [`../references/content.md`](../references/content.md)
   - T3 co-owner sign-off records: [`../references/t3-signoff.md`](../references/t3-signoff.md)
   - Provenance and recorded outputs: [`../references/provenance.md`](../references/provenance.md)
   - Full-run operator workflow: [`../references/full-run-prompt.md`](../references/full-run-prompt.md)

See [`../ONBOARDING.md`](../ONBOARDING.md) for initial environment setup and [`../CONTRIBUTING.md`](../CONTRIBUTING.md) for contributor checks.

## Checked-In Metadata vs. Manual Use

| Harness | What ships in this repository | How to operate |
|---|---|---|
| Codex | [`openai.yaml`](openai.yaml) interface metadata (`display_name`, `short_description`, `default_prompt`, `policy.allow_implicit_invocation: true`). | Invoke `$github-showcase-skill` from the prompt or load the full skill directory per Codex documentation. |
| OpenClaw | `metadata.openclaw` in [`../SKILL.md`](../SKILL.md) (`skillKey`, `homepage`, `requires.bins`, pinned `uv` dependencies) and [`.clawhubignore`](../.clawhubignore). | Use the text-only ClawHub bundle or a full checkout per OpenClaw documentation; see [`../CLAW_HUB_PUBLISHING.md`](../CLAW_HUB_PUBLISHING.md). |
| Hermes | No harness-specific adapter or configuration file ships. | Use manually: point the agent at this checkout, name `github-showcase-skill`, read `../SKILL.md`, and run `scripts/showcase.py`. |
| OpenCode | No harness-specific adapter or configuration file ships. | Use manually: point the agent at this checkout, name `github-showcase-skill`, read `../SKILL.md`, and run `scripts/showcase.py`. |

Do not add unsupported harness configuration keys or invent installation paths. When running outside a metadata-aware loader, pass explicit paths to `scripts/showcase.py`.

## Full Checkout vs. Text Bundle

The full GitHub checkout includes brand masters, example fixtures, and pinned OFL fonts needed by the visual generators. The text-only ClawHub bundle excludes binary assets via [`.clawhubignore`](../.clawhubignore) (see [`../CLAW_HUB_PUBLISHING.md`](../CLAW_HUB_PUBLISHING.md)):

- **Works directly from the text bundle:** `describe`, `topics`, `labels`, `lint`, `readme`, `doctor`, `footer`, `meta`, and `fingerprint`.
- **Requires binary assets first:** `banner`, `card`, `org-tile`, `intro`, and `contact-sheet`. Fetch the pinned OFL fonts once with `python3 scripts/showcase.py fonts --fetch`, and supply icons or a local `brand.yaml` via `--icon` or `--config`.

## Local Help and Offline Synthetic Example

From the repository root using Python 3.12 (with `requirements.txt` installed in a virtual environment), inspect CLI help or run an offline check against bundled synthetic metadata:

```bash
python3 scripts/showcase.py --help
python3 scripts/showcase.py --meta examples/meta/northwind-support-triage-agent.json --no-repo-dir describe
```

The second command uses no estate registry and no network. It prints a JSON verdict for the synthetic `Northwind-Trading-Co/support-triage-agent` fixture (`"command": "describe"`, `"result": "pass"`, `"action": "keep"`) and exits `0`. For more offline examples, see [`../examples/README.md`](../examples/README.md).

## Read-Only Behavior, T3 Sign-Off, and Writer Handoff

- **Read-only toward GitHub:** `scripts/showcase.py` does not run `gh` write verbs, push commits, or change repository settings, topics, labels, or descriptions. Only optional read-only modes (`meta --from-gh`, `labels --plan` / `adopt` without metadata, `org labels --repos-from-gh`, `enterprise discover`/`snapshot`, `account-chart capture`, `--online` checks, `fonts --fetch`, and non-`--offline` `provenance` commands) contact the network. The composite Action in [`../action.yml`](../action.yml) is the one component that commits, and only into the repository it runs in.
- **T3 co-owner sign-off:** Excluded and hold owners are refused with exit `2`. T3 owners are refused with exit `2` unless the global `--allow-t3` flag is passed for that run **and** a valid, unexpired record covers the owner (and scoped repository) in the private estate file `<estate root>/decisions/t3-signoffs.yaml`, or the override path set by `--t3-signoff-file PATH` or `SHOWCASE_T3_SIGNOFF_FILE`. The tool never creates this file and provides no opt-out; see [`../references/t3-signoff.md`](../references/t3-signoff.md).
- **Separate writer handoff:** Planned GitHub mutations leave only as change records, printed `--gh` command lines, README diffs, and `scripts/writer.py` jobs in the shape `{id, phase, kind, repo|org, approval_id?, argv, note}` (with UI-only steps emitted as `kind: "browser"` and explicit `steps`). Note that `signoff_id` carries a T3 sign-off record id, while `approval_id` names an approval row in `decisions/APPROVED_ACTIONS.yaml`. Under the estate orchestrator, its single writer queue applies approved jobs; standalone, the operator reviews and runs the printed commands or diff after approval.
