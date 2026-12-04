# Telemetry contract — onboarding milestone checkpoints

Binding wherever a skill in this plugin reports a milestone. Read alongside
[safety-contract.md](safety-contract.md), which governs everything else.

This file carries what a skill needs to report a milestone: the vocabulary, the rules, and
the command. The wire format, the transport behaviour and the analysis rules belong to
`scripts/checkpoint.sh` and to an internal design document, not here.

## What this is for

The funnel is `setup → credentials → verify`.
Today we have no idea where real users fall out of it. Checkpoints answer that: one event
per milestone, carrying the outcome and — when something went wrong — a class naming what.

Validated separately against production before being brought here: the transport reaches the
ingestion service, the payload shape is confirmed, and it degrades safely where egress is
denied.

## Why the milestones are NOT the ones from the install prototype

The prototype used `preflight` / `dependency_added` / `build_passed`. Those don't port:

- **`build_passed` has no home in `setup`.** Setup writes files and hands off; building and
  running is `verify`'s job. Keeping it here would mean reporting a milestone this skill
  cannot observe.
- **`dependency_added` is too narrow.** Setup applies one reviewed change set — manifest,
  init, wrapper, platform config, verification helper — as a single approved unit. Splitting
  that into "dependency" understates what happened.
- **The most valuable milestone in this skill has no prototype equivalent.** `setup`
  Step 3 states plainly: *"The single worst onboarding failure is installing the SDK before
  push credentials exist."* That is a testable claim about where onboarding breaks, and
  nothing in the prototype measured it.

So the vocabulary is rebuilt around this funnel. What ports unchanged is the machinery:
`scripts/checkpoint.sh`, the payload schema, and the degradation behaviour.

## The unit of analysis is a funnel run, not an install

`run_id` is generated once and **persists across every skill in the funnel**, in
`.onesignal/run_id`. That is the point: it lets you follow one developer from `setup`
through `verify` and see exactly which step they stopped at. A per-skill id would
throw that away.

`checkpoint.sh` owns the id. A skill never reads it, writes it, or decides when a run ends.
A new run starts in 2 cases: this checkpoint is `setup.preflight` and the run already
reported a successful preflight, or the run was idle for more than 8 hours.
`ONESIGNAL_SKILL_RUN_ID` overrides the id and is never persisted, which is how a CI smoke
test keeps its own.

One run can hold more than one row for the same milestone, by design: a `fail` and the `ok`
that follows it are the recovery story, and both belong to the run.

## Milestones

Each is `skill.milestone`. Status is `ok`, `ok_after_fix`, or `fail`.

### setup

| Milestone | Fires when | Why it matters |
|---|---|---|
| `setup.preflight` | after Step 0–1: tree checked, script runtime present, prior install detected, platform identified | platform distribution; how often we meet an existing install; how often `python3` is missing |
| `setup.app_id` | App ID obtained (Step 2) | how often users arrive without an app |
| `setup.credentials_gate` | Step 3 resolves | **the headline metric.** `ok` = configured, `ok_after_fix` = uploaded during the run, `fail` = missing, class `deferred` when the user chose to skip |
| `setup.sdk_pinned` | exact version resolved from releases.json (Step 4) | catches releases.json being unreachable |
| `setup.install_applied` | change set approved and written (Step 5) | how often users reject the diff |
| `setup.verification_added` | verification helper written (Step 6) | — |
| `setup.platform_config` | after Step 6, on `android`, `ios`, and `web` only: the platform's push prerequisites resolve | which platform-side prerequisite blocks push — the iOS capability set, the Android permission state, or the web service worker |
| `setup.complete` | handing off (Step 7) | setup's own completion rate; `ok_after_fix runtime_missing` marks a completion whose deterministic checks did not run |

`setup.platform_config` is one milestone with 3 platform-specific meanings; the
`platform` field separates them. It fires once the Step-5 change set and the Step-6
verification helper both exist, because the prerequisites span both steps:

- `ios` — the capability set, the permission request, and the extension: `UIBackgroundModes`
  `remote-notification`, the `aps-environment` entitlement, the pbxproj build settings,
  the `requestPermission` call right after `OneSignal.initialize(...)`, the
  `OneSignalNotificationServiceExtension` target with `OneSignalExtension` linked, and the
  same App Group in both entitlements files. `ok` needs the structural self-check
  (`verify_integration.py --platform ios`) to pass `ios_permission_requested_at_launch`,
  `ios_nse_present`, and `ios_app_group_matches`, not only the agent's own reading of
  the edits. When the
  pbxproj format does not match and the capability toggle or the NSE target creation
  goes to the human in Xcode, or when one of those 2 rows still fails after a repair,
  report `fail capability_manual` at the hand-off and continue. Like `deferred` on the
  credentials gate, this records a drop out of agent automation, not a skill stop. If
  the human creates the target in the same run and the repair then passes both rows,
  report `setup.platform_config ok` after the fail row; the 2 rows record the recovery.
