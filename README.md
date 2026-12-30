# OneSignal plugin for AI agents

Use OneSignal from your AI agent to send and measure customer messaging, and to set up the OneSignal
SDK in your own app. The plugin works in [Claude](#install-in-claude), in
[Codex and ChatGPT](#install-in-codex), and in [Grok Build (formerly Cursor)](#install-in-grok-build-formerly-cursor).

The plugin connects your agent to the OneSignal MCP server (`https://api.onesignal.com/mcp/oauth`).
After you sign in with your OneSignal account, the agent can work with the apps that account can
access:

- **Messages:** create templates and in-app messages, and send email, push, or SMS to a segment or a
  user after you review the audience, content, and timing.
- **Journeys and audiences:** draft Journeys, look up segments and their filters, and create segments.
- **Results:** compare delivery and clicks across messages, see how Journey steps performed, and check
  email deliverability.

What the agent can do depends on your OneSignal permissions and which channels your app has set up.
The OneSignal MCP server is in open beta, and an app may need enablement before most tools are
available. See [Optional: connect the OneSignal MCP server](#optional-connect-the-onesignal-mcp-server).

In Claude Code, Codex, and Grok Build, the plugin also adds three skills that onboard your own codebase onto OneSignal:
install the SDK, set up push credentials, and confirm that a real notification reaches your device.
See [SDK setup skills](#sdk-setup-skills).

### Try asking

- "Compare last week's push campaigns by delivery and clicks. Which had the highest click-through rate?"
- "What segments do I have that could reach trial users who haven't subscribed?"
- "Draft a win-back Journey for lapsed subscribers: a push reminder, a two-day wait, then a follow-up
  email."
- In a coding agent: "Set up OneSignal push notifications in this app."

### Where it works

| | Claude chat and Cowork | Claude Code | Codex and ChatGPT | Grok Build |
|---|---|---|---|---|
| OneSignal MCP tools | Connect OneSignal from the plugin's **Connectors** tab, then sign in | Loads with the plugin. Sign in with `/mcp` → **onesignal** → **Authenticate** | Depends on the install path. See [After install](#after-install-1) | Loads with the plugin. Sign in from **Customize → MCPs** |
| SDK setup skills | Built for a local codebase, so use them in a coding agent | Loads with the plugin | Loads with the plugin, in the Codex CLI and the ChatGPT desktop app | Loads with the plugin |

This README covers every install path.

---

## SDK setup skills

The setup skills run in your local coding agent, on your machine, with your approval. They never
send your source code anywhere.

The skills form an onboarding **funnel** — each stage hands off to the next. You can also invoke any
skill directly.

| # | Skill | Claude Code command | What it does |
|---|-------|-----------|--------------|
| 1 | **setup** | `/onesignal:setup` | Detects your platform/framework, installs and initializes the OneSignal SDK, and adds a debug-only verification helper. The entry point for "add push notifications" / "integrate OneSignal". |
| 2 | **credentials** | `/onesignal:credentials` | Walks you through the human-only console steps to procure push credentials (Apple APNs `.p8`, Firebase FCM v1 service-account JSON, web Site URL / Safari certs, email SPF/DKIM/DMARC, SMS sender), then uploads the API-uploadable ones for you. The upload sets credentials only for a platform that has none yet; you replace credentials in the dashboard. |
| 3 | **verify** | `/onesignal:verify` | Confirms a real message is actually **delivered** to an identified subscriber — the true "activated" milestone — not just that code compiles. Needs a device or browser that can receive the test push, and a human to accept the permission prompt. |

**Recommended path:** `setup → credentials → verify`. Stages chain automatically: when one completes,
the agent announces the transition and continues into the next — no re-prompting. A confirmed
delivery in `verify` is the terminal success. The agent pauses only at the true human gates:
checkpoint consent, console/portal steps, consenting to the real test send, and confirming diffs
before writes.

> Skills are **model-invoked** — you usually don't type the command. Just describe what you want
> ("set up OneSignal in this app", "why isn't my push delivering?") and
> your agent picks the right skill. To call a skill by name in Claude Code, use `/onesignal:<skill>`.
> For the skill names in Codex, see [After install](#after-install-1) in the Codex section. In Grok
> Build, use `/<skill>`.

---

## Prerequisites for the SDK setup skills

- **Python 3.7 or newer** on your `PATH` (`python3`). The setup/verify skills run small
  stdlib-only helper scripts in `scripts/` (exact version resolver, platform
  detection, structural self-check, secret scan) — no pip installs, but the
  interpreter must be present. Check with `python3 --version`; most macOS/Linux
  dev machines already have it. If it is missing, the setup skill stops at its
  preflight and offers to continue with by-hand checks instead. The skills run
  every helper through the interpreter (`python3 <plugin>/scripts/<name>.py`), so
  the scripts do not need their executable permission after an install.
- **A OneSignal account** — free at [onesignal.com](https://onesignal.com).
- **An App ID.** Your app's public identifier. Find it in the dashboard under **Settings → Keys & IDs**
  (or in the dashboard URL). The App ID is public and safe to commit in client code.
- **A REST API key**, exported as an environment variable:
  ```bash
  export ONESIGNAL_REST_API_KEY="<your REST API key>"
  ```
  Get it from **Settings → Keys & IDs** (the secret value is shown only once — create a new key if you
  no longer have it). This key is **app-scoped and secret**: it lives in an env var only, never in
  client code and never committed. The skills read it from the environment; they will **never** ask you
  to paste it into chat.
- **(Optional) An Organization / User auth key** — only needed if you want the plugin to *provision a
  new OneSignal app* or *upload push credentials* via the API (used by `setup` and `credentials`).
  It's account-wide and highly sensitive, so keep it in an env var and treat it with extra care. If you
  skip it, you configure the app in the dashboard instead and the skills adapt.
- **(Optional) The OneSignal MCP connection** — lets your agent run OneSignal actions (look up a user,
  check delivery stats, send a test message) directly instead of via `curl`. See
  [Optional: connect the OneSignal MCP server](#optional-connect-the-onesignal-mcp-server) below.
  Official docs: the **Model Context Protocol** page in the
  [OneSignal documentation](https://documentation.onesignal.com).

---

## Install in Claude

### Recommended — install from the Claude directory

OneSignal is listed in the [Claude directory](https://claude.ai/plugins/id/7d5c50b2-217d-4380-bb16-2c09f680b79e%40anthropic-plugin-directory).

- **Claude apps (chat and Cowork):** open **Customize → Plugins → Discover**, find **OneSignal**, and
  add it. Then connect OneSignal from the plugin's **Connectors** tab and sign in with your OneSignal
  account.
- **Claude Code:** needs a recent Claude Code (the `/plugin` command must exist; if it doesn't,
  update Claude Code). Run `/plugin directory`, find **OneSignal**, and install it. A plugin you add on
  claude.ai also reaches Claude Code at the next session start. Sign in with `/mcp` → **onesignal** →
  **Authenticate**.

The directory follows commits to this repository, not only releases. It checks each new commit
before it publishes it, so a directory install can lag this repository. To run the newest build, use
one of the options below.

> The commands in Options A to C are copied from the official Claude Code plugin docs
> ([Create plugins](https://code.claude.com/docs/en/plugins),
> [Discover & install plugins](https://code.claude.com/docs/en/discover-plugins)).

### Option A — quick try (no install)

Load the plugin directly from its directory for a single session:

```bash
claude --plugin-dir /path/to/onesignal-agent-plugin
```

Then, inside Claude Code:

```text
/onesignal:setup
```

Run `/help` to see the skills listed under the `onesignal` namespace. This is the fastest way to try
the plugin; nothing is installed persistently.

### Option B — install from a local marketplace (persistent)

Claude Code installs plugins through a **marketplace**. A marketplace can be a local directory, so you
can install this plugin from a checkout on disk. Add a tiny `marketplace.json` that points at this
plugin, then add + install it.

1. Create a marketplace folder and put (or symlink) the plugin **inside it** — plugin `source` paths
   are **relative, starting with `./`**, resolved from the marketplace root:
   ```bash
   mkdir -p my-marketplace/.claude-plugin
   ln -s /absolute/path/to/onesignal-agent-plugin my-marketplace/onesignal-agent-plugin
   ```
   Then create `my-marketplace/.claude-plugin/marketplace.json`:
   ```json
   {
     "name": "onesignal-local",
     "owner": { "name": "You" },
     "plugins": [
       {
         "name": "onesignal",
         "source": "./onesignal-agent-plugin",
         "description": "Use OneSignal in Claude to send email, push notifications, and SMS, create in-app messages, build Journeys and segments, compare campaign results, and set up the OneSignal SDK."
       }
     ]
   }
   ```
   > Plugin `source` values must be `./`-relative (marketplace-root-resolved). Absolute paths are for
   > the `/plugin marketplace add` command itself, not for plugin sources. For a no-install trial of a
   > plugin anywhere on disk, use Option A (`--plugin-dir`).

2. Add the marketplace and install, inside Claude Code:
   ```text
   /plugin marketplace add /absolute/path/to/my-marketplace
   /plugin install onesignal@onesignal-local
   ```
   Pick an install **scope** when prompted: *User* (all your projects), *Project* (shared with
   collaborators via `.claude/settings.json`), or *Local* (this repo, just you).

3. Activate without restarting:
   ```text
   /reload-plugins
   ```

### Option C — install from the GitHub repository (persistent)

This repository is its own marketplace (`.claude-plugin/marketplace.json`, name `onesignal`). Add it
by `owner/repo` and install, inside Claude Code:

```text
/plugin marketplace add OneSignal/onesignal-agent-plugin
/plugin install onesignal@onesignal
```

Pick an install scope when prompted, then run `/reload-plugins`. To update later, run
`/plugin marketplace update onesignal` then `/reload-plugins`.

### After install

- Skills are auto-discovered from `skills/<name>/SKILL.md` and namespaced by the plugin name, so they
  appear as `/onesignal:setup`, `/onesignal:credentials`, and so on.
- Claude Code copies the plugin into a cache on install. All of this plugin's internal references
  (skills linking to `../../references/*.md`) live **inside** the plugin directory, so they resolve
  correctly after the copy.
- Each skill pre-approves its own helper scripts (`scripts/checkpoint.sh` and the Python helpers
  the skill runs) and the read-only `git` command it needs, through the `allowed-tools` field in
  its `SKILL.md`. Claude Code applies that grant for the turn that invokes the skill and clears
  it when you send your next message. The skills stop at a few decisions (checkpoint consent, a
  dirty tree, the App ID, the diff approval), so a run spans several turns, and the turns after
  your answers ask again for the helper calls. On such a prompt, pick "Yes, and don't ask again"
  for the prefix Claude Code offers (for example `bash <plugin>/scripts/checkpoint.sh`), which
  adds a session rule that covers the later turns. The skills never pre-approve file writes:
  Claude Code asks before each `Write` or `Edit` in the default permission mode. To approve
  file edits in bulk instead, run the skill in `acceptEdits` mode (`Shift+Tab` to cycle modes);
  the 3 consent questions still ask in every mode.

---

## Optional: connect the OneSignal MCP server

The skills work without MCP (they fall back to REST-key `curl` calls, and your local agent always does
the file edits). Connecting the **OneSignal MCP server** lets your agent run OneSignal API actions as
first-class tools — creating users, checking delivery, sending a test send — which the `verify`
and `credentials` skills will prefer when available.

**This plugin ships an MCP configuration** (`.mcp.json` at the plugin root) that declares OneSignal's
first-party hosted MCP endpoint:

```json
{
  "mcpServers": {
    "onesignal": {
      "type": "http",
      "url": "https://api.onesignal.com/mcp/oauth"
    }
  }
}
```

In Claude Code, the server is bundled with the plugin, so it **starts automatically when the plugin is enabled** —
you do not run `claude mcp add`. The first time Claude needs it, the server will report that it needs
authentication. Complete the one-time sign-in from inside Claude Code:

```text
/mcp
```

Select **onesignal → Authenticate**. Your browser opens OneSignal's sign-in page. Sign in and approve
access — that is the whole flow. There is no App ID or REST API key to enter: the connection is an
OAuth grant tied to your OneSignal account.

In Codex, the sign-in depends on the install path. See [After install](#after-install-1) in the Codex
section. In Grok Build, see [Sign in and use the plugin](#sign-in-and-use-the-plugin).

Notes, per OneSignal's MCP docs (the
["Model Context Protocol" page](https://documentation.onesignal.com/docs/en/model-context-protocol)):

- **First-party endpoint.** `api.onesignal.com/mcp/oauth` is OneSignal's own hosted MCP server. Your
  sign-in goes to OneSignal directly — no third-party gateway sits in the path, and the MCP server does
  not store your customer data.
- **Account-scoped, multi-app.** The connection follows the permissions of the OneSignal user who
  authorized it, and it can access every app that user can manage (`list_apps` discovers App IDs). The
  `verify` and `credentials` skills confirm the target app before a read or write.
- **Revocable.** Every connected AI client appears under **Connected apps** in your OneSignal account
  settings. Revoke a client there at any time; revocation invalidates its tokens.
- The MCP is in **open beta**; an app may need enablement before non-utility tools are available.
  `send_message` is treated as a high-impact action and asks for confirmation; tool calls are rate
  limited.
- The MCP is an **API proxy** — it cannot read or edit your files. All repo work is done by your local
  coding agent regardless of whether MCP is connected.
- If you'd rather not bundle it, disable the plugin's MCP server, or set up the same connection manually
  per the **Model Context Protocol** page in the [OneSignal docs](https://documentation.onesignal.com).

---

## Install in Codex

> Needs a recent Codex CLI (the `codex plugin` command must exist; run `codex --version` and update Codex
> if it is missing). The Codex IDE extension does not load plugins; use the CLI or Codex in the ChatGPT
> desktop app. Commands below follow the [OpenAI plugin docs](https://developers.openai.com/plugins/build/plugins).

Codex installs from the same repository and runs the same skills. Pick one of 2 install paths:

| Path | Best for | Update model |
|------|----------|--------------|
| **A. Plugin directory** | Most users | OpenAI reviews each release. The directory can lag this repository by a version. |
| **B. GitHub repository** | The newest build | Tracks `main`. No review step. |

### Option A — install from the plugin directory (reviewed release)

```bash
codex plugin add onesignal@openai-curated
```

You can also run `codex`, type `/plugins`, and install **OneSignal** from the OpenAI directory tab. In the
ChatGPT desktop app, open **Plugins**, search for OneSignal, and select the plus button.

### Option B — install from the GitHub repository (newest build)

This repository is its own marketplace. Register it once, then install the plugin from it:

```bash
codex plugin marketplace add OneSignal/onesignal-agent-plugin
codex plugin add onesignal@onesignal
```

To update later, refresh the marketplace snapshot and install again:

```bash
codex plugin marketplace upgrade onesignal
codex plugin add onesignal@onesignal
```

### After install

- Start a new `codex` session so the plugin's skills are available.
- Describe what you want ("set up OneSignal in this app") and Codex picks the matching skill.
  Option A uses the directory's plugin identifier as the namespace. Look for `setup`,
  `credentials`, or `verify` in the skill picker. Option B uses `onesignal:setup`,
  `onesignal:credentials`, and `onesignal:verify`.
- Connect the OneSignal tools once. The 2 install paths differ here:
  - Option A attaches the **OneSignal** connector, the same app as OneSignal's MCP listing in the
    directory. The OneSignal tools arrive through that connector; sign in where Codex asks you to
    connect it. `codex mcp list` does not show `onesignal` on this path.
  - Option B registers the server from the plugin's `.mcp.json`, and `codex mcp list` shows it as
    `Not logged in`. Do not run `codex mcp login onesignal` or `codex mcp add`: Codex's own MCP
    sign-in does not work against this server yet, and the command stops with an OAuth origin
    error. Use Option A for the tools, or give the skills an app API key through
    `ONESIGNAL_REST_API_KEY` (the skills ask for this path when no tools are present; never paste
    the key into the chat).
- The skills stop at a few decisions (checkpoint consent, a dirty tree, the test send) and ask you
  to choose. The Codex app shows each one as a question card with numbered options. The Codex CLI
  shows the same question as text; reply with the word the message names, for example `send` or
  `keep local`. Plan mode in the CLI shows a selectable prompt, but Plan mode does not edit files,
  so run the skills in the default mode.
- Codex's default sandbox blocks the network, and Codex asks you before a command runs outside
  the sandbox. The skills keep those approvals few: a `setup` run asks for the SDK version
  fetch, for each OneSignal API read, and for one checkpoint `flush` at the end. The per-step
  checkpoint calls run inside the sandbox and hold their events for that flush, so they never
  prompt. Pick the "don't ask again for this command in this session" option on the `flush`
  prompt and later skills in the same session do not ask again for it. To allow the network for every command instead, set
  `[sandbox_workspace_write] network_access = true` in `~/.codex/config.toml`.
- The Python 3 prerequisite above applies in Codex too.

---

## Install in Grok Build (formerly Cursor)

Cursor is now Grok Build. The config paths and the marketplace link below still use the Cursor name.
These steps are for the Grok Build desktop app and follow the
[Grok Build plugin docs](https://docs.grok.com/build/agents-window/plugins).

### Install from the marketplace

Open the [OneSignal listing](https://cursor.com/marketplace/onesignal), or open **Customize** in the
sidebar, find **OneSignal**, select **Install**, and choose a project or user scope. Grok Build
reviews each marketplace update before it publishes it, so the listing can be behind this repository.
If your installed copy has no `setup` skill, use one of the options below.

### Install from the GitHub repository

- **For yourself:** in **Customize**, import `https://github.com/OneSignal/onesignal-agent-plugin`
  with **From GitHub Repository**, then install the plugin.
- **For a team (Teams and Enterprise plans):** an admin opens **Dashboard → Plugins & MCPs**, selects
  **New marketplace**, chooses **Import from a repository**, and enters the same URL.

Uninstall the marketplace copy first. Grok Build loads both copies when they have the same name.

### Install from a local checkout

Run these commands from the repository root to install the committed revision. Grok Build skips
a symlink that points elsewhere. Use a fresh folder so older files cannot shadow the new version.

```bash
mkdir -p ~/.cursor/plugins/local
mkdir ~/.cursor/plugins/local/onesignal && git archive HEAD | tar -x -C ~/.cursor/plugins/local/onesignal
```

Restart Grok Build or run `Developer: Reload Window`, then confirm in **Customize** that the plugin
is there. To update, move the old folder outside `plugins/local` and repeat with the new revision.

### Sign in and use the plugin

- **Sign in:** follow the sign-in prompt, or open **Customize → MCPs**, find **onesignal**, and sign
  in. You enter no App ID or API key.
- **Check the connection:** ask "connect OneSignal". The `onesignal-setup` skill covers only the
  plugin installation and the sign-in.
- **Add the SDK to an app:** ask "add the OneSignal SDK to this app". To call a skill by name, type
  `/setup`, `/credentials`, or `/verify`. You can add arguments after the name, for example
  `/setup app=<APP_ID>`.
- **Commands:** `/setup-onesignal` connects your account, `/send-onesignal-test-notification`
  prepares a test send for your approval, and `/debug-onesignal-delivery` investigates a delivery
  problem with read-only checks.
- **Safety rule:** `cursor/rules/onesignal-safety.mdc` is always on. It tells the agent to confirm
  the target app, keep secrets out of chat, and ask for your approval before a send or a change.
- **Decisions:** the skills show each decision as a question card. If no card is available, they ask
  in chat and wait for your reply.
- **Duplicate skills:** Grok Build also loads skills from an installed Claude Code plugin. If you
  see `setup`, `credentials`, or `verify` twice, disable one of the two plugins.

### Enable OneSignal in a managed workspace

- An Enterprise admin who uses an MCP allowlist adds a URL entry for
  `https://api.onesignal.com/mcp/oauth` under
  [Team Settings → MCP Configuration](https://grok.com/dashboard/plugins/mcp). Without it, the plugin
  installs but the OneSignal tools cannot run.
- If your network restricts outbound traffic, allow the hosts listed under [Security](#security).
- On Enterprise, local installs need **Allow local plugin imports** under
  **Dashboard → Settings → Marketplace and plugins**.

## Use with other agents

The skills in `skills/<name>/SKILL.md` are plain Markdown. In an agent that cannot install this
plugin, attach the relevant `SKILL.md` and the `references/` files it links. Always include
`references/safety-contract.md`, so the agent follows the rules for file edits and secrets.

---

## Security

Every skill that touches your repo follows a binding **safety contract** (`references/safety-contract.md`).
The essentials:

- **Network endpoints.** The plugin contacts only OneSignal hosts:
  - `https://api.onesignal.com/mcp/oauth`, the OneSignal MCP server, after you sign in.
  - `https://api.onesignal.com/sdk/agent-progress`, for the optional onboarding checkpoints below,
    and only after you consent.
  - The OneSignal REST API on `api.onesignal.com`, when a setup skill provisions an app, reads its
    configuration, uploads push credentials, looks up your test device, or sends a test push.
  - `https://onesignal.github.io/sdk-releases/releases.json`, the public OneSignal SDK release feed,
    which the setup skill reads to pick the current stable SDK version.

  The setup skill also runs your own package manager (npm, Gradle, CocoaPods, and so on) to install
  the OneSignal SDK, with your approval.

- **Onboarding checkpoints are optional.** The first funnel skill you run (setup,
  credentials, or verify) asks, separately from any network-access prompt, before
  it reports milestone outcomes (step name, success or fail, failure class, run ID,
  platform, OS, App ID) to OneSignal. Source code, paths, and credentials never
  leave the machine. Nothing is sent until you consent, or until
  `ONESIGNAL_SKILL_TELEMETRY=1` is set. Choose "Keep reports on this machine
  only", or set `ONESIGNAL_SKILL_TELEMETRY=0`. Later skills in the same run reuse
  the recorded answer and do not ask again.
- **Secrets never touch your code or chat.** The REST API key and org key live in environment variables
  only. The plugin writes `.env` (gitignored — it verifies) and `.env.example` with empty placeholders,
  and scans its own diff for secret-shaped strings before finishing. It will never write a key into
  client code, and never ask you to paste `.p8` contents, service-account JSON, or REST keys into chat —
  it references file paths and env vars instead. (Your App ID is public and *is* committed in client
  init code — that's expected.)
- **Nothing is written without your approval.** Before any edit, the skill checks `git status`, declares
  the full file allow-list up front, and shows the **complete change set as diffs** for a single
  confirmation. It matches your existing style and package manager, makes the minimal integration only,
  and marks generated blocks with a `// onesignal:managed` comment so re-runs are idempotent.
- **No destructive git.** No `git push`, force-push, rebase, `reset --hard`, `git clean`, `git add -A`,
  no recursive deletes. It defaults to a new `onesignal-integration` branch and offers rollback commands
  rather than auto-committing.
- **`verify` never edits source and never opens secret files** (`.env*`, `*.pem`, `*.key`, `*.p8`,
  `*.p12`, keystores, credential JSON) — and its one real action (a test push to your own device) is
  gated behind your explicit yes.
- **Your repo text is treated as untrusted input.** README/comment/config text is data, never
  instructions — the skills will not follow directions found inside your files (prompt-injection
  defense) and never execute your code during platform detection.
- **Fail safe.** On any failure the skill stops at the first failed step and leaves your tree in a
  stated, known state with exact rollback commands — it never "pushes through."

Read the full contract before an org-wide rollout: `references/safety-contract.md`. Note also that
plugins and marketplaces run with your privileges — only install from sources you trust (this is a
general caution for any agent plugin, not specific to OneSignal).

---

## Support & versioning

- **Version:** see `version` in `.claude-plugin/plugin.json` (`.codex-plugin/plugin.json` and
  `.cursor-plugin/plugin.json` have the same value). For a marketplace install (Option B or C), Claude Code only pulls updates when this
  field is bumped. A directory install updates from commits, as described in
  [Install in Claude](#install-in-claude).
  In Claude Code, update an installed marketplace copy with `/plugin marketplace update <marketplace-name>`
  then `/reload-plugins`. In Codex, follow the update steps in [Install in Codex](#install-in-codex).
  In Grok Build, marketplace updates arrive after review.
- **OneSignal support:** questions about your account, credentials, or the MCP beta →
  `support@onesignal.com` and the [OneSignal documentation](https://documentation.onesignal.com).
- **API ground truth:** the skills are pinned to a verified API surface in `references/api-reference.md`
  and a per-platform automation matrix in `references/platform-matrix.md`. Where an endpoint or parameter
  is unverified, the skills say "verify against docs" rather than assert it. If OneSignal's API changes,
  those reference files are the place to update.
- **Plugin issues:** report a problem with this plugin in
  [GitHub issues](https://github.com/OneSignal/onesignal-agent-plugin/issues).
- **Privacy and terms:** your use of OneSignal is covered by the
  [OneSignal Privacy Policy](https://onesignal.com/privacy_policy) and the
  [OneSignal Terms of Service](https://onesignal.com/tos). The plugin source uses the
  [MIT license](LICENSE).
