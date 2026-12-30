# AGENT.md

Guidance for coding agents that work on this repository. Read this file before you change anything.

## What this repository is

This repository is a customer-facing plugin for Claude Code, Codex, and Grok Build (formerly
Cursor). Config paths keep the Cursor name. The plugin onboards a customer's own
codebase onto OneSignal. The plugin ships skills (Markdown playbooks), deterministic Python
scripts, and reference documents. The plugin contains no build step and no application code.

Two audiences read this repository:

- **Customers' agents** run the skills against customer repositories.
- **The OneSignal Engineering team** edits the skills, scripts, and references.

`README.md` is the customer-facing document. Keep it current when your change affects what
it describes. Roadmap and planning notes live in the internal project tracker, not in this
repository.

## Repository layout

| Path | Contents |
|------|----------|
| `skills/<name>/SKILL.md` | One skill per directory. Frontmatter holds `name` and `description`. Supporting docs sit beside the `SKILL.md`. |
| `skills/setup/assets/` | Integration templates per platform. Every SDK API call in a template was validated against SDK source. |
| `references/` | Shared contracts and verified facts. Skills link to them with relative paths. |
| `scripts/` | Deterministic helpers: version resolution, platform detection, secret scan, structural verification, checkpoint transport. Three files are development tooling and never ship in the OpenAI directory bundle: `compile_check_ios.sh`, `package_directory_bundle.py`, and `validate_cursor_plugin.py`. |
| `.claude-plugin/plugin.json` | Plugin manifest. The `version` field controls when Claude Code pulls updates. |
| `.claude-plugin/marketplace.json` | Marketplace catalog. This repository is its own marketplace, named `onesignal`. |
| `.codex-plugin/plugin.json` | Codex manifest. The `name` is the skill namespace in Codex (`onesignal:setup` on a marketplace install). The `interface` block holds the listing copy, legal URLs, and brand assets. The directory bundle ships a copy under the directory's own plugin name. |
| `.cursor-plugin/plugin.json` | Grok Build manifest. The `name` must stay `onesignal`, the identity of the published listing. It declares explicit paths for skills, rules, commands, and `.mcp.json`. The host looks for `mcp.json` by default, so the `mcpServers` path is required. |
| `.cursor-plugin/marketplace.json` | Grok Build marketplace catalog with one entry. `source` is `.`, the repository root. |
| `cursor/` | Components for Grok Build only: the `onesignal-setup` skill (plugin installation and MCP sign-in), 3 commands, and the always-on safety rule. |
| `assets/` | Brand assets for the listings. The files come from the official OneSignal media kit. `composer-icon.svg` is the media-kit logomark on a white disc. The Codex manifest has no dark variant of `composerIcon`, and Codex shows that icon as an image with no container, so the icon needs its own background to read on a dark theme. The Grok Build `logo` reuses `onesignal-profile.png`. Reuse an existing file there: the Claude directory refuses an update that adds, removes, or replaces an image. |
| `.mcp.json` | Declares the hosted OneSignal MCP endpoint for every host. It has no fixed OAuth client ID. |
| `endpoint.conf` | The checkpoint ingestion endpoint. The comment block in the file explains the path. |

## Binding contracts

Two reference files are contracts, not documentation. Skills must obey them, and edits to a
skill must not contradict them:

- `references/safety-contract.md` — how skills touch customer repositories and secrets.
- `references/telemetry-contract.md` — the milestone vocabulary and the checkpoint rules.

If your change needs a new rule, change the contract first, then the skills. When a change to
the safety contract affects app selection, consent, or secrets, make the same change in
`cursor/rules/onesignal-safety.mdc`. That rule must work when no skill is loaded, and it keeps
its extra confirmation for large or production sends.

## Invariants

Do not break these without a decision from the team:

- **API ground truth lives in `references/api-reference.md`.** If an endpoint or parameter is
  not verified there, the skill must say "verify against docs" instead of asserting it.
- **Scripts are Python 3.7+, stdlib only.** No pip installs. The floor comes from
  `subprocess.run(capture_output=True)` in `scripts/scan_secrets.py`; if you add a construct
  that needs a newer Python, raise the floor here, in the setup preflight, and in the README
  together. Two scripts are bash:
  `scripts/checkpoint.sh` and `scripts/compile_check_ios.sh` (the compile gate for the iOS
  templates — do not rewrite it in another language).
- **Version pins are exact.** Skills and templates never emit a version range.
  `scripts/resolve_sdk_version.py` resolves the pin.
- **Relative links stay inside the plugin directory.** Claude Code copies the plugin into a
  cache on install. A skill link such as `../../references/api-reference.md` must resolve after
  the copy. Never link outside the repository root.