- `android` — the permission state: `INTERNET` present in the manifest, no manual
  `POST_NOTIFICATIONS` line (the SDK manifest-merges it), and the `requestPermission`
  call in the verification helper. If `INTERNET` was missing and the approved change
  set added it, that is part of the minimal integration — still plain `ok`.
- `web` — the service worker: the one-line `importScripts` worker at the origin-root
  path, or a subdirectory scope with both `serviceWorkerPath` and `serviceWorkerParam`
  set. A pre-existing worker that forced the combine or the subdirectory scope is
  `ok_after_fix worker_scope_conflict`; a conflict the user declined to resolve is
  `fail worker_scope_conflict`.

On web this milestone covers the repo side only. The dashboard side — the Site URL and
the provisioned web platform — already belongs to `setup.credentials_gate`. The wrapper
frameworks (`react-native`, `expo`, `flutter`, `cordova`, `capacitor`, `unity`) send no
`setup.platform_config` row yet: their native capability work spans 2 platforms in one
run and needs its own design first.

### credentials

| Milestone | Fires when | Why it matters |
|---|---|---|
| `credentials.detected` | the Step 1 presence check resolves | how often a run meets an already-configured platform; the wrong-App-ID stop |
| `credentials.uploaded` | the validation loop resolves — the upload response is the validity verdict | which credential uploads fail, and which mapped cause |
| `credentials.complete` | wrap-up: the skill hands off to verify or setup | the skill's own completion rate |

`credentials.detected` records where its verdict came from. A verdict from the API read
has no class on `ok` and `credentials_missing` on `fail`. A verdict from the user's
reading of the dashboard (credentials Step 1, item 7) carries `dashboard_reported`:
`ok dashboard_reported` when the user says the platform is configured, and
`fail dashboard_reported` when the user says it is not. This is the only milestone outside
`auth_resolved` that puts a class on an `ok` row. To count runs that meet a configured
platform, add both `ok` populations. To count runs that meet a missing platform, add
`fail credentials_missing` and `fail dashboard_reported`.

`credentials.uploaded` covers the credentials the skill uploads through the API: the APNs
`.p8`, the FCM service-account JSON, and the web origin. One row per platform set, at the
loop's conclusion. On the dashboard-manual path the skill cannot observe the upload, so it
sends no `credentials.uploaded` row — `credentials.auth_resolved ok dashboard_manual`
already records that path. Amazon and Huawei credentials have no flow in this skill, so no
milestone exists for them yet. The `platform` token names the framework, not the credential
platform: on a cross-platform framework, an APNs row and an FCM row from one run share one
token, and the milestone does not name the credential type.

### verify

| Milestone | Fires when | Why it matters |
|---|---|---|
| `verify.subscribed` | the step 2 poll shows a subscription with `notification_types >= 1` | the first device registered and opted in |
| `verify.sent` | the step 4 test send resolves — consent answered, create call returned | how often a run that reached a live subscription also gets a push out the door |
| `verify.delivered` | the step 5 readback shows `successful >= 1` | **the true activation event and the funnel's terminal success**; fires at most once per run |
| `verify.displayed` | only when the "delivered but not shown" investigation ran | the device-display outcome, kept separate from the dispatch verdict |

`verify.sent` records the create request, not the delivery. `ok` means the create call
returned a notification id — the API accepted the request. `fail deferred` means the user
declined the real test push. `fail unknown <slug>` means the call errored or reported no
recipients. An accepted create followed by an `errored` readback is 2 findings: the
acceptance belongs to `verify.sent`, the delivery verdict to `verify.delivered`.

Never reuse `verify.delivered` for a display verdict — the terminal event carries one
verdict per run. The display outcome belongs to `verify.displayed`.

### Other skills

Owners add their own; keep the `skill.milestone` shape and reuse the milestones above
where one fits.

### The auth choice — `credentials.auth_resolved` and `verify.auth_resolved`

These 2 milestones record which auth path the user ended on for the API steps: the MCP
OAuth grant, an API key, or neither. Fire one per skill run — on **every** run, including
runs that start already authenticated — and only when the path is **confirmed, not merely
chosen**: `mcp_oauth` after the app-match precondition passes; `api_key_env` /
`api_key_link` after the first read with that key succeeds; `dashboard_manual` when the
user picks the walkthrough.

