# Showcase Command Reference

Detailed CLI synopsis, option lists, behavior notes, exit codes, and log codes for `scripts/showcase.py`. For the compact entry point, see [../SKILL.md](../SKILL.md); for step-by-step workflow explanations and examples, see [showcase-workflow.md](showcase-workflow.md).

Specialist guides cover the command groups in full:
[org.md](org.md) · [projects.md](projects.md) · [enterprise.md](enterprise.md) · [content.md](content.md) · [account-chart.md](account-chart.md) · [provenance.md](provenance.md) · [brand-onboarding.md](brand-onboarding.md) · [t3-signoff.md](t3-signoff.md) · [staged-descriptions.md](staged-descriptions.md) · [formatters.md](formatters.md)

## Global Synopsis

```text
python3 <skill-dir>/scripts/showcase.py [--config PATH] [--repo-dir DIR | --no-repo-dir] [--meta FILE] [--type TYPE] [--format json|text] [--quiet] [--allow-t3] [--t3-signoff-file PATH] [--version] <command> [options]

meta --from-gh OWNER/REPO [--out FILE] [--allow-t3]
fingerprint [--out-dir docs/images] [--github-output]
fonts [--check | --fetch]
config [--write-lock] [--crop]
brand add-family --name NAME --label TEXT --canvas HEX --ink HEX --accent HEX
    [--icon-ink HEX] [--icon-spark HEX] [--org ORG --tier TIER --display-name TEXT --footer yes|no|hold]
    [--mark PNG] [--write]
brand add-org --family FAMILY --org ORG --tier TIER --display-name TEXT --footer yes|no|hold [--mark PNG] [--write]
describe [--text TEXT] [--type TYPE] [--records FILE]
topics [--records FILE] [--gh] [--also-in ORG[,ORG] | --registry [FILE]]
labels --emit-yml
labels --plan [--references] [--records FILE] [--gh] [--jobs FILE] [--allow-hold]
banner [--out docs/images/banner.png] [--scale 2] [--icon PATH] [--subtitle TEXT]
       [--key-chip TEXT]... [--chip TEXT]... [--category TEXT] [--allow-unmeasured] [--allow-hold]
       [--allow-few-chips] [--png-budget 300000] [--description TEXT] [--format-generated]
card [--out docs/images/card.svg] [--png PATH] [--icon PATH] [--allow-unmeasured] [--allow-hold]
     [--description TEXT] [--key-chip TEXT]... [--chip TEXT]... [--format-generated]
org-banner --org OWNER --out PATH [--illustration PATH]
org-tile --org OWNER [--avatar PATH] [--illustration PATH] [--out PATH] [--png PATH]
intro (--profile CompleteDotTech | --org OWNER) [--name TEXT] [--eyebrow TEXT] [--tagline TEXT]
      [--chip key:TEXT] [--chip attr:TEXT]... [--mark PATH] [--height 320|360] [--static] [--out assets/intro.svg]
footer [--check README.md [--online]] [--org OWNER] [--raw]
readme [--mode auto|scaffold|upgrade|header] [--variant auto|A|B|C|D|E|F|G|H|I|J]
       [--write] [--diff] [--records FILE] [--bootstrap | --no-regroup] [--description TEXT]
       [--format-generated]
lint svg --kind intro|card|tile|plate|divider|chart FILE...
lint readme [README.md] [--variant auto]
lint banner [docs/images/banner.png]
lint all
lint public-leak FILE... [--denylist FILE | --meta-dir DIR] [--registry FILE] [--decisions FILE] [--org ORG[,ORG]]
lint prose [FILE...] [--text TEXT]... [--prose-kind text|description|tagline] [--preserved] [--allow WORD]...
contact-sheet INPUT... --out PATH [--mode grid|stack|avatar] [--tile W] [--cols N] [--gap 24]
              [--widths 1012,390] [--mask none|circle|rounded] [--labels] [--title TEXT]
contact-sheet --org OWNER --cross-surface --out PATH [--avatar PNG] [--banner PNG] [--card SVG|PNG] [--social PNG]
              [--org-banner JPG]
doctor [--format tsv|json|md] [--header] [--allow-unmeasured]
doctor --estate --meta-dir DIR [--registry FILE] [--template-dir DIR --checkouts DIR] [--out NEW_PROPOSALS.yaml]
new OWNER/NAME --type TYPE [--description TEXT] [--template OWNER/REPO] [--records FILE] [--jobs FILE] [--approval-id ID]
adopt OWNER/REPO [--records FILE] [--jobs FILE] [--approval-id ID]
enterprise snapshot-query --slug SLUG
enterprise discover
enterprise snapshot --slug SLUG [--out registry/enterprise.snapshot.json]
enterprise doctor|seat-check|plan --snapshot FILE [--baseline FILE] [--user LOGIN] [--records FILE] [--jobs FILE]
    doctor: [--registry FILE] [--approved FILE] [--approved-yaml FILE] [--actions FILE]
enterprise diff --baseline OLD --snapshot NEW
provenance check (OWNER/REPO | ORG | org:ORG | user:LOGIN | enterprise:SLUG) [--repo-dir DIR] [--out-dir DIR]
    [--snapshot FILE] [--offline] [--format json|text]
provenance check --from-file TARGETS.txt [--delay SEC] [--format json|text]
provenance stamp TARGET [--repo-dir DIR | --out-dir DIR] [--jobs FILE] [--changed auto|yes|no] [--force]
    [--propose-topic [--approval-id ID]] [--no-star-prompt] [--snapshot FILE] [--offline]
provenance star [--decline]
account-chart capture-query [LOGIN]
account-chart capture [LOGIN] --out FILE [--allow-hold]
account-chart render --snapshot FILE --out-dir DIR [--name account-chart] [--width 2400] [--scale 1|2|3|4]
    [--hide forks|archived]... [--show all-orgs|private-work|.github|external-forks]... [--allow-hold] [--static-summary]
    [--avatar PATH] [--no-png] [--mmdc [PATH]] [--mmdc-config FILE]
    [--registry FILE] [--decisions FILE] [--approved FILE] [--approved-yaml FILE] [--actions FILE] [--allow-t3]

org profile|about|pins|labels|health|doctor ORG [--registry FILE] [--meta-dir DIR] [--decisions FILE]
    [--approved FILE] [--approved-yaml FILE] [--actions FILE] [--allow-t3] [--jobs FILE]
    profile: [--out-dir DIR] [--render] [--banner PATH] [--lists FILE] [--email-approved] [--allow-unmeasured]
    pins: [--lists FILE] [--repo-ids FILE]      health/doctor: [--dot-github DIR]
    labels: [--repos-from-gh] [--checkouts DIR] [--dot-github DIR]
    doctor: [--snapshot FILE] [--avatar PATH] [--doctor-format tsv|json|md] [--header]
org profile --user CompleteDotTech [--registry FILE] [--meta-dir DIR] [--out-dir DIR] [--render] [--allow-t3]
project capture-query --owner OWNER --number N
project normalize --capture FILE [--rest-fields FILE] [--out FILE]
project lint --capture FILE --owner OWNER [--role org|template|estate] [--display-name TEXT]
project copy-plan --target ORG|@me [--role org|template|estate] [--source OWNER/N] [--copied FILE]
    [--workstreams FILE] [--repos OWNER/REPO,...] [--approval-id ID] [--files-dir DIR] [--no-status-update] [--jobs FILE]
    (stage 2 mutations are inline; --files-dir optionally writes view review snapshots)
project readme --capture FILE --owner OWNER [--out FILE]
project estate-plan [--copied FILE] [--user-id ID] [--source OWNER/N] [--jobs FILE]
content social [--out PATH] [--title TEXT] [--icon PATH] [--job] [--allow-unmeasured] [--allow-hold]
    [--description TEXT] [--key-chip TEXT]... [--chip TEXT]...
content icon prompt|normalize|check [--option A|B] [--glyph FILE] [--art-direction FILE] [--in PNG]
    [--ground auto|transparent|keep] [--ground-tolerance DE (0 to 12)] [--seed N] [--out PATH] [--preview PATH]
    [--strict] [--min-contrast RATIO] [--ocr]
content links [FILE...] [--readme-path PATH] [--base-ref REF] [--online] [--cache FILE] [--strict] [--diff]
content linguist [--min-share 0.02] [--language NAME]
content actions [--runs FILE] [--workflows FILE] [--pages FILE] [--changed PATH...] [--approval WORKFLOW=ID]
content images [FILE...] [--base-ref REF] [--approval-id ID] [--out-dir DIR] [--online]
content sidebar --facts FILE [--packages FILE]... [--current FILE] [--repo OWNER/REPO]
    every content action: [--report FILE] [--jobs FILE] [--registry FILE] [--approved FILE] [--approved-yaml FILE] [--actions FILE]
```

