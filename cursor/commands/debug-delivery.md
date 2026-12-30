---
name: debug-onesignal-delivery
description: Investigate why a OneSignal message or subscription did not receive a notification.
---

Help me debug OneSignal delivery.

Use read-only checks. Confirm the target app with `list_apps` first. Then identify the channel, message, user or subscription, segment, and recent delivery state. Do not resend or change anything unless I explicitly approve it.

If this is a new SDK integration in my project that has never delivered a push, offer the `verify` skill from this plugin.
