---
name: notifications
description: >
  Architect, design, implement, audit, and debug mobile notification systems, push pipelines
  (FCM HTTP v1 / APNs HTTP/2), live surfaces (iOS Dynamic Island & Live Activities, Android 16
  ProgressStyle Live Updates), floating chat/overlays (Bubbles API, WindowManager, PiP),
  OS shell entry points (App Shortcuts, Quick Actions, TileService, ControlWidget, Glance/WidgetKit,
  App Links / Universal Links), OTP auto-fill security (SMS Retriever, User Consent, Android 15/17
  redaction, iOS Domain-Bound OTP), OEM battery-killer resilience, sideloaded APK vs. Google Play
  policy boundaries, and cross-version compatibility across Android, iOS, React Native, Flutter,
  and Capacitor. Use whenever designing notification flows, diagnosing missing/delayed pushes,
  choosing between notifications vs. overlays vs. background services, handling FGS/WorkManager/BGTask
  quotas, migrating legacy devices (Android 10–17 / iOS 14–26), or running a /notifications audit.
specialized: none
state: stable
last_updated_at: 2026/12/23
argument-hint: "[architect|audit|troubleshoot] [notification scope]"

---

# Mobile Notification Systems & OS Boundaries Playbook (`/notifications`)

Mobile engineers routinely collapse banners, floating chat orbs, lock-screen media players, Picture-in-Picture videos, live delivery cards, and full-screen login prompts under one label: **"notifications."** That conflation is the #1 root cause of broken cross-platform architectures, Play Store / App Store rejections, and silent delivery failures across OEMs and OS upgrades.

**Core Architectural Law:** Your app never owns the screen, lock screen, CPU, or notification shade. Both Android and iOS act as strict arbiters (`SystemUI` / `SpringBoard`). Treat your app strictly as an **Intent Producer** submitting honest, semantic contracts (`MessagingStyle`, `CallStyle`, `MediaSession`, `ActivityKit`, `ProgressStyle`, `WorkManager`), never fighting the OS with spoofed foreground services, raw overlays, or undocumented background loops.

---

## 1. Separate the Four OS Layers First (Mandatory Triage)

Before writing a single line of code, classify which OS subsystem actually owns the feature:

| Layer | OS Owner | Examples | Cross-Platform Reality |
|---|---|---|---|
| **Layer 1: True Notification System** | `NotificationManager` / `UNUserNotificationCenter` | FCM/APNs alerts, `MessagingStyle` direct reply, `BigPictureStyle`, `CallStyle`, grouped alerts, lock-screen cards | Core concepts exist on both OSes; Android adds Channels & `NotificationListenerService`, iOS enforces uniform templates & Interruption Levels. |
| **Layer 2: Windowing & Live Surfaces** | `WindowManager` / `SystemUI` / `SpringBoard` | PiP, `Bubbles API`, `SYSTEM_ALERT_WINDOW`, Freeform/DeX/Stage Manager, Live Activities / Dynamic Island, Android 16 Live Updates | **Not standard notifications.** PiP & Live Activities exist on iOS; arbitrary overlays (`SYSTEM_ALERT_WINDOW`) and floating phone windows are **Android-only**. |
| **Layer 3: Background & System Services** | `ActivityManager` / `JobScheduler` / `dasd` | Foreground Services (FGS), `WorkManager`, `BGTaskScheduler`, `BOOT_COMPLETED`, `VpnService`, `AccessibilityService` | Android enforces tightening bounded caps (Android 8–16); iOS suspends apps after ~30s and bans boot receivers / generic persistent services. |
| **Layer 4: In-App UI** | App Viewport Only | `Snackbar`, custom in-app banners, dialogs | Completely invisible to OS shade, lock screen, Focus/DND modes, and notification history. |

---

## 2. Classify Every Restriction by Its Enforcement Gate (`G1`–`G4`)

Never say an API is "blocked" without identifying **which gate** enforces it—because personal sideloaded Android APKs behave completely differently from Google Play / App Store releases:

