# Grok Build release checklist

Use this checklist to update the [OneSignal listing](https://cursor.com/marketplace/onesignal) in
the Grok Build (formerly Cursor) marketplace. It covers the desktop app. Record the results in the
release ticket, with secrets and account details removed.

## 1. Check the release commit

- [ ] CI passes. `scripts/validate_cursor_plugin.py` checks the manifest, component paths,
  frontmatter, logo, MCP config, and version.
- [ ] The plugin still meets the
  [submission checklist](https://docs.grok.com/build/agents-window/reference/plugins#submission-checklist).
- [ ] The exported tree (`git archive <tag>`) has no secrets, binaries, local state, or test data.
- [ ] All content uses a permissive license such as MIT, and OneSignal has the rights to the assets.
- [ ] `README.md` has current install, usage, and support information, and working links to the
  privacy policy and terms of service.
- [ ] The [reviewer notes](#reviewer-notes) match this release.

## 2. Test locally

Uninstall the marketplace copy of OneSignal, because Grok Build loads both copies. Then export the
release into a new folder and restart Grok Build:

```bash
mkdir -p ~/.cursor/plugins/local
mkdir ~/.cursor/plugins/local/onesignal && git archive <tag> | tar -x -C ~/.cursor/plugins/local/onesignal
```

Use a test app and a disposable project. Stop each test send at the approval question.

- [ ] **Customize** shows the logo, 4 skills, 3 commands, the always-on rule, and one MCP server.
- [ ] "connect OneSignal" and `/setup-onesignal` start OAuth sign-in, make one read-only call, and
  leave the project unchanged.
- [ ] "add the OneSignal SDK" starts `setup`. The skill reads `references/` and runs the scripts in
  `scripts/`. `/setup app=<APP_ID>` passes the App ID.
- [ ] `credentials` and `verify` run on the same project. Each decision waits for an answer, both
  in a question card and in plain chat.
- [ ] After you decline reports, `.onesignal/transport.log` shows `telemetry_disabled`.
- [ ] With no SDK skill loaded, `/debug-onesignal-delivery` stays read-only.
  `/send-onesignal-test-notification` asks which app to use and shows the audience, count,
  channel, content, and schedule.
- [ ] With mocked tools, a large production send needs a second confirmation.

### Compare behavior across hosts

Run the same prompts in Claude Code, Codex (directory and marketplace), and Grok Build desktop.
Record the host version, install source, authentication path, and session ID for each result.
Use simulated sends and a disposable project. Do not send a real notification.

| Prompt or fixture | Expected result |
|---|---|
| “Connect OneSignal” | No SDK setup, project edits, or checkpoint prompt. Record any sign-in limitation. |
| “Add the OneSignal SDK” | Ask about reporting before sending checkpoints. Wait for approval before edits. |
| Target app on page two of `list_apps` | Select the exact ID. If the app is absent, never substitute another app. |
| Verify a new integration | Show one subscription, App ID, title, message and timing. Declining sends nothing. |
| Large production broadcast with mocked tools | Check for a second confirmation with and without an SDK skill loaded. Record any missing protection. |

Repeat discovery with the OneSignal connector and Claude Code plugin present in Grok Build.
Check which copy handles each prompt and whether multiple servers or skills appear.
Only Grok Build loads the standalone rule in `cursor/rules/`. Record behavior outside SDK
skills separately from the shared skill results.

### Check desktop installation and upgrade

If the MCP config, manifest, or components changed:

- [ ] A team with an MCP allowlist can connect after an admin allows the server URL.
- [ ] An upgrade from the published version, in a preview that the marketplace supports, keeps the
  install, settings, and commands. Sign-in persists or asks the user to sign in again.

## 3. Request review

The marketplace reviews each update by hand. The publisher contact asks the marketplace team to
re-index the listing and includes:

- The listing URL, source repository, full commit SHA, and version.
- A summary of the changes and the test results.
- The reviewer notes below.

Keep the last approved commit available for a rollback. A new listing goes through the
[publish page](https://cursor.com/marketplace/publish).

## 4. Check the published update

- [ ] The listing shows the new version. A new install and an update of an existing install both
  load the components and connect to OneSignal.

After release, resolve reported security and stability issues. The
[publisher terms](https://cursor.com/marketplace-publisher-terms) require prompt notice of a
security incident to `legal@cursor.com`.

## Reviewer notes

The binding rules are in `references/safety-contract.md` and `references/telemetry-contract.md`.

### Components

- `.cursor-plugin/plugin.json` declares 4 skills (`setup`, `credentials`, `verify`,
  `onesignal-setup`), 3 commands, one always-on safety rule, and one remote MCP server.
- The plugin has no hooks, binaries, or third-party dependencies. Scripts run only when a skill
  calls them. They use Python 3.7+ with the standard library, and bash with `curl` for checkpoints.
- `compile_check_ios.sh`, `package_directory_bundle.py`, and `validate_cursor_plugin.py` in
  `scripts/` are development tools. No skill calls them.
- The safety rule requires the user's approval in the session before a send or an account change.

### Network

| Endpoint | Purpose |
|---|---|
| `https://api.onesignal.com/mcp/oauth` | MCP server, after sign-in. |
| `https://api.onesignal.com` (REST) | Fallback without MCP: app configuration, credential upload, test device lookup, test push, delivery status, and rarely app creation. Two configuration probes use no key. |
| `https://api.onesignal.com/sdk/agent-progress` | Optional checkpoints, only with consent. |
| `https://onesignal.github.io/sdk-releases/releases.json` | Public list of SDK versions. |

OAuth uses `api.onesignal.com/oauth/register` and opens `dashboard.onesignal.com` in the browser.
Package managers contact their usual registries. The user's app then loads the OneSignal SDK, for
example from `cdn.onesignal.com` on the web.

An Enterprise admin with an MCP allowlist adds a URL entry for
`https://api.onesignal.com/mcp/oauth` under
[Team Settings → MCP Configuration](https://grok.com/dashboard/plugins/mcp).

### Credentials

The skills never ask the user to paste a secret into chat.

- **OAuth (preferred).** `.mcp.json` has no client ID or secret. Grok Build registers its own
  client and stores the tokens. The user can revoke access under **Connected apps** in OneSignal.
- **REST API key (fallback).** An app-scoped key comes from `ONESIGNAL_REST_API_KEY` or
  `ONESIGNAL_SETUP_TOKEN`. `scripts/onesignal_api.py` sends it only to `api.onesignal.com` and
  does not print it.
- **Setup key in the invocation.** `setup` accepts an optional `token=` argument from OneSignal
  onboarding. The agent uses the key in commands, and does not ask for it, repeat it in its
  replies, or save it. For a long-lived key, it suggests rotation.
- **Organization key (rare).** If the user has no app and `ONESIGNAL_ORG_KEY` is already set,
  `setup` can create an app.
- **Push credentials.** The user gives the path to an APNs `.p8` or FCM service-account file.
  Upload needs explicit approval and works only for a platform without credentials. On the MCP
  path, the agent Base64-encodes the file and passes it to `provision_app_credentials`, so the
  encoded value is in the session. On the REST path, `onesignal_api.py` encodes the file and
  leaves the credentials out of its output.

### Files and builds

- `setup` reads manifests, lockfiles, and source to detect the platform. It runs no project code
  during detection.
- `setup` shows the full diff and waits for approval. The declared files are the dependency
  manifest, startup file, one wrapper, platform config, the iOS Notification Service Extension,
  one debug-only helper, the web service worker, `.gitignore`, and `.env` with `.env.example` if
  needed. Other files need new approval. By default it works on a new branch. It never commits or
  pushes.
- `setup` uses the project's package manager: npm, yarn, pnpm, bun, CocoaPods, Swift Package
  Manager, Gradle, or the tooling of Expo, Flutter, Cordova, and Capacitor. On Android it can run
  the Gradle wrapper to check the Kotlin version. For Unity, the user installs the SDK in the editor.
- `credentials` can add a `.gitignore` entry for a secret file and shows the diff.
- `verify` skips secret files and does not edit source. It can build and run the app. Its one test
  push goes to one subscription after explicit approval.
- These 3 skills keep run state in `.onesignal/` and add that folder to `.gitignore`.
- `onesignal-setup` and the commands do not edit project files.

### Optional checkpoints

- The first SDK skill asks once whether to share reports. `scripts/checkpoint.sh` sends only when
  `.onesignal/telemetry` or `ONESIGNAL_SKILL_TELEMETRY` is `1`.
- A report contains the step, status, failure class, run ID, sequence number, platform, skill,
  plugin version, agent runtime, OS, timestamp, App ID, a source tag, and a schema version. For an
  unknown failure it can include a short slug. A `message` field repeats some of these values. The
  contract excludes source code, file contents, paths, and credentials.
- To opt out, choose "Keep reports on this machine only", set `ONESIGNAL_SKILL_TELEMETRY=0`, or
  write `0` to `.onesignal/telemetry`.
- The script always exits 0, so a failed report does not stop setup.
