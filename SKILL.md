---
name: github-showcase-skill
description: >-
  Generate CompleteTech LLC README hero banners, repo cards, social previews, repo icons, org tiles, profile intros
  and footers; audit repos against the CompleteTech GitHub estate standard (About description, topics, labels, README
  variants, links, language bar, Actions, images, About sidebar, SVG rules); render org profile READMEs and plan org
  About fields, pins, star lists, labels and health files; capture, lint and copy GitHub Projects boards from the
  estate template; snapshot, check and plan the CompleteTech Enterprise; and map one account's repositories,
  enterprises and organizations as a Mermaid tree with a high-definition render. Read-only toward GitHub: it emits
  files, JSON plans and gh/writer jobs. Use when creating, polishing or auditing any CompleteTech, AI Ascension, Jev
  Engineering, jevplay-games, LibreEvolve or TouchedByAnAgent repo, README, org, org profile, GitHub Project or the
  Enterprise so it matches the rest of the estate, or
  for another owner's repo after onboarding that owner's own brand.
version: 1.0.0
metadata:
  openclaw:
    skillKey: github-showcase-skill
    homepage: https://github.com/CompleteTech-Skills/github-showcase-skill
    requires:
      bins:
        - python3
    install:
      - kind: uv
        package: fonttools==4.67.0
      - kind: uv
        package: uharfbuzz==0.57.0
      - kind: uv
        package: pillow==13.0.0
      - kind: uv
        package: pyyaml==6.0.3
---

# GitHub Showcase Skill

One dark-only design on both GitHub themes (decision 21), typeset from bundled OFL fonts with HarfBuzz and outlined to paths. Every generation, check and plan runs through `scripts/showcase.py` — read-only toward GitHub by default.

- **Full CLI options, flags, exit codes and log codes:** [references/showcase-commands.md](references/showcase-commands.md)
- **Extended workflow, examples, sign-off rules and runtime boundaries:** [references/showcase-workflow.md](references/showcase-workflow.md)

## Use When

| Situation | Start with | Guide |
|---|---|---|
| Repo hero banner, card or social preview | `banner`, `card`, `content social` | [showcase-workflow.md](references/showcase-workflow.md) |
| README scaffold/upgrade and footer | `readme` (dry run), `readme --write`, `footer --check` | [readme-variants.md](references/readme-variants.md) |
| About description, topics or label plan | `describe`, `topics`, `labels --plan` | [descriptions.md](references/descriptions.md), [topics.md](references/topics.md) |
| Org profile README, About, pins, labels, health, doctor | `org profile|about|pins|labels|health|doctor` | [org.md](references/org.md) |
| GitHub Project board capture, lint or copy plan | `project capture-query|normalize|copy-plan|readme|lint|estate-plan` | [projects.md](references/projects.md) |
| CompleteTech Enterprise snapshot, audit or plan | `enterprise snapshot-query|discover|snapshot|doctor|seat-check|diff|plan` | [enterprise.md](references/enterprise.md) |
| Links, language bar, Actions, images, sidebar or icon | `content links|linguist|actions|images|sidebar|icon|social` | [content.md](references/content.md) |
| Account repository tree (Mermaid, SVG, HD PNG, MD) | `account-chart capture`, `account-chart render` | [account-chart.md](references/account-chart.md) |
| New repo from template or adopting an existing repo | `new OWNER/NAME --type T`, `adopt OWNER/REPO`, `doctor --estate` | [showcase-commands.md](references/showcase-commands.md) |
| Bounded recorded-output freshness or stamping | `provenance check TARGET`, `provenance stamp TARGET` | [provenance.md](references/provenance.md) |
| Review set on GitHub dark/light backgrounds | `contact-sheet` | [showcase-commands.md](references/showcase-commands.md) |
| Onboarding an external operator's owned brand | `brand add-family`, `brand add-org` | [brand-onboarding.md](references/brand-onboarding.md), [full-run-prompt.md](references/full-run-prompt.md) |

Never apply the CompleteTech identity outside the estate: onboard that owner's own brand first. Excluded owners (`BunsDev`, `GoZippy`, `h-mascot`, `lmvdz`, `GalaxyRuler`, `MetatronAngelAgent`, `PrompDev`) exit 2 (`exempt`). T3 owners (`Pick-Your-AI`, `Jevelopers-neatHack-2026`) exit 2 (`t3-signoff`) on gated commands unless `--allow-t3` and a valid sign-off record apply (see exact local exceptions below). Preparing an external config does not grant access, extend an approval or broaden `org profile --user` beyond the configured personal account.