The social preview's contract name is `content social`. The legacy top-level `social-preview` remains only as a hidden, deprecated alias (same options, same output, logs `deprecated:social-preview (use content social)`) and is not documented as a command.

## Command Details

| Command | What it does | Writes |
|---|---|---|
| `meta` | Normalizes repository metadata from read-only `gh api` GETs and adds the detected type, variant and family. Stdlib only. A `--meta` file keeps every key a later check reads ([meta.schema.json](meta.schema.json)): `has_pages`, `size`, `template_repository` (the `full_name` GitHub records for a repository generated from a template) and `template_taglines` (visible template README taglines from creation and today) and `template_tagline_sources` (exact payloads for inheritance checks, captured by `--from-gh`), the About sidebar counts (`releases`, `deployments`, `packages`, `environments`), and the R10 evidence `uses_custom_og_image` (the captured GraphQL `usesCustomOpenGraphImage` is mapped to it; only a boolean counts, and two spellings that disagree leave R10 `unknown`). `--from-gh` makes no GraphQL call, so add the flag from the social preview job's read-only check. | `--out` |
| `fingerprint` | Hashes description, topics, visibility, license, language, icon, override file, skill version and brand config; reports `changed` against `docs/images/.showcase.json`. Stdlib only. | `$GITHUB_OUTPUT` with `--github-output` |
| `config` | Validates `brand.yaml` against its schema and checks the stdlib lock copy; `--write-lock` regenerates `brand.lock.json` after an edit. | `references/brand.lock.json` with `--write-lock` |
| `brand` | Scaffolds explicit local family and organization rows, validates palette contrast and schema, and preserves existing owner policies. Dry run by default; see [brand-onboarding.md](brand-onboarding.md). A new palette stays unmeasured and supplies no approval or legal wording. | Selected config and adjacent lock, optional copied mark, only with `--write` |
| `fonts` | `--check` verifies `assets/fonts/FONTS.json` sha256; `--fetch` downloads the pinned OFL fonts (ClawHub installs). | `assets/fonts/` with `--fetch` |
| `describe` | Runs D1–D8, V1, P1, B1 and X1 and answers `keep`, `edit` or `needs-writer`. | `--records` |
| `topics` | Runs the closed-vocabulary merge algorithm (brand, family, org membership, type, domain, tech; 10 public, 8 private). `--also-in ORG[,ORG]` (or `--registry`, which reads the repository's `also_in` from the private registry, read only, or an `also_in` list in the metadata) adds one org membership topic per cross-listing org from `org_topics` (never the home org's own). | `--records` |
| `labels` | Emits `labels.yml`, or plans renames before creates (never `--force`, never a delete) from the metadata's labels or, without them, a read-only GET of the live labels. `--plan` prints the `gh` argv and the `scripts/writer.py` jobs (the writer re-reads the live labels before applying); standalone users run the printed argv themselves after approving it. A rename is planned only after §6.4 rule 0: in the `--repo-dir` checkout, or, without one, when the metadata's complete file tree (`files_complete: true`) lists no file rule 0 reads; a repository without issue forms of its own is also checked against the owner's `.github` default forms (`--org-defaults` takes a checkout or its metadata JSON). Otherwise it is held (`needs-input:label-references`, `needs_checkout`; [labels.md](labels.md)). `--references` is a no-op kept for compatibility. The `org labels` gates apply: a family on hold is refused (exit 2) unless `--allow-hold`; a T3 owner is refused (exit 2, `t3-signoff`) until co-owner sign-off; AI-Ascension gets only the `dependencies` create or patch; `has_issues: false` repositories (except `.github`), forks, archived repositories, T2-R and romgenie answer `n/a`. With `--plan`, `--jobs`, `--records` or `--gh`, metadata without labels is never planned against: the live labels are read first (exit 4, `needs-input:gh`, when they cannot be). Job ids come from the operation, never its position. | `--records`, `--jobs` |
| `banner` | Renders the golden-layout hero PNG: navy grid canvas, icon card, eyebrow, slug, one-line subtitle, 2–4 chips, accent bar. Fewer than two chips exits 4 unless `--allow-few-chips` (result `incomplete`). | `--out`, sidecar under `docs/images/` |
| `card` | Renders the 400×160 repo card SVG (no `<text>`, lint must pass first) and an optional PNG preview; same eyebrow and chip order as the banner. | `--out`, `--png` |
| `org-banner` | Renders the 1600×400 org profile banner JPG (STANDARD §9.5). | `--out` |
| `org-tile` | Renders the 400×160 org tile for profile directories. | `--out`, `--png` |
| `intro` | Renders the profile intro (animated only for the personal profile and T1 flagship orgs; `.still` reduced-motion frame). | `--out` |
| `footer` | Prints the decision 18 footer using the published masters in this skill's `assets/brand/`, between `showcase:footer` markers, or checks that the README ends with it; `--check --online` also HEADs both raw logo URLs and fails (`fail:offline`) unless both return 200 (the Phase 4.0 hard gate). `--org OWNER` answers `exempt`, `exempt:footer` or `hold` for an org outside the footer's scope; for the watching org, `--check` still reads the README (its `.github` gets the footer, and `--org` cannot tell it from a fork). | stdout |
| `readme` | Scaffolds, upgrades or refreshes the header marker blocks; never drops a line (multiset check). `--bootstrap` fills a template body only while its marker's sha256 still matches (a person's edit makes the block theirs). | `README.md` with `--write`; `CONTRIBUTING.md` with `--bootstrap` |
| `lint` | SVG rules, README rules (R7 plus decisions 13 and 18; the destination and title of an inline link are literal text, never an image, and a comment opener inside a complete HTML tag is text) and banner PNG checks; `public-leak` checks any public file the run writes against the estate's private set (private slugs and names under every login of the owner, members-only pins, internal notes from the org rows, the registry's top-level notes and `judge_changes` and the profile's internal keys; OPS-03), reading the private registry and `--meta-dir`, or using registry-free `--denylist FILE` with one literal name per UTF-8 line (case-insensitive; output reports line numbers without matched text); `prose` runs the CQ-17 checks on text the run writes (§1.2 brand strings, no emoji, no placeholders, the §4.1 formula for descriptions and taglines, typos when the optional `codespell` is installed; `--preserved` text only warns). | nothing |
| `contact-sheet` | Lays outputs out the way GitHub shows them, on `#0d1117` and `#ffffff` (proofing surfaces, not asset variants). `--org ORG --cross-surface` is the G4 gate: the org avatar at 32 px, a hero banner, a repo card, the social preview and the org banner on one labelled sheet; a missing surface is logged `needs-input:cross-surface:<surface>` (result `incomplete`). | `PATH.on-github-dark.png`, `PATH.on-github-light.png` |
| `doctor` | Prints the definition-of-done row: `R1`–`R11`, `banner`, `icon`, `card`, `footer`, `done`, `skill_complete` and `owner_pending`. No network. `--estate` classifies every repository in `--meta-dir` that `registry/estate.yaml` does not list with `decisions/POLICY.md` (`keep`, `move`, `archive`, `delete`, `merge`, `rename`, `rename-default-branch`; never acted on) and diffs the template-managed files of template-born checkouts against the current template (bump PRs are proposals). | `--out` (merges its own entries into `NEW_PROPOSALS.yaml`; others stay) |
| `new` | Plans a repository from the template: the `gh repo create OWNER/NAME --template CompleteTech-LLC/completetech-repo-template --private` writer job, then `adopt` on it (naming N1–N4 and the §5.4 type are checked first; the watching org, placeholder orgs and refused owners exit 2). | `--records`, `--jobs` |
| `adopt` | What "Use this template" does not carry, as Phase 3 change records and writer jobs: the §10.1 settings (wiki, Projects and Discussions only after their reads), the §5.6 topics, the §6 label passes, private vulnerability reporting and Dependabot alerts on public non-forks, plus a UI checklist (social preview upload job, About sidebar). An archived capture plans no jobs or change records, only a `pending` entry: re-capture the metadata inside the approved unarchive window, then adopt again. Metadata from `--meta`, else read-only `gh api` GETs. A family on hold (`hold: true`) is refused (exit 2). | `--records`, `--jobs` |
| `enterprise` | Decision 24: `snapshot-query` prints the validated read queries; `discover` and `snapshot` run read-only GraphQL queries; `doctor` (E1–E14), `seat-check`, `diff` and `plan` (change records and writer jobs) work offline on snapshots against [enterprise.yaml](enterprise.yaml). | `--out`, `--records`, `--jobs` |
| `account-chart` | One account as a tree: its own repositories, each enterprise it owns or belongs to, each organization (inside or outside an enterprise) and every public repository of each. `capture-query` prints the read-only GraphQL reads; `capture` runs them (the signed-in account by default; enterprises and roles are reported for the viewer only) and writes an `account-chart/v1` snapshot that names public repositories only: private and internal repositories are counted (`all` minus `public`), never named. `render` works offline on the snapshot: excluded owners are left out (`exempt:<login>`), T3 orgs wait for `--allow-t3` and a valid record (`t3-signoff:<login>`, per repository inside a granted org), HOLD orgs (and the `chart.hold` list in `brand.yaml`) are left out entirely unless `--allow-hold` (`hold:<login>`), exposure-flagged repositories are withheld unnamed, and orgs without a brand row render neutral (`needs-input:org-row:<login>`). By default it shows public work only: an organization with no public repository to show is left off (`no-public:<login>`; never one whose capture is incomplete), and the 'private work' pill with the private counts, repositories named `.github` and forks of repositories outside the account (their `parent`) are left out; `--show all-orgs`, `--show private-work`, `--show .github` and `--show external-forks` bring each back. Pills show the stars of non-fork repositories with more than 10, and the legend is a colour key with each language's share of the code (forks excluded); both are user decisions beside S16. It writes `NAME.mmd` (a themed Mermaid `flowchart LR`), `NAME.svg` (the dark compositor tree, `lint svg --kind chart`), `NAME.png` (the same scene at `--scale`, 2x by default), `NAME.md` (the README block: the image, the counts the image leaves out, and every repository as a link) and `NAME-summary.svg` (the closing visual in the profile intro's design: the code's languages as an animated bar and key, `lint svg --kind intro`; `--static-summary` without motion). `--mmdc` also draws the Mermaid source with mermaid-cli (optional, not byte-deterministic). | `--out` (capture), `--out-dir` (render) |
| `org` | Decisions 5, 8, 9, 14, 15, 18, 20 and 23: the org profile README from the registry's public slice (leak-checked), the personal CompleteDotTech README with `profile --user` (kit order, leak-checked against the whole estate), About payload, pin and star List plan, label jobs for every repository homed in the org, `.github` health cells, and the O-check row. | `--out-dir` (profile only, after the leak check; an existing hand-made profile also needs a `profile-retemplate` approval), `--jobs` |
| `project` | Decision 23, STANDARD §13: capture query, template spec, board lint (O10), two-stage copy plan (structure only, nothing deleted, mutations inline), board README, and the private Estate board. | `--out`, `--files-dir`, `--jobs` |
| `provenance` | Checks bounded recorded output evidence; records a local capture or prepares a pending writer job. Separate doctor provenance rows do not alter their existing done verdicts. | Stamp: explicitly selected checkout/export or private Enterprise registry; `--jobs`; operator ledger only for verified local captures |
| `content` | Audit gaps CQ-04, RP-09 (links), RP-07, CQ-08 (language bar), RP-06, RP-01, CQ-13 (Actions), RP-03, RP-10 (images), RP-05 (sidebar), RT-04 (repo icon) and R10 (`content social`: the 1280×640 repository social preview, STANDARD §9.5, in the same family design, plus with `--job` its browser upload job). | `--report`, `--jobs`, `--out`, `--out-dir`, `--preview`, `--cache` |

