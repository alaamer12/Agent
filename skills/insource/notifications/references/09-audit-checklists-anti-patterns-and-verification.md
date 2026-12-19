# 09 — Operational `/notifications` Audit, Grep Heuristics, Hostile Suites & Self-Tests

> **Worked Before/After Examples:** See `examples/05-audit-finding-and-verification-harness.md` for a golden 7-field audit finding and exact ADB verification commands.

A `/notifications` audit is an **evidence-based inspection of actual manifests, entitlements, push senders, channel builders, extensions, and device traces** — NEVER generic best-practice prose.

---

## 1. Operational 16-Area `/notifications` Audit Checklist

Inspect the actual repository across all 16 areas before issuing findings:

1. **OS Layer Separation:** Standard alerts vs. Live Surfaces vs. Overlays/PiP vs. Background Services vs. In-App UI properly separated (`references/01`).
2. **Android Channels & `POST_NOTIFICATIONS`:** Granular day-1 channels (never single catch-all), `SDK_INT >= 33` contextual permission priming + permanent-denial recovery, channel/group mute checks (`references/03`).
3. **Templates & Domain Locks:** `NotificationCompat` used for `CallStyle`/`MessagingStyle`, no abuse of `CallStyle`/`Full-Screen Intent`/`CallKit`, Android 13+ 5-slot `MediaStyle` awareness, `setColorized(true)` bound to active FGS (`references/02`).
4. **Action Caps & Ordering:** <= 3 Android actions; iOS `UNNotificationCategory` places top 2 actions at `actions[0]` and `actions[1]`; `RemoteInput` uses `FLAG_MUTABLE` while tap intents use `FLAG_IMMUTABLE` (`references/02`, `03`).
5. **Tap Routing & Trampoline Compliance:** Zero `BroadcastReceiver`/`Service` Notification Trampolines (Android 12+), unique `requestCode` per entity, `TaskStackBuilder` synthetic back stack, Cold/Warm/Foreground + Auth-Gate continuity (`references/03`).
6. **Deep Linking:** Verified App Links (`assetlinks.json`) & Universal Links (`AASA`) over insecure custom URL schemes; deferred deep-link plan for uninstalled users (`references/03`).
7. **Backend Push Pipeline:** FCM HTTP v1 (zero legacy keys), explicit `data`-only vs. `notification` decision, APNs HTTP/2 JWT `.p8` + mandatory `apns-push-type` + valid `apns-priority` (`5` for background, `10` for alert), <= 4 KB payloads, collapse keys & TTL (`references/03`, `07`).
8. **Token Lifecycle & Logout Hygiene:** `onNewToken` / `didRegister` upsert, stale token pruning (`UNREGISTERED`/`410 Gone`), single-owner token rebinding, complete logout purge (backend revoke + cancel notifications + badge `0` + end Live Activities) (`references/03`).
9. **Foreground & Badge Hygiene:** Explicit iOS `willPresent` delegate, active-thread contextual suppression, client-side `event_id` deduplication, authoritative iOS badge reconciliation (`references/03`).
10. **iOS Extensions & VoIP Safety:** `UNNotificationServiceExtension` obeys **30s / ~24 MB** ceiling + always calls `contentHandler`; every `PushKit` VoIP push synchronously reports `CallKit` (`references/02`, `07`).
11. **Live Surfaces & Shell Entry Points:** Live Activities respect 8h+4h/4 KB/30 MB limits; Android 16 `ProgressStyle` scoped to ongoing journeys; App Shortcuts/Quick Actions <= 4 items; Glance/WidgetKit respect 30m / 40–70/day budgets (`references/04`, `07`).
12. **Background Execution & FGS Quotas:** Android 14–15 typed FGS declarations + mandatory `onTimeout()` on `shortService`/`dataSync`/`mediaProcessing`; no `BOOT_COMPLETED` launches of restricted FGS types; off-device watching + push instead of client polling (`references/05`, `07`).
13. **OEM & Sideloading Boundaries:** No reliance on `RECEIVE_BOOT_COMPLETED` for iOS parity; OEM battery-killer resilience; explicit Play Store (`G2`/`G3`) vs. sideloaded APK (`G1` ECM/Special App Access) compliance (`references/05`).
14. **OTP Security:** Zero `READ_SMS` in Play builds; `SMS Retriever API` (11-char hash) or `SMS User Consent API` on Android; `@domain #code` Domain-Bound OTP on iOS; zero reliance on `NotificationListenerService` for OTPs on Android 15+ (`references/06`).
15. **Cross-Version Compatibility:** `AndroidX Compat`, `#available`/`SDK_INT` graceful fallbacks, Adapter/Strategy for divergent engines, zero retired Graveyard APIs (`IntentService`, `Today Extensions`, `Background Fetch`, `UILocalNotification`) (`references/06`, `07`).
16. **Localization, Privacy & Accessibility:** `VISIBILITY_PRIVATE` + redacted public notification on sensitive cards, BiDi isolation in RTL, accessible labels on actions/widgets, Quiet Hours & rate caps (`references/02`, `06`).