## Boundaries

| Category | What it covers |
|---|---|
| Shipped resources | `SKILL.md`, `references/`, `scripts/`, `assets/`, `examples/`, `action.yml`. Read-only during normal runs (except explicit `config --write-lock`, `fonts --fetch`, or `brand ... --write` under the selected config root). |
| Generated outputs | Named `--out`, `--png`, `--records`, `--jobs`, `--report`, `--out-dir`, `--files-dir`, `--preview`, `--cache` paths; README marker blocks and `docs/images/*` with `--write`; `CONTRIBUTING.md` owner tokens with `--bootstrap`; `assets/icon.png` default for `content icon normalize`. |
| External writer paths | `scripts/writer.py` jobs (`--jobs FILE`), change records (`--records FILE`) and printed `gh` argv. Applied outside this skill by the orchestrator's serialized writer queue (with `decisions/APPROVED_ACTIONS.yaml`) or by the user after approving them. |
| Local operator state | Outside CI, verified local captures update `state.json` in `$SHOWCASE_STATE_DIR`, `%APPDATA%\github-showcase-skill` or `~/.config/github-showcase-skill` (run count and optional star answer only; no target names). |

Read-only toward GitHub: no `gh` write verbs, no `git push`, no settings/label/topic/description edits, no credential reading, and no copying of private estate registry data into repositories. Only the composite Action in [action.yml](action.yml) commits, and only into the repository it runs in. No ellipses, cropped/recoloured marks, or image-model text/logos.

## Core Workflow

Run from inside the target checkout with `python3 <skill-dir>/scripts/showcase.py ...` (or pass `--repo-dir DIR` / `--no-repo-dir`). Install in a venv with `requirements.txt`. Exit codes: `0` ok (including `warn`, `incomplete`, `n/a`), `1` check failed, `2` usage/config/refusal, `3` `art-fail`, `4` `needs-input`. Full step details, staged descriptions, Variant J/README lint rules, and log codes live in [references/showcase-workflow.md](references/showcase-workflow.md) and [references/showcase-commands.md](references/showcase-commands.md).

1. `meta --from-gh OWNER/REPO --out meta.json` (or pass `--meta`). Gate: excluded/HOLD/T3 checks apply; archived repos stay in scope (decision 6).
1a. `provenance check TARGET --offline --format json` (always `skip: false`; never replaces `doctor`, `lint`, art review or writer checks).
2. `describe` (`keep`, `edit` or `needs-writer`; never composes sentences).
3. `topics`, `labels --plan` (proposals only; additive topic order; §6.4 rule 0 reference checks).
4. Apply approved description and topics before rendering art (prevents R2 tagline drift).
5. `banner`, `card` (and `content social`). Optional `--description TEXT` stages a proposal without editing metadata ([staged-descriptions.md](references/staged-descriptions.md)).
6. `readme` (dry run), then `readme --write` (never drops a line).
7. `footer --check README.md`, `lint all`.
8. `doctor --header` (`skill_complete`, `owner_pending`, `done`).
9. `contact-sheet` (human or independent visual review on both GitHub backgrounds).
10. `provenance stamp OWNER/REPO --repo-dir . --offline` (or `--jobs FILE` pending proposal).

**Co-owner sign-off (`--allow-t3`).** Global option placed before the command (also accepted after `meta`, `org` and `project`). Gated repository commands, generators, `lint` and the `org`, `project` and `content` groups refuse T3 owners without it (exit 2, `t3-signoff`). Three local commands do not refuse T3 owners: repository `doctor` always admits T3 owners (still refusing excluded owners with `exempt` and HOLD owners with `hold`) and holds R7 unless `--allow-t3` is passed and a valid sign-off record covers the owner and repository, when R7 is evaluated normally (`doctor` is read-only and adds a trailing `signoff_id` column only with `--allow-t3`); `meta` without `--from-gh` only normalizes a local file; and `fingerprint` never checks the owner. Org actions `about`, `pins`, `health` and `doctor` admit a HOLD org with or without the flag. With `--allow-t3`, excluded and HOLD owners stay refused. Enforcement is on by default with no opt-out: `--allow-t3` requires a valid, unexpired record in `<estate root>/decisions/t3-signoffs.yaml` (override: `--t3-signoff-file PATH` or `SHOWCASE_T3_SIGNOFF_FILE`), else exit 2 with `t3-signoff:no-file`, `t3-signoff:missing`, `t3-signoff:expired`, `t3-signoff:scope`, `t3-signoff:revoked` or `t3-signoff:invalid`. Records are read, never copied or created; writer jobs carry `signoff_id` only (`approval_id` stays for `decisions/APPROVED_ACTIONS.yaml`). Full withdrawal, `.github`, and Estate Org-option rules: [references/showcase-workflow.md](references/showcase-workflow.md) and [references/t3-signoff.md](references/t3-signoff.md).