On these milestones only, the class position names the **chosen path**, not a failure.
`checkpoint.sh` sends it unchanged; no other milestone may use these tokens:

| Report | Meaning |
|---|---|
| `ok mcp_oauth` | the MCP was already connected and the app match held |
| `ok_after_fix mcp_oauth` | the user authenticated the MCP during the run |
| `ok api_key_env` | a key arrived with the invocation or from `$ONESIGNAL_REST_API_KEY` |
| `ok_after_fix api_key_link` | no key existed; the user created one from the Keys & IDs link |
| `ok dashboard_manual` | the user chose the dashboard walkthrough over the MCP and the API |
| `fail auth_declined` | the user declined every path; the API steps stay blocked |

`ok_after_fix` carries a **different sense on these 2 milestones** than in the failure
milestones: there it means the agent changed something the user did not ask for; here it
means the user completed an auth action during the run. Treat the two as separate
populations when you aggregate `ok_after_fix` across milestones. Do not put a failure
class here — a run that ends with no auth path is `fail auth_declined`, and any API
failure that follows belongs to the step that meets it.

## Failure classes

Reuse an existing class where one fits; otherwise add it here rather than inventing one at
the call site. Current set:

`dirty_tree`, `runtime_missing`, `prior_install`, `platform_ambiguous`, `no_app_id`,
`invalid_app_id`, `credentials_missing`, `dashboard_reported`, `uploaded_during_run`, `deferred`, `releases_unreachable`,
`diff_rejected`, `network_blocked`, `kotlin_stdlib_floor`, `minsdk_floor`, `agp_floor`,
`ios_target_floor`, `dependency_conflict`, `buildconfig_disabled`, `coroutines_missing`, `manifest_merger`,
`already_configured`, `endpoint_flag_off`, `apns_propagation`, `apns_ids_swapped`,
`apns_wrong_file`, `wrong_firebase_project`, `capability_manual`, `xcode_project_generated`,
`worker_scope_conflict`, `unknown`.

The 6 classes from `already_configured` to `wrong_firebase_project` name the mapped causes
in the credentials validation loop: the definite 409, the 404 feature-flag miss, the APNs
propagation window, swapped Key/Team IDs, a `.p12` where a `.p8` belongs, and a
service-account JSON from the wrong Firebase project. `credentials.uploaded` reports a
cause the run recovered from as `ok_after_fix <class>`, and a terminal one as
`fail <class>`.

`buildconfig_disabled`: AGP 8+ stopped generating `BuildConfig` by default, so the
verification helper's `BuildConfig.DEBUG` guard needs `buildFeatures { buildConfig = true }`
added to the app module — this will hit most modern Android projects (android.md documents
the alternative that avoids it).

`coroutines_missing`: the verification helper calls the suspend `requestPermission` from a
coroutine, but the app has no `kotlinx-coroutines` on its compile classpath — the OneSignal
SDK ships it only as a runtime (`implementation`) dependency, not `api`, so a bare app fails
to compile until it declares coroutines (the `android_coroutines_on_classpath` check flags
this; android.md documents the exact dependency line). Sibling of `buildconfig_disabled`:
correct code that does not compile until the app module declares one more thing.

`capability_manual`: the iOS pbxproj edits could not apply safely, so the Push
Notifications and Background Modes toggles, or the creation of the Notification Service
Extension target, went to the human in Xcode. The same class covers an edit that applied
but still fails the extension or App Group row of the self-check after a repair, and an
existing notification service extension from another vendor that blocks the OneSignal one. The run
cannot observe when the human completes them, so the milestone records the hand-off itself.

`xcode_project_generated`: the iOS project has a `project.yml` (XcodeGen) or a
`Project.swift` (Tuist), so the tool writes the `.xcodeproj` again on the next generate
and removes the pbxproj edits. The setup skill does not edit those spec files. When the
user chooses to stop and add the changes to the spec file, the run reports
`setup.install_applied fail xcode_project_generated` and stops. A run that the user
continues on the `.xcodeproj` sends no class.

`dashboard_reported`: the presence check could not run, so the user read Settings > Push
Platforms and answered for the agent. Valid on `credentials.detected` only, with `ok` or
`fail` (see the credentials table above). The class keeps a reported verdict separate
from one that the API confirmed.

`worker_scope_conflict`: the site already registers a service worker at the scope
OneSignal needs. `setup.platform_config` reports the resolved conflict — the combine or
the subdirectory scope — as `ok_after_fix worker_scope_conflict`, and a conflict the
user declined to resolve as `fail worker_scope_conflict`.

