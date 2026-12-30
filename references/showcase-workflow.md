# Showcase Workflow Reference

Extended workflow guidance, examples, local exceptions, brand/lock rules, and runtime boundaries for `github-showcase-skill`. For the compact entry point, see [../SKILL.md](../SKILL.md); for full CLI options and log codes, see [showcase-commands.md](showcase-commands.md).

## Install and Quick Start

System Python on Ubuntu 24.04, Debian 12 and Homebrew refuses `pip install` ("externally managed environment"). Use a virtual environment (or `uv`):

```bash
python3 -m venv .venv && . .venv/bin/activate      # or: uv venv && . .venv/bin/activate
python -m pip install -r <skill-dir>/requirements.txt  # or: uv pip install -r <skill-dir>/requirements.txt
```

Run every command **from inside the target repository's checkout**, with the skill's script by path: `python3 <skill-dir>/scripts/showcase.py ...`. With `--meta`, the checkout must be the repository the metadata describes (its `origin` is compared); otherwise pass `--repo-dir DIR` or `--no-repo-dir`. A missing `--repo-dir` exits 2, and default outputs (`docs/images/...`) are always written inside the target checkout, never into the current directory or the skill.

```bash
cd ../agentic-email-skill                               # the target checkout
S=<skill-dir>/scripts/showcase.py
python3 $S meta --from-gh CompleteTech-Skills/agentic-email-skill --out /tmp/meta.json
python3 $S --meta /tmp/meta.json describe
python3 $S --meta /tmp/meta.json banner                 # writes docs/images/banner.png in this checkout
python3 $S --meta /tmp/meta.json doctor --header
```

## Extended Core Workflow