## Orgs, Projects, the Enterprise and Content

- **Writer jobs:** `{id, phase, kind, repo|org, approval_id?, group?, argv, note}` appended as JSON lines with `--jobs FILE`. Label jobs carry `group: labels:OWNER/REPO` unless overridden. UI-only steps use `kind: "browser"` with exact `steps`. Mutations stay inline in `argv`.
- **One org resolver (CQ-03):** all org lookups go through `scripts/ctshowcase/resolver.py` (former slugs, placeholders, approved renames/merges).
- **Private estate registry:** `org` reads `registry/estate.yaml` (never copied). Without it, `org health`/`doctor` report partial coverage (`needs-input:registry`, `done: no`), and `org labels ORG --repos-from-gh` discovers accessible repos read-only. `examples/estate/` provides a synthetic Northwind stand-in.
- **UTF-8 and Windows:** stdout/stderr use UTF-8 without `PYTHONIOENCODING`. Action shell tests use `requires_bash`; see [references/windows-testing.md](references/windows-testing.md).
- **Lock behavior and draft #215:** `config` validates `references/brand.yaml` and checks `references/brand.lock.json` (`config --write-lock` regenerates it). Coordination around draft #215 is separate and not implemented here.

## Command Reference

```text
python3 <skill-dir>/scripts/showcase.py [--config PATH] [--repo-dir DIR | --no-repo-dir] [--meta FILE] [--type TYPE] [--format json|text] [--quiet] [--allow-t3] [--t3-signoff-file PATH] [--version] <command> [options]

meta --from-gh OWNER/REPO [--out FILE] [--allow-t3]
fingerprint [--out-dir docs/images] [--github-output]
fonts [--check | --fetch]
config [--write-lock] [--crop]
brand add-family|add-org [...] [--write]
describe [--text TEXT] [--type TYPE] [--records FILE]
topics [--records FILE] [--gh] [--also-in ORG[,ORG] | --registry [FILE]]
labels --emit-yml | --plan [--references] [--records FILE] [--gh] [--jobs FILE] [--allow-hold]
banner [--out PATH] [--scale 2] [--icon PATH] [--subtitle TEXT] [--key-chip TEXT]... [--chip TEXT]... [--description TEXT] [--format-generated]
card [--out PATH] [--png PATH] [--icon PATH] [--description TEXT] [--key-chip TEXT]... [--chip TEXT]... [--format-generated]
org-banner --org OWNER --out PATH [--illustration PATH]
org-tile --org OWNER [--avatar PATH] [--illustration PATH] [--out PATH] [--png PATH]
intro (--profile CompleteDotTech | --org OWNER) [--height 320|360] [--static] [--out PATH]
footer [--check README.md [--online]] [--org OWNER] [--raw]
readme [--mode auto|scaffold|upgrade|header] [--variant auto|A-J] [--write] [--diff] [--bootstrap | --no-regroup] [--description TEXT] [--format-generated]
lint svg|readme|banner|all|public-leak|prose [...]
contact-sheet INPUT... --out PATH | --org OWNER --cross-surface --out PATH
doctor [--format tsv|json|md] [--header] [--allow-unmeasured] | --estate --meta-dir DIR [...]
new OWNER/NAME --type TYPE [--description TEXT] [--records FILE] [--jobs FILE] [--approval-id ID]
adopt OWNER/REPO [--records FILE] [--jobs FILE] [--approval-id ID]
enterprise snapshot-query|discover|snapshot|doctor|seat-check|diff|plan [...]
provenance check|stamp|star [...]
account-chart capture-query|capture|render [...]
org profile|about|pins|labels|health|doctor ORG [...]
project capture-query|normalize|copy-plan|readme|lint|estate-plan [...]
content social|icon|links|linguist|actions|images|sidebar [...]
```

For full flags, sub-options and log codes, see [references/showcase-commands.md](references/showcase-commands.md). `content social` is the social preview contract name; `social-preview` is a hidden deprecated alias.

