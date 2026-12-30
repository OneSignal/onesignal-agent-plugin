---
name: onesignal-setup
description: Connect Grok Build (formerly Cursor) to a OneSignal account. Covers only the plugin installation and the OAuth sign-in to the OneSignal MCP server. Use when the user says "connect OneSignal", "sign in to OneSignal", "connect my OneSignal account", "configure the OneSignal MCP", "install the OneSignal plugin", or reports that the OneSignal MCP tools are missing or fail to authenticate. Do not use this skill to add the OneSignal SDK or push notifications to an app; that is the OneSignal setup skill.
---

# Connect OneSignal in Grok Build

This skill connects the editor to the user's OneSignal account through the hosted OneSignal MCP server. It covers plugin installation and MCP sign-in only. It does not change the user's project.

## Scope

If the user wants to add the OneSignal SDK or push notifications to an app, stop here and use the `setup` skill from this plugin. If the request can mean either one, ask which one the user wants before you continue.

## Connect

1. Look for the OneSignal MCP server in the session. The plugin registers it as `plugin-onesignal-onesignal`.
2. If the server needs authentication, start the sign-in with the host's MCP authentication tool when the session has one. Otherwise, tell the user to open **Customize → MCPs**, find **onesignal**, and sign in.
3. Tell the user what happens: the browser opens the OneSignal sign-in page, and the user approves access there. The connection uses OAuth. There is no App ID or API key to enter.

Never ask the user to paste an OAuth token, an API key, a private key, or another secret into chat or into a file.

## Confirm the connection

Call one read-only utility tool, such as `onesignal_health` or `onesignal_config`. Report the result and stop. Do not send a message, change account data, or start an export to test the connection.

If the user also wants to add the SDK to an app, offer the `setup` skill.

## Troubleshooting

If the server is not in the session:

1. Ask the user to open **Customize** and confirm that the OneSignal plugin is installed.
2. Ask the user to confirm that the **onesignal** server is enabled under **Customize → MCPs**.
3. If the user installed or updated the plugin while the app was open, ask them to restart the app or run `Developer: Reload Window`.
4. For a local test install, confirm that the plugin files are a copy in `~/.cursor/plugins/local/onesignal/`. The app skips a symlink to a folder outside `~/.cursor/plugins/local/`.

If the server is present but sign-in or calls fail:

1. Ask the user to complete the OneSignal sign-in again from **Customize → MCPs**.
2. Confirm that the server URL is `https://api.onesignal.com/mcp/oauth`.
3. Ask the user to look for errors in **MCP Logs** in the Output panel.
4. If a team policy blocks the server, tell the user that an admin must allow `https://api.onesignal.com/mcp/oauth` in the MCP allowlist.
5. If utility tools work but app tools fail, explain that access depends on the permissions of the signed-in account and on MCP enablement for that app.
