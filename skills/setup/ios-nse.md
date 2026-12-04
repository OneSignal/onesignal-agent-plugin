# iOS Notification Service Extension and App Group

Reference for the `setup` skill, loaded from [ios.md](ios.md). The Notification Service Extension (NSE) and the App Group are part of the default native iOS install: images, action buttons, badge counts, and confirmed delivery all run inside the extension, and the extension reads the SDK's state through the App Group. Without them a plain push still arrives, so the omission is silent. `<plugin>` has the meaning [SKILL.md](SKILL.md) defines.

## Required outcomes

- The `OneSignalNotificationServiceExtension` target exists and builds.
- The NSE target links `OneSignalExtension` (SPM) or the `OneSignal/OneSignal` pod (CocoaPods).
- The App Group `group.__MAIN_APP_BUNDLE_ID__.onesignal` is in the entitlements of **both** the main app target and the NSE target, with the same string.
- The NSE deployment target equals the main app target's.
- `NotificationService` forwards to `OneSignalExtension.didReceiveNotificationExtensionRequest`.
- The main app embeds the `.appex` in an `Embed Foundation Extensions` build phase.

## App Group rules

Build the group name from the **main app target's** Bundle ID, never the extension's:

- Correct: `group.com.example.myapp.onesignal`
- Wrong: `group.com.example.myapp.OneSignalNotificationServiceExtension.onesignal`

If the project already uses a different App Group for OneSignal, keep it, and add `OneSignal_app_groups_key` with that name to the `Info.plist` of both targets. With automatic signing, Xcode registers the group with the Apple team on the next device build; a physical-device build still needs a valid team.

## Files — write the 3 templates as-is

Create `OneSignalNotificationServiceExtension/` next to the `.xcodeproj` and write:

| Template | Destination | Substitution |
|---|---|---|
| [assets/ios/NotificationService.swift.tmpl](assets/ios/NotificationService.swift.tmpl) | `OneSignalNotificationServiceExtension/NotificationService.swift` | none |
| [assets/ios/OneSignalNotificationServiceExtension-Info.plist.tmpl](assets/ios/OneSignalNotificationServiceExtension-Info.plist.tmpl) | `OneSignalNotificationServiceExtension/Info.plist` | none |
| [assets/ios/OneSignalNotificationServiceExtension.entitlements.tmpl](assets/ios/OneSignalNotificationServiceExtension.entitlements.tmpl) | `OneSignalNotificationServiceExtension/OneSignalNotificationServiceExtension.entitlements` | `__MAIN_APP_BUNDLE_ID__` → the main app target's Bundle ID |

Do not hand-write `NotificationService.swift`: the plugin repository compile-checks the template against a stub of `OneSignalExtension.h`, and the 2 calls in it are the only ones the extension needs. Use Swift unless the project is Objective-C only; for an Objective-C project, set `NSExtensionPrincipalClass` to `NotificationService` without the `$(PRODUCT_MODULE_NAME).` prefix.

Add the same App Group to the **main app** `.entitlements`, next to `aps-environment`:

```xml
<key>com.apple.security.application-groups</key>
<array>
	<string>group.__MAIN_APP_BUNDLE_ID__.onesignal</string>
</array>
```

## Add the NSE target to `project.pbxproj`

Prefer the text edit: the user's host usually has no Xcode UI, and the objects below are what File ▸ New ▸ Target writes. Preview them in the Step-5 diff like every other pbxproj edit (safety contract §5).

**Hand-off when the pbxproj format does not match the objects below.** Write no NSE part: no `OneSignalNotificationServiceExtension/` folder, no files, no App Group, and no product link. Xcode writes its own folder and files when it creates the target, so a folder from the agent collides with them. The rest of the install continues. Then:

1. Report `setup.platform_config fail capability_manual` ([ios.md](ios.md) → Checkpoint).
2. Give the human the step: File ▸ New ▸ Target ▸ Notification Service Extension, named `OneSignalNotificationServiceExtension`, embedded in the main app.
3. When the user says the target exists, go to step 0 below. Step 0 finds the new target and repairs it, including the 3 template files.
4. Run the step-7 check and `verify_integration.py --platform ios`. If `ios_nse_present` and `ios_app_group_matches` pass, report `setup.platform_config ok`. The `fail` row and then the `ok` row record the recovery.

If the user does not create the target in this run, the `fail` row stays the last row.