---

## 2. Stack-by-Stack Codebase Grep / Static-Inspection Red Flags

### A. Android / Kotlin Repo Red Flags
- `PendingIntent.getBroadcast(` or `PendingIntent.getService(` passed into `.setContentIntent(...)` (**Android 12+ Notification Trampoline — silently dead tap!**).
- `PendingIntent.getActivity(ctx, 0, ...` with hardcoded `requestCode = 0` or missing `FLAG_IMMUTABLE`/`FLAG_MUTABLE` (**crash on Android 12+ or overwritten extras!**).
- `Notification.CallStyle` imported from `android.app.Notification` instead of `androidx.core.app.NotificationCompat.CallStyle` (**crashes Android <= 11!**).
- `.setColorized(true)` followed by `notificationManager.notify(...)` without `startForeground(...)` (**silently ignored by OS!**).
- Single channel ID (`"default"`, `"general"`) shared by OTPs, messages, and marketing promos.
- Missing `Manifest.permission.POST_NOTIFICATIONS` check on `targetSdk >= 33`.
- `<service ...>` using `startForeground` without `android:foregroundServiceType` or missing `override fun onTimeout(...)` on `dataSync`/`shortService`/`mediaProcessing` (**Android 14/15 crash/ANR!**).
- `READ_SMS`, `REQUEST_IGNORE_BATTERY_OPTIMIZATIONS`, or `USE_FULL_SCREEN_INTENT` declared in Play release without approved domain justification.
- `IntentService`, `startService(` from background, `Toast.setView(`, or `SCREEN_BRIGHT_WAKE_LOCK` (Retired Graveyard APIs).