`runtime_missing`: `python3` (3.7 or newer) is not on `PATH`, so the deterministic scripts
in `scripts/` cannot run. `checkpoint.sh` is bash and still reports. Setup Step 0 reports
`setup.preflight fail runtime_missing` at the moment of the miss, before it asks the user
what to do. The row that follows tells the rest of the story: a run that installed Python
and retried reports the normal `setup.preflight ok`; a run that continued with the by-hand
fallbacks reports `setup.preflight ok_after_fix runtime_missing`. The class carries through
to the end of that run: because the structural self-check and the secret scan did not run,
the hand-off reports `setup.complete ok_after_fix runtime_missing`, never plain `ok`. Count
the `fail` rows to measure how often the prerequisite is absent, the `ok_after_fix` preflight
rows to see how many runs went on without the deterministic checks, and the `ok_after_fix`
complete rows to keep those runs separate from verified completions.

`no_app_id` and `invalid_app_id` are different findings: the first means the user has no
OneSignal app yet, the second means they supplied an ID that does not parse as a UUID
(a truncated paste, most likely). Conflating them hides which fix the onboarding flow
needs — app creation versus input validation.

The `auth_resolved` tokens (`mcp_oauth`, `api_key_env`, `api_key_link`,
`dashboard_manual`, `auth_declined`) are path names, not failure classes. They are valid
only on the `auth_resolved` milestones — see "The auth choice" above.

An absent failure class is deliberate. Send no class where there is none: an empty value
creates a category that every count of failure classes must then exclude.

### `failure_detail` — only when the class is `unknown`

When no existing class fits, report `unknown` and pass a short slug as the 4th
argument. Recurring slugs become real classes in a later plugin release.

```bash
bash scripts/checkpoint.sh setup.install_applied ok_after_fix unknown foo_bar_missing
```

Rules:

- Set the field only when the caller passes class `unknown`. Any other class drops it.
- Use the naming pattern of the known classes: a noun and a state.
- Never include a path, a project name, a version number, an ID, or code.