| Gate | Name | Works in Sideloaded Android APK? | Open to Indie Devs? | Enforcement Mechanism |
|---|---|---|---|---|
| **`G1`** | **OS Technical Gate** | Only if code obeys OS contract | Yes | Kernel/runtime silently ignores call, throws exception, or terminates process (e.g., `setColorized(true)` requires active FGS; iOS kills apps failing to report `CallKit` on VoIP push; Android 15 6h `dataSync` cap; Android 12 Notification Trampoline ban). |
| **`G2`** | **Store Policy Gate** | **Yes (unrestricted locally)** | Yes (in approved domain) | OS executes freely; Google Play / App Store review rejects non-compliant releases (e.g., `specialUse` FGS, `USE_FULL_SCREEN_INTENT` outside calls/alarms, `REQUEST_IGNORE_BATTERY_OPTIMIZATIONS`, ad-blocking `VpnService`). |
| **`G3`** | **Entitlement / Pre-Approval Gate** | No (locked until granted) | Yes (via formal form) | Public SDK API stays disabled without signed approval (e.g., iOS `Critical Alerts`, `Family Controls`, `CarPlay`; Play `READ_SMS`/`CALL_LOG` declarations). |
| **`G4`** | **System / OEM / Enterprise Lock** | No (requires ADB/Shizuku/Root/MDM) | No | Locked behind `Platform Signing Key`, `@SystemApi`, private frameworks, or `Device Owner` (e.g., `IA_SETTINGS`, `Google Prompt`, Realme `FlexDrop`, Apple Maps lock-screen takeover). |

---

## 3. Reference Routing Table (`references/` — Progressive Disclosure)

Load **only** the reference files needed for the current task (or all relevant ones during a full `/notifications` audit):

| Reference File | Load When Working On... |
|---|---|
| `references/01-os-layers-and-architecture-model.md` | Starting a mobile notification architecture, separating the 4 OS layers, translating user-visible features (Rosetta Stone), or evaluating Android vs. iOS parity. |
| `references/02-anatomy-templates-actions-and-wake.md` | Delivery sources, surfaces, dots vs. badges, 2-level grouping, `MessagingStyle`/`RemoteInput`, `CallStyle` vs. `CallKit`, 5-slot `MediaStyle` vs. `Now Playing`, action limits, `RemoteViews`/`ContentExtension`, `setColorized`, chronometers, lock-screen wake & Interruption Levels. |
| `references/03-push-pipeline-tokens-and-foreground-routing.md` | FCM HTTP v1 vs. APNs HTTP/2 payloads, notification-vs-data-only trap, token rotation & logout revocation, deduplication, foreground suppression, badge sync, `PendingIntent` collisions, Trampoline ban, Cold/Warm/Foreground routing, App/Universal/Deferred Links, permission priming & Channel governance. |
| `references/04-live-surfaces-overlays-and-shell-entry-points.md` | Dynamic Island & Live Activities vs. OEM capsules vs. Android 16 `ProgressStyle` Live Updates, GPS nav, `Bubbles API` vs. `WindowManager`, Bullet Notifications / `NotificationListenerService` / Flash Alerts, PiP & Multi-Window, App Shortcuts / Quick Actions, Settings slots / `Settings.bundle`, `TileService` / `ControlWidget`, Glance / `WidgetKit`. |
| `references/05-privileges-oems-battery-and-sideloading.md` | Android 3-tier vs. Apple 2-tier privilege model, Standard Contract, OEM battery killers (`PowerKeeper`/Samsung/Realme) & longevity, Linux UIDs (`10000+`/`2000` Shizuku/`1000`/`0` Root/SELinux/AVB), Sideloaded APK vs. Google Play 6-domain policy matrix, Restricted Settings (ECM), & OS Red Line. |
| `references/06-otp-security-and-version-compatibility.md` | Zero-permission `SMS Retriever` 11-char hash, `SMS User Consent`, Android 15 OTP redaction & Android 17 3h delay, iOS Domain-Bound OTP, Android 10–16 evolution, 4 compatibility patterns (AndroidX Compat, `#available`, Adapter/Strategy, `minSdk`), localization & accessibility. |
| `references/07-hard-limits-quotas-and-deprecation-reference.md` | Exact numeric/time/RAM ceilings across FGS, `WorkManager`, Doze, `BGTaskScheduler`, FCM/APNs, Extensions, Live Activities, Widgets, Overlays, Bubbles, PiP, Geofencing, Sideloading, and the 11-item Deprecated API Graveyard. |
| `references/08-cross-platform-playbooks.md` | Implementing notifications cleanly in **React Native / Expo / Notifee**, **Flutter**, and **Ionic / Capacitor** (background isolates, native Swift extension targets, parity boundaries). |
| `references/09-audit-checklists-anti-patterns-and-verification.md` | Running a `/notifications` audit: 16-area checklist, stack-specific grep red flags, 7-field finding format, 5 Hostile Verification Suites, and 6 Worked Self-Tests (Scenarios A–F). |