Every object needs a unique 24-character hex ID. The labels `NSE0000000000000000000A`, `NSE0000000000000000000B`, and the others below are names, not valid IDs: replace each one with a new 24-character uppercase hex ID, and check that none collides with an existing ID. Replace `__MAIN_APP_BUNDLE_ID__` (the main app target's Bundle ID, the same value as in the entitlements template), `<PROJECT_OBJECT_ID>`, and the deployment target with the project's values. No placeholder may remain in a written file.

### 0. Check for an existing target first

pbxproj objects cannot hold the `onesignal:managed v1` marker, so a second run cannot find its own objects by the marker. Before you add anything, search `project.pbxproj` for every target with `productType = "com.apple.product-type.app-extension"`. A target is a notification service extension when its `Info.plist` has `NSExtensionPointIdentifier` = `com.apple.usernotifications.service`, or when its sources have a `UNNotificationServiceExtension` subclass.

- **A OneSignal extension** — a target named `OneSignalNotificationServiceExtension`, or a notification service extension whose subclass calls `OneSignalExtension`. Do not add the objects below (safety contract §2): repair the existing target instead. Compare it with the "Required outcomes" list, and put only the missing parts in the Step-5 diff (the product link, the App Group, the embed phase, or the 3 files). A target that Xcode just created for the hand-off has its own `NotificationService.swift` and `Info.plist`: replace both with the templates.
- **Another notification service extension** — from another push vendor or from the app itself, with no `OneSignalExtension` call. **STOP and ask.** Do not add a second extension: iOS runs only one notification service extension for a notification, and the agent does not merge code into another vendor's extension. Name the target, then ask one structured question (safety contract §14) with these 2 options, in this order:
  1. "Continue without the OneSignal extension; I will add OneSignal to my extension later"
  2. "Stop the setup"

  On option 1, write no NSE part, report `setup.platform_config fail capability_manual`, and continue the rest of the install. In the Step-8 summary, list what the existing extension needs: the 2 `OneSignalExtension` calls from [assets/ios/NotificationService.swift.tmpl](assets/ios/NotificationService.swift.tmpl), the `OneSignalExtension` product link, and the App Group in both entitlements files. On option 2, stop before the Step-5 diff.

### 1. Product reference

```text
NSE0000000000000000000A /* OneSignalNotificationServiceExtension.appex */ = {isa = PBXFileReference; explicitFileType = "wrapper.app-extension"; includeInIndex = 0; path = OneSignalNotificationServiceExtension.appex; sourceTree = BUILT_PRODUCTS_DIR; };
```

Add the reference to the `children` list of the `Products` `PBXGroup`.

### 2. Native target and build phases

```text
NSE0000000000000000000E /* OneSignalNotificationServiceExtension */ = {
	isa = PBXNativeTarget;
	buildConfigurationList = NSE0000000000000000000F /* Build configuration list */;
	buildPhases = (
		NSE0000000000000000000B /* Sources */,
		NSE0000000000000000000C /* Frameworks */,
		NSE0000000000000000000D /* Resources */,
	);
	buildRules = (
	);
	dependencies = (
	);
	name = OneSignalNotificationServiceExtension;
	productName = OneSignalNotificationServiceExtension;
	productReference = NSE0000000000000000000A /* OneSignalNotificationServiceExtension.appex */;
	productType = "com.apple.product-type.app-extension";
};
NSE0000000000000000000B /* Sources */ = {
	isa = PBXSourcesBuildPhase;
	buildActionMask = 2147483647;
	files = (
	);
	runOnlyForDeploymentPostprocessing = 0;
};
NSE0000000000000000000C /* Frameworks */ = {
	isa = PBXFrameworksBuildPhase;
	buildActionMask = 2147483647;
	files = (
	);
	runOnlyForDeploymentPostprocessing = 0;
};
NSE0000000000000000000D /* Resources */ = {
	isa = PBXResourcesBuildPhase;
	buildActionMask = 2147483647;
	files = (
	);
	runOnlyForDeploymentPostprocessing = 0;
};
```

Add `NSE0000000000000000000E` to the `targets` list of the `PBXProject` object.

### 3. File group for the NSE folder

**Xcode 16+ synchronized-group projects** (the pbxproj already has `PBXFileSystemSynchronizedRootGroup` objects): add a synchronized group, and exclude `Info.plist` and the entitlements file from the resource copy, or the build fails with "Multiple commands produce Info.plist".

```text
NSE00000000000000000012 /* OneSignalNotificationServiceExtension */ = {
	isa = PBXFileSystemSynchronizedRootGroup;
	exceptions = (
		NSE00000000000000000013 /* PBXFileSystemSynchronizedBuildFileExceptionSet */,
	);
	path = OneSignalNotificationServiceExtension;
	sourceTree = "<group>";
};
NSE00000000000000000013 /* PBXFileSystemSynchronizedBuildFileExceptionSet */ = {
	isa = PBXFileSystemSynchronizedBuildFileExceptionSet;
	membershipExceptions = (
		Info.plist,
		OneSignalNotificationServiceExtension.entitlements,
	);
	target = NSE0000000000000000000E /* OneSignalNotificationServiceExtension */;
};
```

Add the group to the main `PBXGroup`'s `children`, and set `fileSystemSynchronizedGroups = ( NSE00000000000000000012 /* OneSignalNotificationServiceExtension */, );` on the NSE native target.

**Classic projects** (`PBXGroup` / `PBXFileReference`): add a `PBXFileReference` for each of the 3 files, group them in a `PBXGroup` under the main group, and add a `PBXBuildFile` for `NotificationService.swift` to the NSE `Sources` phase's `files`. Do not add `Info.plist` or the entitlements file to any build phase.

### 4. Build configurations

Copy these settings from the main app target's configuration with the same `name` (Debug to Debug, Release to Release):

- `IPHONEOS_DEPLOYMENT_TARGET`, `SWIFT_VERSION`, and `TARGETED_DEVICE_FAMILY`.
- `MARKETING_VERSION` and `CURRENT_PROJECT_VERSION`. App Store Connect rejects an extension whose version differs from the app's. The extension's `Info.plist` reads both settings. If the main app has no such build settings (an older project keeps literal values in its `Info.plist`), set both on the NSE to the literal values from the app's `Info.plist`.
- `CODE_SIGN_STYLE` and `DEVELOPMENT_TEAM`. If the main app has no `DEVELOPMENT_TEAM`, do not guess a team: leave the line out, and check the build on the Simulator, which needs no team. In the Step-8 summary, tell the user to select a team on both targets (Signing & Capabilities) before a device build.

```text
NSE00000000000000000010 /* Debug */ = {
	isa = XCBuildConfiguration;
	buildSettings = {
		CODE_SIGN_ENTITLEMENTS = OneSignalNotificationServiceExtension/OneSignalNotificationServiceExtension.entitlements;
		CODE_SIGN_STYLE = Automatic; /* the MAIN APP target's value */
		CURRENT_PROJECT_VERSION = 1; /* the MAIN APP target's value */
		DEVELOPMENT_TEAM = ABCDE12345; /* the MAIN APP target's value; omit if it has none */
		GENERATE_INFOPLIST_FILE = YES;
		INFOPLIST_FILE = OneSignalNotificationServiceExtension/Info.plist;
		IPHONEOS_DEPLOYMENT_TARGET = 17.0; /* the MAIN APP target's value */
		LD_RUNPATH_SEARCH_PATHS = (
			"$(inherited)",
			"@executable_path/Frameworks",
			"@executable_path/../../Frameworks",
		);
		MARKETING_VERSION = 1.0; /* the MAIN APP target's value */
		PRODUCT_BUNDLE_IDENTIFIER = __MAIN_APP_BUNDLE_ID__.OneSignalNotificationServiceExtension;
		PRODUCT_NAME = "$(TARGET_NAME)";
		SKIP_INSTALL = YES;
		SWIFT_EMIT_LOC_STRINGS = YES;
		SWIFT_VERSION = 5.0; /* the MAIN APP target's value */
		TARGETED_DEVICE_FAMILY = "1,2"; /* the MAIN APP target's value */
	};
	name = Debug;
};
NSE0000000000000000000F /* Build configuration list for PBXNativeTarget "OneSignalNotificationServiceExtension" */ = {
	isa = XCConfigurationList;
	buildConfigurations = (
		NSE00000000000000000010 /* Debug */,
		NSE00000000000000000011 /* Release */,
	);
	defaultConfigurationIsVisible = 0;
	defaultConfigurationName = Release;
};
```

### 5. Embed the extension in the main app target

```text
NSE00000000000000000016 /* PBXContainerItemProxy */ = {
	isa = PBXContainerItemProxy;
	containerPortal = <PROJECT_OBJECT_ID> /* Project object */;
	proxyType = 1;
	remoteGlobalIDString = NSE0000000000000000000E;
	remoteInfo = OneSignalNotificationServiceExtension;
};
NSE00000000000000000017 /* PBXTargetDependency */ = {
	isa = PBXTargetDependency;
	target = NSE0000000000000000000E /* OneSignalNotificationServiceExtension */;
	targetProxy = NSE00000000000000000016 /* PBXContainerItemProxy */;
};
NSE00000000000000000014 /* OneSignalNotificationServiceExtension.appex in Embed Foundation Extensions */ = {isa = PBXBuildFile; fileRef = NSE0000000000000000000A /* OneSignalNotificationServiceExtension.appex */; settings = {ATTRIBUTES = (RemoveHeadersOnCopy, ); }; };
NSE00000000000000000015 /* Embed Foundation Extensions */ = {
	isa = PBXCopyFilesBuildPhase;
	buildActionMask = 2147483647;
	dstPath = "";
	dstSubfolderSpec = 13;
	files = (
		NSE00000000000000000014 /* OneSignalNotificationServiceExtension.appex in Embed Foundation Extensions */,
	);
	name = "Embed Foundation Extensions";
	runOnlyForDeploymentPostprocessing = 0;
};
```

On the **main app** target, append `NSE00000000000000000015 /* Embed Foundation Extensions */` to the end of `buildPhases` (after the last existing build phase), and `NSE00000000000000000017 /* PBXTargetDependency */` to `dependencies`.

### 6. Link the OneSignal product to the NSE target

**SPM:**

```text
NSE00000000000000000008 /* OneSignalExtension */ = {
	isa = XCSwiftPackageProductDependency;
	package = <ONESIGNAL_PACKAGE_REFERENCE_ID> /* XCRemoteSwiftPackageReference "OneSignal-XCFramework" */;
	productName = OneSignalExtension;
};
NSE00000000000000000009 /* OneSignalExtension in Frameworks */ = {isa = PBXBuildFile; productRef = NSE00000000000000000008 /* OneSignalExtension */; };
```

Add the `PBXBuildFile` to the NSE `Frameworks` phase's `files`, and `packageProductDependencies = ( NSE00000000000000000008 /* OneSignalExtension */, );` to the NSE native target. The `XCRemoteSwiftPackageReference` for `https://github.com/OneSignal/OneSignal-XCFramework` is the one the app target already uses ([ios.md](ios.md) → Dependency); add it to the `PBXProject`'s `packageReferences` first if the project has none.

**CocoaPods:** skip the SPM objects. Add the NSE target block to the `Podfile` with the resolver's `--line-format podfile-nse` output, then run `pod install`. The block lists the same subspecs as the app target, including `OneSignal/OneSignalLocation` on a location opt-in. Different subspec sets make the build stop with "Multiple commands produce" ([ios.md](ios.md) → Dependency).

```ruby
target 'OneSignalNotificationServiceExtension' do
  pod 'OneSignal/OneSignal', 'X.Y.Z' # onesignal:managed v1 — the resolver's exact pin, the same as the app target
  pod 'OneSignal/OneSignalInAppMessages', 'X.Y.Z' # onesignal:managed v1
end
```

### 7. Check the edit

Run `xcodebuild -list -project <App>.xcodeproj -scmProvider system`. A malformed pbxproj fails at once; a good one lists both targets. Then build with `-scmProvider system` ([ios.md](ios.md)); on a CocoaPods project, build the workspace that `pod install` writes (`-workspace <App>.xcworkspace -scheme <App>`), because a `-project` build does not link the pods: no `No such module 'OneSignalExtension'`, and the built app has `PlugIns/OneSignalNotificationServiceExtension.appex`. Keep code signing on: a build with signing disabled drops `aps-environment` and the App Group from the binary, and the SDK then reports the Push capability as missing.

## Troubleshooting

| Issue | Fix |
|---|---|
| Push arrives, image missing | The NSE is absent or does not run: check the target exists, embeds in the app, links `OneSignalExtension`, and matches the app's deployment target |
| No confirmed delivery | The App Group differs between the targets, the NSE is missing, or the plan does not show it (paid plans only) |
| Badge does not update | The App Groups capability is missing from one target |
| `No such module 'OneSignalExtension'` | The product or pod is not linked to the NSE target |
| "Multiple commands produce Info.plist" | Exclude `Info.plist` through the `PBXFileSystemSynchronizedBuildFileExceptionSet` (step 3) |
| App Group works in the simulator, fails on a device | Select a valid Apple team so Xcode registers the group, or register it in the Apple Developer portal |