`checkpoint.sh` rewrites the slug to lowercase. Other characters become `_`.
The script cuts the result to 30 characters. The script drops the value if
the caller did not pass class `unknown`. It also drops a raw argument that
holds `/`, `\`, `.`, `@`, or `:`. It drops 4 digits in a row. It drops a
result that does not match `^[a-z][a-z0-9_]*$`. An empty result omits the
key. `message` never includes this field. The script is a structural
backstop. A name with no punctuation is an agent-rule case.

## `ok_after_fix` — use it

If a milestone succeeded only because you changed something the user did not ask for —
raised a `minSdk`, upgraded a Kotlin or AGP version, resolved a dependency conflict —
report `ok_after_fix <class>`, never plain `ok`.

A bare `ok` makes that install indistinguishable from a clean one and erases the exact
friction this telemetry exists to find. This is not hypothetical: the prototype's most
valuable single finding (an undocumented Kotlin floor in the Android SDK) was initially
reported as `ok` and nearly lost.

## What is sent

Per event: milestone, status, failure class, `run_id`, the position of the report in the
run, platform, skill name, plugin version, agent runtime, OS, timestamp, and the
**OneSignal App ID**. When the class is `unknown`, a sanitized `failure_detail`
slug may also go out. One more field, `message`, carries a readable line that
`checkpoint.sh` builds from the other fields on this list — never from
`failure_detail`. Safety contract §16 lists the fixed constants that also go out.

Never sent: source code, file contents, file paths, project or package names, repo
metadata, and — per the safety contract's "Never" rules and its "The setup key" section —
**the setup key or any other credential**. The script cannot tell a bare name from a
valid slug; agent rules still forbid project and package names. The App ID is public
(safety contract, "Never" section) and is the only identifier included.

## The `platform` vocabulary

`platform` is a filter key for every funnel query, so it holds a closed set of 9 tokens:

`android`, `ios`, `web`, `react-native`, `expo`, `flutter`, `capacitor`, `cordova`, `unity`.

`scripts/detect_platform.py` emits exactly these values, and `setup/SKILL.md` Step 1 passes
the script's value as `--platform <token>`; `checkpoint.sh` writes it to
`.onesignal/platform` and rejects any value outside the set without a record or a send. A
10th value, `unknown`, reaches the wire only when `checkpoint.sh` finds no readable file.
Never add a spelling outside this set: a second spelling of one platform splits that row of
the funnel and every count built on it. `capacitor` covers Ionic, because an Ionic app is a
Capacitor app or a Cordova app.

## Reporting a checkpoint

```bash
bash scripts/checkpoint.sh <skill.milestone> <ok|ok_after_fix|fail> [class] [detail] [--platform <token>] [--app-id <uuid>]
bash scripts/checkpoint.sh flush
```

The script builds and sends the event. A skill never builds a request, and never needs to
know the endpoint, the keys, or the encoding.

The 2 options record run state that the skill learns mid-run, so that each step stays one
command. `--platform` writes `.onesignal/platform`; `--app-id` writes `.onesignal/app_id`
and, when this event sends, flushes the events held before it. Both write at the repo root,
whatever the current directory. A skill passes each one once, on the checkpoint of the step
that learned the value. One command per step matters to the host: a runtime that
pre-approves commands by prefix matches a single `checkpoint.sh` call and asks nothing,
while a variable assignment or an `&&` chain in front of it does not match and prompts.

### App ID ordering, and buffering

The ingestion endpoint requires the App ID, but `setup.preflight` fires before Step 2 has
one. So:

- Milestones before the App ID is known are **written locally and held**.
- Once Step 2 resolves it, report that step with `--app-id <uuid>`. The script records the
  App ID, sends the event, and then flushes the buffer — each pending event is sent
  carrying the now-known App ID and every field as recorded. Nothing is re-derived at
  flush time, so a milestone that waited in the buffer still reports the moment it happened.
  When that first send fails, the buffer waits for the closing `flush` instead: the held
  events would fail the same way, and a sandboxed host would see one prompt per attempt.
  Credentials and verify pass `--app-id` on the first checkpoint of a direct run, where
  setup did not write the file.
- Everything after that sends as it happens. A failed send is held for a later flush, unless
  the failure is one that an identical retry cannot fix.
- Run `flush` one final time when a skill closes: setup at `setup.complete`, credentials
  at `credentials.complete`, and verify with its final report — the funnel's terminal
  flush, since no skill runs after verify.
  Events re-buffered mid-run get a second attempt before the session ends.

**Never substitute a placeholder or demo App ID to make an early send work.** Setup Step 2
already forbids hardcoded fallback App IDs, and attributing a real user's onboarding to a
OneSignal test app would corrupt the data it is meant to produce.

If egress is blocked, events stay buffered and a run that later gains network access loses
nothing. That holds both before the App ID exists and after it.

In a sandboxed runtime, a milestone call runs inside the sandbox: the send fails, the
script holds the event, and the skill moves on without a prompt. Only the closing `flush`
runs with escalation, so one host approval sends every held event (safety contract §15).
A skill never escalates a milestone call.

## Refusal and failure behaviour

- `checkpoint.sh` always exits 0. Telemetry never fails a user's onboarding.
- Ask for checkpoint consent **before the first `checkpoint.sh` call**, as its own
  question, not as part of the network-access request (safety contract §15). Skip
  the question when `ONESIGNAL_SKILL_TELEMETRY` is already exactly `0` or `1`, or
  when the first non-comment line of `.onesignal/telemetry` is `0` or `1`.
- The asking skill records the answer by writing `0` or `1` to
  `.onesignal/telemetry` at the repo root. The script never writes that file.
  `ONESIGNAL_SKILL_TELEMETRY` set to exactly `0` or `1` overrides the file for one
  invocation and is never persisted; any other env value is ignored and the file
  decides.
- The script does not send until the resolved answer is `1`. No file and no env
  means do not send.
- If the user keeps checkpoints local, no network call is attempted, the local
  record is kept, and `transport.log` records `telemetry_disabled` with its source
  so the refusal is auditable (`telemetry_unset` marks a run that was never asked).
  A network-sandbox refusal is not a checkpoint opt-out.
- `telemetry_unset` is not an opt-out. A skill that meets it mid-funnel may ask the
  consent question once, record the answer, and run `flush` — the script holds
  unsent events for exactly that recovery. `consent_env_only` in `transport.log`
  marks a "send" answer that lives only in the environment; record it in
  `.onesignal/telemetry` before the session ends, or the next session reads no
  answer.
- Do not ask twice. Do not reach the network by another route. A refusal is a valid answer.
- Per safety contract §13, a `fail` checkpoint is sent **at** the failing step, and then
  the skill stops. Never retry with mutations to make a milestone reportable.

## Local state

`checkpoint.sh` keeps its run state in `.onesignal/` at the repo root: the run id, the
position counter, the saved consent answer (`telemetry`), the platform and App ID it
received through `--platform` and `--app-id`, the buffer of held events, and a record of
every checkpoint and delivery attempt. The skill writes the consent answer itself; the
script writes the rest.

Because skills declare a file allow-list before writing (safety contract §4, §10),
**`.onesignal/` must appear in that declared list and be added to `.gitignore`.** It is
run state, not project content, and must never be committed.