## Option & Gate Notes

- **`--type`:** replaces type detection with a §5.4 type (logged `type-override:<type>`). Use it when the available evidence supports an explicit type, including after reviewing a low-confidence suggestion. Without a tree, the type is provisional (`needs-input:file-tree`); a README link to a root `SKILL.md` still counts as rule 5. Mobile apps (rule 13) use the mobile section list in `readme-variants.yaml` for README scaffold, bootstrap, upgrade and lint while variant B is in use. Install and Platforms are required. An explicit different variant uses that variant's section list.
- **`lint readme` and `lint all`:** refuse excluded, hold and T3 owners like every other repository command. `lint all` fails an applicable banner or card that is missing; an exempt one is linted only if it exists. Forks outside the watching org, backups, archived and `.github` repositories need the banner (they have no card); a preserve-list README is exempt from the banner only when review q57 `pres` is "Leave them unchanged".
- **Subtitles and chips:** `banner` accepts a nonblank, single-line `--subtitle` or configured `subtitle:` when the captured description is empty, and logs `description-missing` so that metadata work remains visible. A blank selected subtitle returns `needs-input:subtitle`; a valid CLI subtitle takes precedence over an unused blank config value. `card` and `content social` accept repeatable `--key-chip` and `--chip` with the same validation and ordering as the banner. The combined selected row supports at most four facts, including configured or inferred keys: supplied attributes that exceed that count are rejected rather than trimmed. Selected configured and CLI chips that cannot fit return `art-fail`; only automatically derived facts retain their priority-based selection. The deprecated social alias accepts the same inputs.
- **Banner refusals and exemptions:** a watching-org fork returns `exempt` and writes nothing; the watching org's `.github` gets the banner and icon like any `.github`; another watching-org repository that is not a fork is refused (exit 2, `hold:watching-non-fork`) until decided, then `--allow-hold`; `CompleteDotTech/CompleteDotTech` (it opens with the intro) and a placeholder org's `.github` return `exempt:*`. Every other repository gets the hero banner (decisions 12, 13 and 18): forks outside the watching org (G), backups and archived repositories (H) and `.github` repositories (J) included, while `card` returns `exempt:no-card` for forks, backups and `.github`. AI-Ascension (`banner: keep-existing`) gets the hero in its own palette above its existing banner (q57 `aia` and `pres` defaults) and returns `exempt:keep-existing` only when `readme.preserve_banner` is `unchanged`; TouchedByAnAgent (`hold: true`) needs `--allow-hold`; families marked `measured: false` need `--allow-unmeasured` (otherwise exit 4, `needs-input:palette-v1.1`).