- **Script paths in skills use the `<plugin>` placeholder.** Every skill defines `<plugin>`
  with the same walk-up rule: start in the directory that contains the `SKILL.md`, and walk
  up to the first directory that contains a `scripts/` folder, and stop at the filesystem
  root if there is none. Commands read
  `bash <plugin>/scripts/checkpoint.sh ...` and `python3 <plugin>/scripts/<name>.py ...`.
  A Python helper always runs through the interpreter that the setup preflight selected
  (`python3`, or the `python` / `py -3` fallback), never by its path alone, so a call does
  not depend on the file's executable permission after an install.
  `scripts/package_directory_bundle.py --check` rejects a `.py` call site without the
  prefix in `skills/` and in `references/`, and `--self-test` runs each bundled helper
  through the interpreter to prove it starts (`--help` exits 0). The rule holds in this repository tree, where
  it resolves to the repository root, and in the self-contained bundle for the OpenAI
  directory, where each skill folder carries its own `scripts/`. Never build a path from a
  host environment variable such as `${CLAUDE_PLUGIN_ROOT}`: Claude Code substitutes it in
  skill text, but Codex and other agents read the skill text verbatim and the path breaks.
  The one exception is the `allowed-tools` field in the `SKILL.md` frontmatter. Claude Code
  substitutes `${CLAUDE_PLUGIN_ROOT}` in those Bash rules, so each rule matches the
  `<plugin>/scripts/<name>` command the skill body runs and Claude Code does not prompt for
  it; Codex ignores the field. The rules list the scripts in the packager's
  `SCRIPTS_FOR_SKILL` table for that skill and the read-only `git` commands the skill runs,
  and nothing else. Never pre-approve `Write`, `Edit`, or a broad `Bash(*)`.
- **Each checkpoint is one command.** A skill reports a step as a single `checkpoint.sh`
  call, with no variable assignment and no `&&` chain in front of it. Run state the skill
  learns mid-run goes through the script's options (`--platform`, `--app-id`), not through
  a shell write next to the call. A host that pre-approves commands by prefix matches the
  single call; a compound command prompts.