| Command | Summary |
|---|---|
| `meta`, `fingerprint`, `fonts`, `config`, `brand` | Capture/normalize metadata; render hash; font sha256/fetch; validate `brand.yaml` and `brand.lock.json`; scaffold local brand rows (`--write`). |
| `describe`, `topics`, `labels` | Check descriptions (`keep`/`edit`/`needs-writer`); additive closed-vocabulary topic plans; `labels.yml` or rule-0-guarded rename/create plans. |
| `banner`, `card`, `org-banner`, `org-tile`, `intro`, `footer` | Render dark-only surfaces and verify/emit the decision 18 footer. |
| `readme`, `lint`, `contact-sheet`, `doctor` | Non-destructive README scaffold/upgrade; SVG/README/banner/public-leak/prose checks; dark/light review sheets; R1–R11 coverage row and `--estate` intake. |
| `new` | Plans a repository from the template (`gh repo create` writer job), then runs `adopt` on it. |
| `adopt` | Phase 3 adoption jobs (settings, topics, labels, security baseline, UI checklist). An archived capture plans no jobs or change records, only a `pending` entry until re-captured inside the approved unarchive window. |
| `org`, `project`, `enterprise`, `content` | Estate org, Projects board, Enterprise (decision 24) and content/R10 command groups. |
| `account-chart`, `provenance` | Public-only account tree (`.mmd`, `.svg`, `.png`, `.md`, summary SVG); bounded recorded-output checks and stamps. |

## Decisions and Brand Rules

User decisions outranking `ct-std-v1` (full text: [references/decisions.md](references/decisions.md)): **12** repo icon at `assets/icon.png` (fallback to org mark or family wordmark); **13** hero banner opens every README; **18** exact CompleteTech LLC footer (only `<picture>`); **19** configurable dark master, never cropped; **21** one dark design per surface; **22** template Action calls `action.yml`; **23** orgs and Projects covered (copy, never delete); **24** Enterprise read-only. Precedence: schema defaults → `families.<family>` → `orgs.<Org>` → `.github/showcase.yml` (content only) → CLI flags. Brand colours/fonts live only in `references/brand.yaml` (no hex literals in `scripts/`).

## Resource Guide

| Resource | Role |
|---|---|
| [references/showcase-commands.md](references/showcase-commands.md) | Complete CLI synopsis, options, command table, exit codes and log codes. |
| [references/showcase-workflow.md](references/showcase-workflow.md) | Extended workflow, staged descriptions, sign-off exceptions, examples, lock/draft #215 note and permissions. |
| [references/org.md](references/org.md), [references/projects.md](references/projects.md) | `org` and `project` group guides. |
| [references/enterprise.md](references/enterprise.md), [references/content.md](references/content.md) | `enterprise` and `content` group guides. |
| [references/account-chart.md](references/account-chart.md) | Account tree capture, privacy, layout and rendering. |
| [references/provenance.md](references/provenance.md), [references/provenance.schema.json](references/provenance.schema.json) | Recorded-output evidence, credit and ledger boundaries. |
| [references/t3-signoff.md](references/t3-signoff.md), [references/t3-signoff.schema.json](references/t3-signoff.schema.json) | Co-owner sign-off record format and schema. |
| [references/brand-onboarding.md](references/brand-onboarding.md), [references/brand-boundaries.md](references/brand-boundaries.md) | Local brand onboarding and per-org legal wording. |
| [references/full-run-prompt.md](references/full-run-prompt.md) | Operator workflow for verified external estates. |
| [references/descriptions.md](references/descriptions.md), [references/topics.md](references/topics.md), [references/labels.md](references/labels.md) | Metadata check rules and templates. |
| [references/readme-variants.md](references/readme-variants.md), [references/banner-layout.md](references/banner-layout.md), [references/art-direction.md](references/art-direction.md), [references/svg-rules.md](references/svg-rules.md) | README, geometry, art direction and SVG rules. |
| [references/profile-readmes.md](references/profile-readmes.md), [references/orgs-and-projects.md](references/orgs-and-projects.md) | Profile READMEs, org `.github` and Projects rules. |
| [references/estate-standard.md](references/estate-standard.md), [references/constraints.md](references/constraints.md), [references/definition-of-done.md](references/definition-of-done.md), [references/decisions.md](references/decisions.md) | Standard summary, limits, DoD mapping and verbatim decisions. |
| [references/staged-descriptions.md](references/staged-descriptions.md), [references/formatters.md](references/formatters.md), [references/windows-testing.md](references/windows-testing.md) | Staged descriptions, target Prettier preflight and Windows portability. |
| `references/brand.yaml`, `references/brand.lock.json`, `references/standard/` | Brand data, stdlib lock and machine-readable standard rules. |
| `examples/`, `action.yml` | Synthetic Northwind fixtures and the composite GitHub Action. |