---

## 3B. Before & After Examples Routing Table (`examples/`)

Load the matching contrast-pair file **before** writing or fixing code. Every pair provides `❌ BEFORE`, exact runtime failure, `✅ AFTER`, and verification checks:

| Example File | Load When Implementing or Fixing... |
|---|---|
| `examples/01-android-templates-channels-and-trampoline-fix.md` | Partitioned Channels + Android 13 `POST_NOTIFICATIONS`, Trampoline ban + `PendingIntent` `FLAG_IMMUTABLE`/unique `requestCode` + `TaskStackBuilder`, `setColorized` FGS gate, `NotificationCompat.CallStyle`. |
| `examples/02-ios-push-extensions-actions-and-live-activities.md` | Foreground `willPresent` + active-thread suppression, deterministic `actions[0..1]` ordering, `UNNotificationServiceExtension` (30s/24 MB + badge sync), `PushKit`+`CallKit` crash guard, `#available(iOS 16.1, *)` Live Activity fallback. |
| `examples/03-backend-push-payloads-and-token-lifecycle.md` | FCM v1 `data`-only vs. `notification` trap + `collapse_key` + dedup, APNs HTTP/2 mandatory `apns-push-type` + `interruption-level` + `apns-collapse-id`, logout token/notification/Live-Activity purge. |
| `examples/04-compat-adapter-otp-and-fgs-timeouts.md` | Adapter/Strategy (`WindowManager` vs. `Bubbles API`), `SMS Retriever` + iOS Domain-Bound OTP vs. banned `READ_SMS`, Android 15 `onTimeout()` FGS compliance + server-driven push replacement. |
| `examples/05-audit-finding-and-verification-harness.md` | Golden 7-field `/notifications` audit finding + ADB test commands for Doze, Standby Buckets, Trampolines, FGS timeouts, and Sideload ECM. |

### Anchor Contrast (Why Trampolines, Single Channels & `requestCode = 0` Break Production)

```kotlin
// ❌ BEFORE: Single channel, Trampoline BroadcastReceiver (silently blocked on Android 12+),
//           mutable PendingIntent (crashes Android 12+), requestCode=0 (overwrites other chats!).
val pi = PendingIntent.getBroadcast(ctx, 0, Intent(ctx, ClickTrampolineReceiver::class.java), 0)
val n = NotificationCompat.Builder(ctx, "general").setContentIntent(pi).build()

// ✅ AFTER: Dedicated channel, direct Activity PendingIntent via TaskStackBuilder (zero trampoline),
//           FLAG_IMMUTABLE, unique per-thread requestCode, & Android 13+ permission guard.
val stack = TaskStackBuilder.create(ctx).addNextIntentWithParentStack(ChatActivity.intent(ctx, threadId))
val pi = stack.getPendingIntent(threadId.hashCode(), PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
val n = NotificationCompat.Builder(ctx, Channels.MESSAGES).setContentIntent(pi).setAutoCancel(true).build()
```

---

## 4. Operating Modes

### Mode A: Architecting a New Notification / Push System
1. Load `01`, `02`, `03`, `07`, plus `08` (if cross-platform) and matching `examples/01`–`03`.
2. Classify every requested surface across the **4 OS Layers** and **4 Enforcement Gates (`G1`–`G4`)**.
3. Define the **Channel Taxonomy** (Android) + **Interruption Levels & Categories** (iOS) + **Token Lifecycle & Logout Purge** contract before coding.
4. Keep continuous monitoring/polling **off-device on a backend** waking handsets via push—the only unbounded, OEM-resilient cross-platform pattern.