- **Shared files have one spelling in skill text.** A skill refers to a shared script only as
  `<plugin>/scripts/<name>`, and to a reference only as `[…](../../references/<name>.md)`.
  No other path in a skill may contain `../`; a fenced code block is exempt, because its
  content goes into the user's project (a pbxproj `rpath`, for example) and is not a link
  the plugin resolves. `scripts/package_directory_bundle.py --check`
  enforces this convention, and any other spelling fails the check. The convention is what
  lets the packager build the self-contained bundle with one rewrite (see "The OpenAI
  directory bundle" below).
- **Grok Build components stay in `cursor/`.** Claude Code, Codex, and the Grok Build Terminal
  UI discover `skills/`, `commands/`, and similar folders at the plugin root. Keep components
  for one host in `cursor/` and declare them in `.cursor-plugin/plugin.json`. Keep the names of
  `setup`, `credentials`, and `verify`, because Claude Code and Codex users call them by those
  names. Keep the names of the `onesignal-setup` skill and the 3 commands for existing users.
  `onesignal-setup` covers only installation and sign-in; `setup` covers the SDK.
- **Secrets never enter the repository.** No REST API keys, org keys, `.p8` contents, or
  service-account JSON in any file or example. The App ID is public and can appear in examples.
- **`checkpoint.sh` owns the run ID.** Skills never read, write, or reset `.onesignal/run_id`.

## How to verify a change

This repository has no test suite. The behavior evals (scenario specs, fixture apps, and the
regression suite for `scripts/checkpoint.sh`) live in a separate repository, at the time of
this writing
[sherwinski/onesignal-agent-plugin-evals](https://github.com/sherwinski/onesignal-agent-plugin-evals).
That repository's README is the source of truth for its layout and for how to run it; the
text here does not repeat those details. Clone it as `evals/` next to this file (the path is
gitignored here), and send eval changes to that repository, not to this one. Check 7 below
says when to run it. `.github/workflows/ci.yml`
runs checks 1 to 4 below on every pull request, runs check 5 when an iOS template or its
script changes, and adds `claude plugin validate` and a Python 3.7 pass. Branch protection on
`main` must require the `checks` and `python-floor` jobs. For local checks:

1. Python scripts: `python3 -m py_compile scripts/*.py`.
2. JSON files: `python3 -m json.tool` on `.claude-plugin/plugin.json`,
   `.claude-plugin/marketplace.json`, `.codex-plugin/plugin.json`,
   `.cursor-plugin/plugin.json`, `.cursor-plugin/marketplace.json`, and
   `.mcp.json`. Then confirm the 5 version fields agree (see "Releases");
   `package_directory_bundle.py --check` in step 4 fails on a mismatch.
3. Skill links: confirm every relative link in a changed `SKILL.md` resolves to a file. The
   bundle gate in step 4 checks every link in `skills/` for you. Then run the portability
   check; it must print nothing (the second `grep` drops the `allowed-tools` frontmatter
   rules, the one place a host variable belongs; the bundle gate confirms they sit in the
   frontmatter and nowhere else):
   `grep -rn 'CLAUDE_PLUGIN_ROOT\|PLUGIN_ROOT}\|/Users/\|/home/' skills/ references/ cursor/ --include='*.md' --include='*.mdc' | grep -v ':  - Bash(.*\${CLAUDE_PLUGIN_ROOT}/scripts/'`
4. Bundle gate: `python3 scripts/package_directory_bundle.py --check`. The check builds the
   directory bundle in a temporary directory and fails on any path that does not resolve
   inside its skill folder. Run it after any change under `skills/`, `references/`, or
   `scripts/`. Then run `python3 scripts/validate_cursor_plugin.py`. It checks the Grok Build
   manifests, the MCP config, and the frontmatter of each declared component.
5. iOS templates: run `scripts/compile_check_ios.sh` when a file under
   `skills/setup/assets/ios/` changes.
6. Behavior changes: load the plugin with `claude --plugin-dir .` and run the changed skill
   against a scratch project. For Grok Build, copy the tree into
   `~/.cursor/plugins/local/onesignal/` with `rsync` (a symlink is skipped), reload the window,
   and check the components in **Customize**. Uninstall the marketplace copy first, or give the
   test copy another name, because Grok Build loads both.
7. Behavior evals: when `checkpoint.sh` changes, run the checkpoint regression suite from
   the evals repository. When a skill, reference, script, or template changes, run the
   scenarios that cover the change, as the evals repository describes. Point the checkpoint
   endpoint at a loopback mock through `ONESIGNAL_SKILL_ENDPOINT`; never at the real
   service.

If a change affects setup, credentials, or verify behavior, run the covering scenarios before
merge and record the verdicts and session IDs in the PR. Do not trust a skill edit on
read-through alone.

## The OpenAI directory bundle

The OpenAI plugin directory does not accept the plugin tree. It accepts a zip with a plugin
root at the top level: `.codex-plugin/plugin.json`, `.mcp.json`, the skills under `skills/`,
and the brand assets under `assets/`. The manifest `name` is the skill namespace that Codex
shows. Each skill folder must be self-contained. `scripts/package_directory_bundle.py` builds
that artifact from this tree at release time:

- It writes `.codex-plugin/plugin.json` from the repository manifest with one change. The
  `name` becomes the identifier of the published listing (`DIRECTORY_PLUGIN_NAME` in the
  script), because the portal rejects an update whose `name` differs from the published
  plugin (`plugin_name_mismatch`). It copies `.mcp.json`, because the published listing has
  an MCP connection and the portal rejects an update that omits it. It copies `assets/` so
  `interface.logo`, `interface.logoDark`, and `interface.composerIcon` resolve. The gate
  rejects `interface.screenshots`, which the portal accepts only for a plugin with a custom UI.
- It copies each skill folder under `skills/` (`skills/setup/`, `skills/credentials/`,
  `skills/verify/`), and gives each one its own `references/`, `endpoint.conf`, and the
  runtime scripts that skill calls (a table in the script names them).
- It rewrites `../../references/` to `references/` in the skill Markdown. The `<plugin>`
  walk-up rule resolves to the skill folder without a rewrite.
- It runs a structural gate on the result: the repository manifest has a kebab-case `name`,
  the bundle manifest has the directory's `name`, `skills` is `./skills/`, `mcpServers` is
  `./.mcp.json` and the file ships, the brand assets exist, every link and every
  `<plugin>/scripts/<name>` call resolves inside its skill folder, nothing outside those 4
  top-level entries ships, and the 5 version fields agree.

Commands:

```bash
python3 scripts/package_directory_bundle.py --check                 # gate only; writes nothing
python3 scripts/package_directory_bundle.py --out /tmp/bundle       # unzipped bundle, for a local load
python3 scripts/package_directory_bundle.py                         # onesignal-skills-<version>.zip in the cwd
python3 scripts/package_directory_bundle.py --ref 1.1.0             # build from a tag instead of the working tree
python3 scripts/package_directory_bundle.py --self-test             # gate against known-good and known-bad trees
```

The build step is optional for local work. It touches only the directory artifact; the
repository layout, the Claude Code install, and the Codex marketplace install do not use it.
The `--out` result is a plugin directory. To load it in Codex, point a local marketplace
entry at it and run `codex plugin add`; `codex debug prompt-input` then lists the skills
under the directory's name, as `app-6a3d93b924488191bdb7eb40fc4219e6:setup`. To load it in Claude
Code, copy `.claude-plugin/plugin.json` into the `--out` directory and run
`claude --plugin-dir <that directory>`.

## Releases

The plugin version lives in 5 places. Bump all 5 together — they must never disagree:

- `version` in `.claude-plugin/plugin.json` — Claude Code pulls updates only when this
  field changes.
- `version` in `.codex-plugin/plugin.json`.
- `version` in `.cursor-plugin/plugin.json`.
- `metadata.version` in `.cursor-plugin/marketplace.json`.
- `PLUGIN_VERSION` in `scripts/checkpoint.sh` — every checkpoint reports this value as
  `skill_version`.

Do not change the version in a feature or fix PR. The **Create Release PR** workflow writes
the new version into all 5 places in the `chore: Release <version>` PR (see "The release
process" below).

Each release ships 2 artifacts: the tagged tree (Claude Code, the Codex marketplace, and
Grok Build install from it) and `onesignal-skills-<version>.zip` (the OpenAI directory upload). The
tag is the bare version (`1.1.0`, no `v` prefix), the same as the other SDK repositories.

### The release process

The workflows in `.github/workflows/` reuse `OneSignal/sdk-shared`:

1. Run **Create Release PR** (`create-release-pr.yml`) from the Actions tab. It reads the
   merged PR titles since the latest stable version tag and picks the bump (`feat:` →
   minor, `fix:`/`perf:` → patch, `!:` → major), or takes a version override. It creates or
   rebases `rel/<version>`, writes the version into the 5 files, commits
   `chore: Release <version>` (an empty commit when a change set already bumped the tree),
   and opens the `chore: Release <version>` PR with release notes built from the PR titles.
2. Before merge, the release PR records 3 results, each with its session IDs or command:
   - The behavior evals against the repository tree in Claude Code (check 7 in "How to
     verify a change"): the release subset that the evals repository names, plus every
     scenario that covers a skill changed since the last release.
   - The Codex bundle smoke: build the bundle from the release commit with
     `package_directory_bundle.py --out`, install it from a clean `CODEX_HOME` through a
     local marketplace, run `setup` on one fixture, and confirm that `checkpoint.sh` ran
     from the skill's own `scripts/` folder.
   - The checkpoint regression suite from the evals repository, green on the release commit.
   The per-PR gate `package_directory_bundle.py --check` runs in CI without an agent and
   does not replace these.
3. Merge the release PR. `cd.yml` creates the GitHub Release and the tag from the PR body,
   builds `onesignal-skills-<version>.zip` from the tag, and attaches it to the Release.
4. `linear-deployed.yml` moves every `SDK-####` in the release body to Deployed.
5. Download the zip from the Release page, open the OneSignal listing in the OpenAI plugin
   portal, and upload the zip as a new version. Directory installs pin to the reviewed
   snapshot, so every release needs a new submission.
6. Follow the [Grok Build reviewer notes and QA checklist](.github/cursor-release.md).
   The publisher contact of the
   [OneSignal listing](https://cursor.com/marketplace/onesignal) asks the marketplace team to
   re-index and review the release commit. The request gives the listing URL, the source
   repository, the full commit SHA, the version, a change summary, the test results, and
   the reviewer notes from that checklist. Confirm that the notes still match the release. The
   marketplace reviews each update by hand, so a merge or a release here does not change the
   listing. Keep the last approved commit reachable for a rollback. Submit to each marketplace
   separately.

The automation needs the org secret `GH_PUSH_TOKEN` granted to this repository. Without it
the workflows fall back to `github.token`: `ci.yml` does not run on the release PR that
the workflow opens, and the Release that `cd.yml` creates does not trigger
`linear-deployed.yml`.

`cd.yml` runs on every merged PR whose title starts with `chore: Release `, with or without
the token. Do not tag or create the Release by hand after such a merge; the workflow does
both, and a tag that already exists makes it skip the Release and the zip. To release by
hand instead, open the release PR with a different title (for example
`chore: manual release <version>`), merge it, then run
`git tag <version> && git push origin <version>`, create the GitHub Release from the tag,
build the zip with `python3 scripts/package_directory_bundle.py --ref <version>`, and
attach it. If only the zip step of `cd.yml` failed, build the zip the same way and attach
it with `gh release upload <version> onesignal-skills-<version>.zip`.

## Git conventions

- Commit subjects use conventional prefixes: `feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:`.
- Use Simplified Technical English in all commits, comments, and printed messaging used by any skills.
- Do not reference internal ticket IDs inside skills, scripts, or references. This repository
  is customer-facing. Ticket links belong in the PR description.