### B. iOS / Swift Repo Red Flags
- Missing `UNUserNotificationCenterDelegate` or missing `willPresent` implementation (foreground pushes vanish silently!).
- `pushRegistry(_:didReceiveIncomingPushWith:)` with any conditional `if` branch that returns WITHOUT calling `provider.reportNewIncomingCall(...)` (**fatal iOS 13+ termination & VoIP revocation!**).
- `UNNotificationServiceExtension` downloading unresized full images or missing `serviceExtensionTimeWillExpire()` fallback (**30s / 24 MB jetsam crash!**).
- `UIApplication.shared.applicationIconBadgeNumber` never reset on read/logout, or logout flow missing `removeAllDeliveredNotifications()` + `Activity.end(...)`.
- Scheduling > 64 local notifications without an active rolling window (**notifications #65+ silently dropped by iOS!**).
- Legacy `UILocalNotification`, `setMinimumBackgroundFetchInterval`, or Today Extensions.

### C. Backend Push Sender Red Flags
- Calls to dead `https://fcm.googleapis.com/fcm/send` (Legacy HTTP API shut down June 2024!).
- APNs requests missing `apns-push-type` header, or sending `content-available: 1` with `apns-priority: 10` (must be `5`!).
- FCM `priority: "high"` sent on silent data-only pushes that do not display a notification (causes FCM deprioritization!).
- Push payloads exceeding 4 KB, missing `ttl`/`apns-expiration` on time-sensitive OTP/ride alerts, or never deleting tokens on `UNREGISTERED` / `410 Gone`.
- Sending both `notification` and `data` blocks to Android when expecting `onMessageReceived()` to decrypt/localize while backgrounded.

### D. Flutter / React Native / Capacitor Red Flags
- Flutter `FirebaseMessaging.onBackgroundMessage` pointing to an anonymous closure or missing `@pragma('vm:entry-point')` (**deleted by release tree-shaker!**).
- React Native / Notifee `onBackgroundEvent` registered inside a React component instead of root `index.js`, or missing `getInitialNotification()` for Cold Launch taps.
- Expecting JS/Dart code to decrypt iOS pushes without a native Swift `UNNotificationServiceExtension` target.

---

## 3. Mandatory 7-Field Audit Finding Format

```markdown
### [P0/P1/P2] [Gate G1/G2/G3/G4] [Confirmed Defect | Architectural Risk | Unverified Recommendation] Short Title
1. **Location & Affected Flow:** `path/to/file:line` — `<Notification / Surface / Background Flow>`
2. **What Currently Happens:** Exact observed manifest, payload, or runtime code.
3. **Why It Is Wrong:** Which OS contract, quota, store policy, or device tier (Android 10–17 / iOS / OEM) it breaks.
4. **Expected Platform Behavior (Android & iOS):** Concrete required behavior on both platforms (plus legacy fallback if applicable).
5. **Proposed Implementation:** Exact stack-native fix grounded in the repo's dependencies.
6. **Classification:** `P0`/`P1`/`P2` · `G1`/`G2`/`G3`/`G4` · `Confirmed Defect` / `Architectural Risk` / `Unverified Recommendation`
7. **Verification Steps:** Exact `adb` / Xcode / backend test commands and pass criteria.
```

Split remediation into **Phase 1: Mandatory OS & Store Blockers (`P0`/`P1` — `G1`/`G2`)** and **Phase 2: Resilience, Parity & UX Polish (`P2`)**.

---

## 4. Five Hostile Verification Suites

1. **Doze, App Standby & OEM Killer Suite:** Force device into Deep Doze (`adb shell dumpsys deviceidle force-idle`) and `RARE`/`RESTRICTED` Standby Bucket (`adb shell am set-standby-bucket <pkg> rare`); verify high-priority visible FCM wakes cleanly, silent pushes gracefully defer, and `WorkManager` / FGS obeys quotas without ANR.
2. **Trampoline, Collision & Cold-Start Routing Suite:** Post two notifications for Thread A and Thread B while app is force-stopped (`adb shell am force-stop <pkg>`). Tap Thread A -> verify Cold Launch lands on Thread A (not Thread B!), Back lands on Inbox (synthetic stack), and Logcat contains zero `NotificationTrampoline` blocks. Repeat in Warm and Foreground states.
3. **Token Rotation, Deduplication & Logout Leak Suite:** Send duplicate push with identical `event_id` (verify single alert); rotate token + log out User A + log in User B on same device -> send User A push -> verify zero alerts, zero stale notifications in shade, badge = `0`, and zero active Live Activities.
4. **iOS VoIP, Extension Memory/Timeout & 64-Cap Suite:** Send encrypted push with 15 MB slow media to `UNNotificationServiceExtension` (verify clean fallback before 30s / < 24 MB RAM); send `PushKit` VoIP push while killed (verify immediate `CallKit` report, zero crash); schedule 70 local reminders (verify rolling window keeps next 64 active without silent drops).
5. **Sideload ECM, Android 15 FGS Timeout & Legacy Compat Suite:** Sideload release APK via browser download onto Android 15 (verify graceful Restricted Settings unlock guidance), test `dataSync`/`shortService` `onTimeout()` shutdown (`adb shell cmd jobscheduler` / timeout simulation), and run on Android 10/11 + iOS 15 emulators verifying zero crashes via `AndroidX Compat` / `#available`.

---

## 5. Six Worked Acceptance Self-Tests (Scenarios A–F)

### Scenario A: Encrypted Chat Push -> Pre-Display Decrypt -> Direct Reply -> Cross-Device Dismiss
- **References:** `02`, `03`, `07`.
- **Execution:** Backend sends FCM `data`-only (`priority: high`, `ttl: 300s`, `event_id`) and APNs `alert` (`mutable-content: 1`, `apns-push-type: alert`, `apns-collapse-id`, `thread-id`). Android `onMessageReceived` / iOS `UNNotificationServiceExtension` decrypts payload within <5s / <20 MB, deduplicates `event_id`, renders `MessagingStyle` + `RemoteInput` (`FLAG_MUTABLE`) / `UNTextInputNotificationAction` (`actions[0] = Reply`, `actions[1] = Mark Read`), and updates App Group badge count. Reading on web sends silent push (`apns-priority: 5`) cancelling the exact notification ID and decrementing badge to `0`.

### Scenario B: Cold-Start Notification Tap on Auth-Gated Thread (Zero Trampoline)
- **References:** `03`, `09`.
- **Execution:** Process is killed. User taps notification for Thread #42. `PendingIntent` points directly to `MainActivity` via `TaskStackBuilder` (`FLAG_IMMUTABLE`, unique `requestCode`), passing verified App Link URI `https://app.example.com/inbox/42`. `MainActivity` detects expired biometric/session lock, persists zero-secret `PendingDeepLink`, completes auth, and pushes synthetic stack `Home -> Inbox -> Thread 42`. Pressing Back lands cleanly on `Inbox`.

### Scenario C: Live Order Delivery Tracking Across Android 10, Android 16 & iOS 15–18+
- **References:** `04`, `06`, `07`.
- **Execution:** On iOS 16.1+, starts `ActivityKit` Live Activity (Dynamic Island compact/minimal/expanded + lock-screen card) updated via `apns-push-type: liveactivity` within 8h+4h budget and ended cleanly on `"Delivered"`; on iOS 15, `#available` falls back to collapsible `apns-collapse-id` pushes. On Android 16, posts `ProgressStyle` Live Update (`setRequestPromotedOngoing`); on Android 10–15, degrades cleanly to collapsible `NotificationCompat` progress updates with `setOnlyAlertOnce(true)`.

### Scenario D: Secure OTP Autofill Without `READ_SMS` Across Android 10–17 & iOS
- **References:** `06`, `05`.
- **Execution:** Android Play build registers `SMS Retriever API`; backend sends `<#> Code: 482910\nFA+9qCX9VSu`. Play Services matches the 11-char signing hash and fills automatically with zero permission prompts (or falls back to `SMS User Consent API` if third-party SMS gateway strips hashes). iOS sends `@example.com #482910` to `.oneTimeCode` input verified via AASA. Zero `READ_SMS` in Manifest; zero reliance on `NotificationListenerService`.

### Scenario E: Migrating a Legacy Polling Scraper (Play Store vs. Personal Sideloaded APK)
- **References:** `05`, `07`.
- **Execution:** Team wants 1-minute monitoring of new listings. **For Google Play & iOS:** Moves 1-minute polling off-device onto a backend worker sending high-priority visible FCM/APNs pushes (zero 6h `dataSync` cap, zero 15-min `WorkManager` floor, zero Xiaomi/Realme kill, 100% iOS parity). **For a personal Android-only sideloaded APK:** Uses a `specialUse` Foreground Service (no OS 6h cap unlike `dataSync`), installs via `adb install` (skipping Restricted Settings ECM), and sets battery mode to Unrestricted.

### Scenario F: Shared Device Account Switch / Logout Isolation
- **References:** `03`, `09`.
- **Execution:** User A taps Sign Out. App synchronously cancels all active Android notifications (`cancelAll()`) / iOS delivered notifications (`removeAllDeliveredNotifications()`), resets badge to `0`, ends all active `ActivityKit` Live Activities, stops any active FGS, and calls `DELETE /devices/push-token` (persisting a retry outbox if offline). When User B logs in, backend atomically rebinds that physical push token exclusively to User B so User A's alerts can never leak onto User B's lock screen.