### Mode B: Running a `/notifications` Codebase Audit
1. Inspect actual source files (`AndroidManifest.xml`, `Info.plist`, `.entitlements`, push handlers, channel builders, `NotificationServiceExtension`, backend FCM/APNs senders). NEVER give ungrounded generic advice.
2. Load `references/09-audit-checklists-anti-patterns-and-verification.md`, `references/07-hard-limits-quotas-and-deprecation-reference.md`, and `examples/05-audit-finding-and-verification-harness.md`.
3. Run the **16-Area Checklist** and **Stack Grep Red Flags**.
4. Report every finding using the **Mandatory 7-Field Finding Format**, tagged with Priority (`P0`/`P1`/`P2`), Gate (`G1`–`G4`), and Epistemic Status (`Confirmed Defect` | `Architectural Risk` | `Unverified Recommendation`).

### Mode C: Targeted Troubleshooting or Migration
Load only the relevant 1–2 `references/` files + matching `examples/` file (e.g., `references/05` + `07` for OEM delays & Android 15 FGS timeouts; `references/06` + `examples/04` for OTP migration or Android 10→16 compatibility).

---

## 5. Twelve Non-Negotiable Red-Line Rules (`G1`/`G2` Blockers)

1. **Zero Notification Trampolines:** On Android 12+, `PendingIntent` MUST target an `Activity` directly—never a `BroadcastReceiver`/`Service` that calls `startActivity()`.
2. **Zero Silent `POST_NOTIFICATIONS` Failure:** Check `SDK_INT >= 33` and prime/request `POST_NOTIFICATIONS` contextually; never fire unguarded notifications assuming pre-Android-13 opt-out.
3. **Zero Single-Channel Catch-Alls:** Partition Android channels from day one (`critical`, `messages`, `updates`, `marketing`); channels are immutable once created.
4. **Zero Unreported iOS VoIP Pushes:** Every `PushKit` VoIP push MUST call `CXProvider.reportNewIncomingCall` immediately or iOS terminates the app and revokes push delivery.
5. **Zero Unbounded Background Polling Loops:** Never build continuous polling via `dataSync` FGS (6h/24h Android 15 cap), `WorkManager` (<15m clamped), or iOS `BGAppRefreshTask` (~30s); run continuous watching off-device and push.
6. **Zero `PendingIntent` Mutability or Collision Bugs:** Always set `FLAG_IMMUTABLE` (or `FLAG_MUTABLE` *only* for `RemoteInput`/Bubbles) and a unique per-entity `requestCode`.
7. **Zero Stale Multi-User Token Leaks:** On explicit logout or account switch, revoke the device push token on the backend, cancel active OS notifications, clear badge to `0`, and end all Live Activities.
8. **Zero Unhandled `onTimeout()` on Android 14–15 FGS:** Every time-limited FGS (`shortService`, `dataSync`, `mediaProcessing`) MUST implement `onTimeout()` calling `stopSelf()` immediately to avoid ANR crashes.
9. **Zero Domain-Locked Template Abuse:** Never use `CallStyle`, `Full-Screen Intent`, or `CallKit` outside genuine calls/alarms, or `setColorized(true)` without an active Foreground Service.
10. **Zero `READ_SMS` / Listener OTP Scraping:** Use `SMS Retriever API` (11-char hash) or `SMS User Consent API` on Android Play builds and `@domain #code` Domain-Bound OTP on iOS; Android 15 redacts OTPs from untrusted listeners.
11. **Zero Hardcoded Unchecked SDK/iOS Calls:** Guard OS-specific APIs via `AndroidX Compat`, `SDK_INT` / `#available`, or an Adapter/Strategy factory so legacy devices degrade cleanly without crashing.
12. **Zero Over-Promised iOS Parity for Android-Only Layers:** Never promise iOS equivalents for `SYSTEM_ALERT_WINDOW` overlays, `Bubbles API`, `NotificationListenerService`, `RECEIVE_BOOT_COMPLETED`, or iPhone split-screen/freeform windows.