## Exit Codes and Output Shapes

| Exit | Meaning |
|---|---|
| 0 | ok, including `warn`, `incomplete` and `n/a` |
| 1 | a check failed |
| 2 | usage or config error, or an excluded, hold or T3 owner |
| 3 | `art-fail`: text does not fit the fixed size ladder, or the PNG budget cannot be met |
| 4 | `needs-input` blocks a generator (for example an empty description) |

Checks (`describe`, `topics`, `labels`, `readme`, `footer`, `meta`, `fingerprint`, `config`) print one JSON object with `command`, `owner`, `repo`, `result` and `logs[]`; `lint` prints one JSON line per file; `org`, `project`, `enterprise` and `content` print one JSON object with `action` (`org doctor --doctor-format tsv|md` prints a row). Generators (`banner`, `card`, `org-banner`, `org-tile`, `intro`, `contact-sheet`) print a short text summary by default; pass the global `--format json` (before the command) for the same JSON object. `doctor` prints a TSV row (`--format json|md` after `doctor`). In text mode a refusal goes to stderr.

## Log Codes

Standard log codes include: `needs-input:<detail>`, `art-fail`, `topics-short`, `label-conflict`, `label-referenced`, `label-rewrite-first`, `needs-input:label-references` (a rename held because §6.4 rule 0 needs a checkout: re-plan with `--repo-dir`), `readme-shrink`, `dead-link`, `exempt`, `hold`, `t3-signoff`, `archived`, plus `needs-input:metadata` (a failed metadata capture, exit 4), `needs-input:file-tree` (no checkout and no tree in the metadata, so the type is provisional), `needs-input:visibility`, `needs-input:license` (no captured SPDX), `needs-input:license-file` / `needs-input:licensing-file` (missing supporting references), `needs-input:license-policy` (configured README policy needs owner reconciliation; factual SPDX and authored text are retained), `needs-input:banner-chips` (fewer than two chips), `needs-input:key-chip` (no gold chip: the type category would repeat the eyebrow), `needs-input:subtitle` (no one-line subtitle: add `subtitle:`), `type-override:<type>`, `type-config:<type>` (from `.github/showcase.yml`), `type-suggestion:<type>:<reason>:override-key=type` (a low-confidence type, reason `dataset-near-threshold`, `docs-only`, `file-tree-unknown` or `file-tree-incomplete`: review it and set `type:` in `.github/showcase.yml` for target commands, or pass `--type` including for `meta`; see [topics.md](topics.md) rules 24-25) and `bootstrap:edited`.