| Step | Command | Gate & Detail |
|---|---|---|
| 1 | `meta --from-gh OWNER/REPO --out meta.json`, or pass an existing `--meta` file. It also records `pushed_at` and `last_substantive_commit` (CQ-16: the newest default-branch commit whose message does not match `ct-std-v1\|showcase banner and card\|\[skip ci\]`) | Refused owners stop here (exit 2); T3 owners pass only with `--allow-t3`, after an approved `t3-metadata` or `t3-signoff` row. `--allow-t3` also needs, by default, a valid, unexpired record in the private estate file `<estate root>/decisions/t3-signoffs.yaml` (or the file named by the global `--t3-signoff-file PATH` / `SHOWCASE_T3_SIGNOFF_FILE`, which overrides it), in the format of [t3-signoff.md](t3-signoff.md) (`id`, `owner`, `repos`, `approved`, `approver`, `approved_on`, `expires`, optional `note`), else exit 2 with `t3-signoff:no-file|missing|invalid|expired|scope|revoked` (`no-file` names the resolved path; the tool never creates the file). Watching-org forks get metadata only. Archived repositories are in scope (decision 6): the orchestrator unarchives, polishes and re-archives them. |
| 1a | `provenance check TARGET --offline --format json` | Compare bounded recorded outputs after eligibility, metadata and checkout identity are established. `changed[]` is reasons, `missing[]` is missing evidence, and `rerun[]` is source-relative paths. Every result has `skip: false`: no stamp replaces doctor, lint, art review or writer verification. See [provenance.md](provenance.md). |
| 2 | `describe` | `keep`, `edit` (smallest passing edit, in `proposed`) or `needs-writer`. On `needs-writer`, write the sentence yourself from the template in [descriptions.md](descriptions.md) and the repository's facts, then re-run `describe --text "..."` until it answers `keep`. The tool never composes it. |
| 3 | `topics`, `labels --plan` | Proposals only. Add `--records FILE` to emit change records, `--gh` to print the exact `gh` commands. |
| 4 | Apply approved description and topics on GitHub (writer), or write them into `meta.json` | Before any art: the banner subtitle, the card and the README tagline come from the description, so rendering first breaks R2 (tagline equals description) the moment the writer applies the new one. |
| 5 | `banner`, then `card` (and `content social`) | `art-fail` (exit 3) writes nothing. `needs-input` (exit 4) names the missing fact, including fewer than two fact chips (`needs-input:banner-chips`; add `chips:` to `.github/showcase.yml` or pass `--key-chip`/`--chip`). |
| 6 | `readme`, then `readme --write` | Dry run prints a unified diff first. `readme-shrink` (exit 1) writes nothing. Variant J generates a GitHub-profile type badge and a license badge when the license is known; a whitespace-preserving content digest (also used for the migration `replaces=` identity) distinguishes generated rows that refresh from authored badge blocks that remain for linting. Template recognition normalizes only line endings and separator newlines, so an indented, tab-prefixed or trailing-space copy of the inherited type row is authored and is never replaced. README lint reads link titles to the end of their block (a heading, list item or fence ends one; a soft line break does not), accepts reference definition labels across a soft line break, and keeps the residual columns of a tab that crosses a list content column (four make code, not a definition). A parenthesized link title that holds an unescaped `(` is no title (the link is invalid, so an image inside it renders and is checked; escaped parentheses stay valid), and an ordered-list marker other than `1.` does not interrupt a multiline image alt or label outside a list (a sibling item of an enclosing list still does). |
| 7 | `footer --check README.md`, `lint all` | Every applicable check passes; `incomplete` is allowed for logged `needs-input` omissions. |
| 8 | `doctor --header` | One coverage row with `skill_complete` for locally generated surfaces and `owner_pending` listing unresolved owner-controlled cells. `--allow-unmeasured` is accepted for CLI consistency; it does not relax the checks on existing outputs. `done` only when every applicable cell is `pass`, `warn`, `incomplete` or `n/a`, and the banner has two to four chips. |
| 9 | `contact-sheet` | A human (or an independent verifier) views the set on both GitHub page colours before rollout. Pass PNGs: `card --png`, `org-tile --png` previews, or install the optional `resvg_py` (`../requirements-preview.txt`) so SVG inputs (the intro's static frame) render too; otherwise an SVG input exits 2. |
| 10 | `provenance stamp OWNER/REPO --repo-dir . --offline` (or a pending `--jobs FILE` proposal without a checkout) | Record available evidence after the other changes. Unchanged fresh or incomplete captures write nothing. Only verified local captures count in the operator ledger; incomplete captures and writer proposals never certify completed work. |

### Staged Descriptions

`banner`, `card`, `content social` and `readme` accept `--description TEXT` to render a proposed sentence without editing the captured metadata or GitHub. Each reports `staged-description`; written outputs record the text and hashes per output in `docs/images/.showcase.json` (beside external outputs and private social previews). `doctor` fails R2 and logs `description-drift:readme` when the managed tagline differs from the captured live description. See [staged-descriptions.md](staged-descriptions.md) for dry runs and provenance.

### Provenance, Credit and the Operator Ledger

See [provenance.md](provenance.md) for bounded freshness, stamp locations, queue/identity boundaries and the complete result contract. A stamp checks explicitly recorded outputs against supplied captures, never whole-workflow or live publication completion. Configured credit goes immediately before the unchanged final decision-18 footer. Unknown or authored credit is preserved by atomic refusal. Only verified local captures enter the private operator ledger; offline mode guarantees zero network, and non-TTY, CI, JSON, quiet and opt-out modes suppress the optional star line. No environment variable bypasses non-TTY silence.

### Who Applies GitHub Changes

Under the estate orchestrator, every proposal (description, topics, labels, README) goes to its single writer queue as change records. Used standalone, with no orchestrator: show the user the `--gh` command lines (or the `argv` of `labels --plan`) and the README diff; the user runs them after approving that repository's changes. The skill itself never runs a write.

## Co-owner Sign-off (`--allow-t3`) and Local Exceptions

`--allow-t3` is a global option placed before the command (`python3 $S --allow-t3 --meta meta.json banner`). It applies to every repository command, generator, `lint` and the `org`, `project` and `content` groups, not only `meta`; `meta`, `org` and `project` also accept it after the command name. Pass it only for one explicitly approved invocation, after an approved `t3-metadata` or `t3-signoff` row. Without it, gated commands refuse a T3 owner (Pick-Your-AI, Jevelopers-neatHack-2026): exit 2, result `refused`, log `t3-signoff`.

Local exceptions that do not refuse a T3 owner without `--allow-t3`:
- Repository `doctor` always admits T3 owners (`allow_t3=True`; it still refuses excluded owners with log `exempt` and HOLD owners with log `hold`). It holds R7 unless `--allow-t3` is passed and a valid sign-off record covers the owner and repository, in which case R7 is evaluated normally. Because `doctor` is read-only, it logs no `t3-signoff` code, and it adds a trailing `signoff_id` column after `skill_complete` and `owner_pending` only when `--allow-t3` is passed.
- Local `meta` (without `--from-gh`) only normalizes a local file and never checks eligibility.
- `fingerprint` never checks the owner.
- Org actions `about`, `pins`, `health` and `doctor` admit a HOLD org with or without the flag (`allow_hold`), so the HOLD refusal does not apply to them.

With `--allow-t3`, excluded owners (log `exempt`) and HOLD owners (log `hold`) are still refused by gated repository commands and generators; the flag lifts only the T3 refusal. It holds for one invocation only and is never read from a config file or environment (only the record-file path `SHOWCASE_T3_SIGNOFF_FILE` is).

Sign-off enforcement is on by default with no opt-out: `--allow-t3` is honoured only while a valid, unexpired record covers the owner and repository, otherwise exit 2 with `t3-signoff:no-file`, `t3-signoff:missing`, `t3-signoff:expired`, `t3-signoff:scope`, `t3-signoff:revoked`, or `t3-signoff:invalid`. Record rules:
- The canonical private path is `<estate root>/decisions/t3-signoffs.yaml` (estate root: `SHOWCASE_ESTATE_ROOT`, else the skill's parent bundle), resolved in order `--t3-signoff-file`, `SHOWCASE_T3_SIGNOFF_FILE`, then that default. The file is read, never copied or created.
- Schema: [t3-signoff.schema.json](t3-signoff.schema.json). `expires` is optional (absent means no expiry). Dates in the future or expiring before `approved_on`, malformed `repos` (even beside a valid unrelated grant), and duplicate record ids are `t3-signoff:invalid`.
- A later or same-day `approved: false` record vetoes the grant for every repository the withdrawal covers (bare name or `OWNER/NAME` under the owner or any alias). A malformed withdrawal that could cover the request fails closed as `t3-signoff:invalid`.
- Owner-wide `org profile` and `org pins` repeat the check per repository, omitting or holding withdrawn repositories (`t3-signoff:<code>:<login>/<repo>`) while keeping authorized ones. `org profile` additionally requires sign-off for `OWNER/.github`; a `.github`-scoped withdrawal holds the profile (`t3-signoff:<code>:OWNER/.github`) without writing or modifying existing README/`data.json`.
- `project estate-plan` and direct `project copy-plan --role estate` check captured Org options by both description (`T3: <login>`) and option name independently. Missing/withdrawn records hold the Org option update and README (`t3-signoff:<code>:<login>`). Retained options merge their granting `signoff_id` onto both mutations.
- Writer jobs carry `signoff_id` only (`approval_id` stays reserved for `decisions/APPROVED_ACTIONS.yaml`). Change records carry `signoff_id`. Transfer-target holds apply only when `--allow-t3` is passed.

## Orgs, Projects, the Enterprise and Content

### UTF-8 and Windows Test Portability

CLI stdout and stderr use UTF-8, including redirected Windows output, raw footer markup, JSON, help and errors. Decode captured CLI output as UTF-8; JSON keeps Unicode characters without ASCII escaping. Existing stream error handlers are preserved, so diagnostics can still escape undecodable filenames. No `PYTHONIOENCODING` workaround is needed. The Action summary and quality validator also decode CLI results as UTF-8.

Contributor tests also decode CLI captures and Markdown fixtures as UTF-8. Action shell tests use Git Bash on Windows and an explicit `requires_bash` dependency marker; see [windows-testing.md](windows-testing.md) for setup and triage.

### Examples

```bash
S=<skill-dir>/scripts/showcase.py
SHOWCASE_ESTATE_ROOT=<skill-dir>/examples/estate python3 $S org profile Northwind-Trading-Co --meta-dir <skill-dir>/examples/estate/meta
python3 $S project copy-plan --target CompleteTech-Skills --source CompleteTech-LLC/7 --jobs jobs.jsonl
python3 $S enterprise plan --snapshot registry/enterprise.snapshot.json --jobs jobs.jsonl
python3 $S --meta meta.json content links --base-ref origin/main --diff     # inside the target checkout
```

### `content icon` Art Direction

`content icon` defaults to the installed skill's [art-direction.md](art-direction.md), including a repository glyph template for option A and the illustration template for option B. Palette values come from `brand.yaml`. The prompt asks for one image and asserts no seed; pass `--seed N` to request one (recorded in the prompt and its provenance line, otherwise "not supported"). The glyph `size_class` is `WIDE`, `TALL`, `SQUARE` or `DIAGONAL` (case-insensitive); anything else stays `needs-writer` and the result lists the four values with their meanings. Use `--art-direction FILE` to select another file; relative paths use the current directory, and missing files report `needs-input:art-direction` with the selected path. Older custom configs without `icon_ink`/`icon_spark` keep normalization and checks available (family-ink QA is skipped with `needs-input:icon-palette`). Option A glyph prompts require those tokens (exit 4 if missing); option B illustration prompts do not.

### Additive Topic Plans

`topics` preserves authored topics in their existing order. Possible cleanup is listed as `review-remove:<topic>` for review, never included in the removal proposal. An owner can extend its local `orgs.<Org>.topics_extra` vocabulary in `brand.yaml`; only lowercase GitHub topic strings of 1–50 letters, digits or hyphens are accepted. Capacity conflicts remain `needs-input:topics-capacity`. Invalid or private-banned topics hold the mutation proposal with `needs-review:topic-safety`; `--gh`, change records and adopt jobs are withheld until that input is corrected. `doctor` keeps capacity/safety failures visible and reports cleanup-only differences as warnings.

### Registry-Free Labels

Run `org labels ORG --repos-from-gh --jobs jobs.jsonl` to list all repositories visible to the authenticated GitHub account and capture their labels and file trees. It emits plans only. Rewrite the org `.github` default issue forms first, plan/apply that repository's label changes through the approved writer, then re-plan member repositories. Use `--checkouts DIR --dot-github DIR/ORG/.github` with verified GitHub-origin checkouts stored as `DIR/ORG/REPO` to release safe renames after those content changes; missing checkouts or unknown reference files keep renames held. Git-index and captured reference files must be present before a checkout is trusted, so sparse exclusions and local deletions cannot bypass the guard. Held renames make the plan `incomplete`; affected repository rows report `needs-input`, retain the held operation, and include `rewrite_first` file/line details when references must change. Forks, archived repositories and disabled-Issues members retain their existing exemptions. Do not combine this mode with registry, metadata or decision inputs. See [org.md](org.md) for the ordered workflow.

## Brand Data, Lock Behavior and Draft #215

- `brand.yaml` is the single place for colours, fonts, logo paths, eyebrows, company labels, footer strings and per-org rows. A hex colour literal in `scripts/` fails the quality gate.
- Precedence: schema defaults, then `families.<family>`, then `orgs.<Org>`, then the repository's `.github/showcase.yml`, then CLI flags. Repository files and flags change **content** only (icon, subtitle, chips, category, variant); colours and fonts are never overridable.
- Icon on the banner card and the card tile, first match wins: `--icon`, `.github/showcase.yml` `icon`, then `assets/icon.png`, then the org mark (`assets/orgs/<Org>/mark.png`), then a family fallback: the light CompleteTech logo for CompleteTech orgs (`mark_light` in icon boxes under 200 px), and for every other family its display name typeset in the family font on the family plate. A T2 surface never carries the CompleteTech logo.
- An icon that brings its own opaque ground (four corners alike) fills the card with that ground and is drawn full-bleed, so there is never a plate inside a plate; dark plates get a 2 px accent edge. jevplay-games icons are scaled nearest-neighbour at an integer factor.
- `.github/showcase.yml` may carry `type:` (a §5.4 type for a repository whose code has not landed) and `for: OWNER/REPO` (any login of the org, the name in any case, or the slug an approved rename or transfer gives it; the overrides apply only to that repository, so a template's own chips and subtitle never reach the repositories created from it).
- Navy surfaces (intro, org tile) use the selected dark master or `mark-dark.png` when committed. Marks are never cropped, masked or recoloured.
- `readme:` holds the review-page answers that shape README scaffolding, at their defaults: `nav_first: false` (q57 `nav`), `preserve_banner: above` (q57 `pres`) and `fork_readme: note` (q27). Change a value only after the user's answer, then run `config --write-lock`.
- **Lock behavior:** `config` validates `references/brand.yaml` against `references/brand.schema.json` and verifies the stdlib lock copy `references/brand.lock.json` is in sync. Regenerate the lock with `python3 scripts/showcase.py config --write-lock`. Any coordination around draft #215 is separate and not implemented here; current lock validation and `--write-lock` behavior remain unchanged.

## Target Formatter and Validator Preflight

`doctor --format json` reports the target repository's formatter configuration and declared validators in `tooling`, with each command marked `not run`. `readme --format-generated`, `banner --format-generated`, and `card --format-generated` opt into the installed, pinned target Prettier before writing generated text. Missing, unpinned or incompatible tooling returns `needs-input:formatter`; discovered commands are never run. README preservation still applies after formatting. See [formatters.md](formatters.md).

## Shipped Resources, Generated Outputs and External Writer Paths

| Category | Paths | Notes |
|---|---|---|
| Shipped resources | `SKILL.md`, `references/`, `scripts/`, `assets/`, `examples/`, `../action.yml` | Committed skill package; read only during normal runs (except `config --write-lock`, `fonts --fetch`, or `brand ... --write` targeting an explicitly selected config root). |
| Generated outputs | `--out`, `--png`, `--records`, `--jobs`, `--report`, `--out-dir`, `--files-dir`, `--preview`, `--cache`; README marker blocks and `docs/images/*` with `--write`; `CONTRIBUTING.md` owner tokens with `--bootstrap`; `assets/icon.png` default for `content icon normalize` | Written only to the selected target checkout or explicit output paths; never inside the skill directory by default. |
| External writer paths | `scripts/writer.py` jobs (JSON lines in `--jobs FILE`), change records (`--records FILE`), printed `gh` argv | Applied outside this skill by the estate orchestrator's serialized writer queue (with `decisions/APPROVED_ACTIONS.yaml` approval checks) or by the operator after approving the proposal. |
| Local operator state | `state.json` in `$SHOWCASE_STATE_DIR`, `%APPDATA%\github-showcase-skill` or `~/.config/github-showcase-skill` | Run count and optional star prompt answer only; no target names, no network writes. |

## Runtime Permissions and Network Boundary

| Area | Runtime behavior |
|---|---|
| Execution | Runs the local Python entry point `scripts/showcase.py` (and `scripts/action_commit.sh`, `scripts/action_prepare.py` inside the Action only). |
| Reads | The target repository directory (`--repo-dir`), a metadata JSON (`--meta`) or directory (`--meta-dir`), `references/` and `assets/`; for the `org`, `project` and `content` groups and `account-chart` also the estate registry and the approval files (`--registry`, `--approved`, `--approved-yaml`, `--actions`, `--decisions`, or the bundle beside the skill), read only and never copied; `account-chart render` reads its `--snapshot` and optional `--avatar`. |
| Writes | Only the selected output paths above, plus `brand ... --write` (config, adjacent lock and optional mark beneath that config's root), `provenance stamp` (`--repo-dir`/`--out-dir`), and the operator's local run ledger outside CI for verified local captures. |
| Network | None by default. `meta --from-gh`, `labels --plan` and `adopt` without metadata, and opt-in `org labels --repos-from-gh` run read-only `gh api` GETs; `enterprise discover`, `enterprise snapshot` and `account-chart capture` run read-only `gh api graphql` queries; `account-chart render --mmdc` runs local mermaid-cli; `content links --online` and `content images --online` make cached, rate-limited HEAD/GET requests to linked hosts and read-only `gh api` GETs; `fonts --fetch` downloads pinned fonts over HTTPS; `footer --check --online` sends one HEAD to each decision 18 logo URL on `raw.githubusercontent.com`; `provenance check`/`stamp` without `--offline` run read-only `gh api` GETs; and only in an online interactive text invocation from the fifth verified local capture does the star check send one read-only `gh api user/starred/...` GET. |

Not included: no GitHub writes (no `gh` write verbs, no `git push`, no settings/labels/topics/description changes); no credential reading (`gh` uses its own authentication); no telemetry; no schedules, privilege escalation or deletes. The composite Action in [../action.yml](../action.yml) is the only component that pushes, and only into the repository it runs in.
