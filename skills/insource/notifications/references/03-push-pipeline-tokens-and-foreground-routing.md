# 03 — Push Pipeline, Token Lifecycle, Tap Routing, Permissions & Channel Governance

> **Worked Before/After Examples:** See `examples/01-android-templates-channels-and-trampoline-fix.md`, `examples/02-ios-push-extensions-actions-and-live-activities.md`, and `examples/03-backend-push-payloads-and-token-lifecycle.md`.

Most real-world notification bugs happen *between* the backend server and the app's UI: misconfigured FCM/APNs headers, leaked tokens after logout, silently ignored foreground notifications, `PendingIntent` collisions, dead Notification Trampolines, and permanently blocked permissions.

---

## 1. Backend Push Transport Contracts (FCM HTTP v1 & APNs HTTP/2)

### FCM HTTP v1 (Android & Cross-Platform)
- **Legacy FCM HTTP API is Dead:** Always use **FCM HTTP v1** authenticated via OAuth 2.0 Service Account short-lived tokens (Legacy server keys were shut down in June 2024).
- **The `notification` vs. `data`-Only Payload Trap (CRITICAL):**
  - **`notification` (+ optional `data`) payload:** When the Android app is in the background or killed, **`FirebaseMessagingService.onMessageReceived()` IS NOT CALLED!** Android `SystemUI` renders the card automatically using raw payload fields — bypassing client decryption, custom localization, `MessagingStyle` grouping, and local deduplication.
  - **`data`-only payload:** Always invokes `onMessageReceived()` (foreground & background, subject to Doze / high-priority rules) so your app decrypts, localizes, builds `MessagingStyle`, and respects local mute rules. **Warning:** Sending `priority: "high"` on data-only pushes that do NOT post a visible user notification causes FCM/Android to automatically **deprioritize** future high-priority pushes!
- **Headers & Quotas:** Max **4 KB** payload; set `android.collapse_key` for replaceable updates; set sensible `ttl` (e.g., `300s` for ride/OTP alerts so stale 4-hour-old codes never arrive after airplane mode!).

### APNs HTTP/2 (iOS)
- **Authentication:** Use **Token-Based JWT (`.p8` key)** — never expires annually (unlike `.p12` certificates) and covers all apps in your Apple Developer Team.
- **Mandatory `apns-push-type` Header (`G1` — iOS 13+):** Always set the exact type or APNs/iOS drops or throttles delivery:
  - `alert` (visible push, `apns-priority: 10`),
  - `background` (silent push with `content-available: 1`, MUST use `apns-priority: 5` — sending `10` fails/violates spec!),
  - `voip` (strictly `CallKit`, max 5 KB),
  - `liveactivity` (Live Activity start/update/end),
  - `widgets` (WidgetKit reload).
- **Collapse & Expiry:** Set `apns-collapse-id` for in-place replacement and `apns-expiration` (Unix epoch; `0` = deliver immediately or drop, never store offline).

---

## 2. Formal State Machine 1: Push Token & Multi-Account Lifecycle

Tokens rotate silently (app reinstall, OS restore, FCM refresh, APNs environment switch) and devices are shared across accounts. Model token ownership explicitly:

```text
[ UNREGISTERED ]
       │  (OS grants token: FCM onNewToken / APNs didRegisterForRemoteNotifications)
       ▼
[ REGISTERED_LOCAL ] ──(authenticated user + POST /devices/push-token {token, userId, platform, appVersion, locale})──>
[ ACTIVE_BOUND ]
       ├── OS rotates token ──> upsert new token & retire old token atomically
       ├── Backend gets FCM UNREGISTERED / APNs 410 Gone ──> [ PRUNED_STALE ] (delete token immediately!)
       └── User logs out / switches account ──> [ REVOKING ]
                                                 1. DELETE /devices/push-token on backend (with offline outbox fallback)
                                                 2. Cancel ALL active OS notifications (cancelAll / removeAllDeliveredNotifications)
                                                 3. Reset app icon badge to 0
                                                 4. End ALL active iOS Live Activities & stop ongoing FGS
                                                 5. Transition to [ UNREGISTERED ]
```

**Security Invariant:** Never rely solely on client-side logout to stop User A's pushes reaching User B — the backend MUST rebind `device_token -> current_user_id` uniquely (one active owner per physical push token) on every new login!

---

## 3. Client Deduplication, Foreground Suppression & Badge Reconciliation

1. **Idempotent Deduplication:** Push networks guarantee **at-least-once**, not exactly-once delivery. Include a stable `event_id` / `message_id` in every push payload and track recently processed IDs in a bounded local cache (e.g., last 500 IDs in SQLite/DataStore/App Group) so retried pushes never fire duplicate notifications or sounds.
2. **iOS Foreground Presentation (`willPresent`):** By default, iOS **hides** push notifications arriving while the app is foregrounded. Implement `UNUserNotificationCenterDelegate.userNotificationCenter(_:willPresent:)` explicitly:
   - **Active Context Suppression:** If the user is currently viewing `ChatThread(id = 42)` and a push arrives for `thread_id = 42`, return `[]` (suppress redundant banner) and let the live UI/WebSocket render it; if it's for `thread_id = 99`, return `[.banner, .sound, .list]`.
3. **Authoritative iOS Badge Sync:** iOS never auto-decrements the red badge number when notifications are dismissed or messages are read. Maintain an authoritative unread counter on your backend (sent in `"badge": N` in APNs payloads) OR share a counter via **App Groups (`UserDefaults(suiteName:)`)** between `UNNotificationServiceExtension` and the main app, resetting to `0` on read/logout (`UNUserNotificationCenter.current().setBadgeCount(0)` on iOS 16+).

---

## 4. Formal State Machine 2: Notification Tap Routing & Deep Linking

Every notification tap arrives in one of **three process states**, and must respect Android's ban on Notification Trampolines:

```text
                    User taps Notification / Shortcut / Widget
                                       │
          ┌────────────────────────────┼────────────────────────────┐
          ▼                            ▼                            ▼
   [ COLD LAUNCH ]              [ WARM LAUNCH ]             [ FOREGROUND ]
   (Process was dead)        (App in background)         (App already active)
          │                            │                            │
   Activity.onCreate()        Activity.onNewIntent()       in-app router /
   iOS didReceive()           iOS didReceive()             userNotificationCenter
          │                            │                            │
          └────────────────────────────┼────────────────────────────┘
                                       ▼
                        [ AUTH / BIOMETRIC GATE CHECK ]
                        - Authenticated? -> Route directly
                        - Locked/Logged out? -> Persist PendingDeepLink (zero secrets!)
                          -> Complete Auth -> Resume exact target screen!
                                       │
                                       ▼
                    [ SYNTHETIC BACK-STACK NAVIGATION ]
                    Home -> Inbox -> TargetThread(42)
                    (Pressing Back goes to Inbox, NEVER exits abruptly to launcher!)
```

### Critical Tap-Routing & `PendingIntent` Traps
1. **Notification Trampolines Are Dead (`G1` — Android 12+ / API 31):** Wiring a notification `PendingIntent` to a `BroadcastReceiver` or `Service` that logs analytics and calls `startActivity()` is **silently blocked** by Android 12+ (tap appears completely dead). Wire `PendingIntent` **directly to the destination `Activity`** (or deep-link router `Activity`), and log tap analytics inside that `Activity`.
2. **`PendingIntent` Mutability & `requestCode` Collisions (`G1`):**
   - Android 12+ crashes if neither `FLAG_IMMUTABLE` nor `FLAG_MUTABLE` is set. Default to **`FLAG_IMMUTABLE`** everywhere (use `FLAG_MUTABLE` *only* where the OS must fill in data: `RemoteInput` direct reply and `Bubbles`).
   - Passing `requestCode = 0` for all notifications causes Android to treat their `PendingIntent`s as identical — Notification B silently overwrites Notification A's extras! Pass a deterministic unique integer (e.g., `threadId.hashCode()` or distinct `Intent.setData(uri)`).
3. **Synthetic Parent Back Stack:** Build Android `PendingIntent`s with `TaskStackBuilder.create(context).addNextIntentWithParentStack(targetIntent)` so Cold Launch taps synthesize `Home -> List -> Detail` cleanly.
4. **Verified HTTPS Links Over Custom Schemes:**
   - **Android App Links:** Host `/.well-known/assetlinks.json` (package + SHA-256 cert fingerprint; Android 15 adds Dynamic App Links).
   - **iOS Universal Links:** Host `/.well-known/apple-app-site-association` (AASA) + Associated Domains (`applinks:example.com`).
   - **Deferred Deep Linking:** Plain App/Universal Links lose routing payload if the user isn't installed and goes through Play Store / App Store. Use Play Install Referrer (Android) or a deferred deep-link service (Branch/AppsFlyer) to preserve target routing across install.

---

## 5. Permission Priming & Android Channel Governance

### Contextual Permission Priming
- **Never ambush users on cold first launch** with the OS permission dialog. Prime contextually right after a value moment (e.g., placing an order, enabling a reminder, joining a chat) with a calm explanation of *what* alerts they will receive.
- **Android 13+ (`POST_NOTIFICATIONS`) Two-Denial Trap:** After 2 denials, Android permanently suppresses the in-app permission dialog. Check `shouldShowRequestPermissionRationale()`, and when permanently denied, surface a calm `"Open Notification Settings"` button (`Settings.ACTION_APP_NOTIFICATION_SETTINGS`) and re-check on `onResume()`.
- **iOS Provisional Notifications (`.provisional`):** Lets apps deliver quiet trial notifications directly to Notification Center without an upfront dialog; iOS renders inline `"Keep... / Turn Off"` controls so users opt in after experiencing value.

### Android Notification Channel Governance (Android 8+)
1. **Immutability Law (`G1`):** Once `createNotificationChannel()` registers a channel, the user permanently owns its importance, sound, and vibration. Re-calling with higher importance is **silently ignored** (you can only lower importance or send users to `Settings.ACTION_CHANNEL_NOTIFICATION_SETTINGS`).
2. **Mandatory Day-1 Partitioning:** Create narrow, purpose-built channels from v1 (e.g., `alerts_critical`, `messages`, `order_updates`, `marketing_promos`) organized under `NotificationChannelGroup`s for multi-account apps.
3. **Diagnostic Preflight Check:** Checking `NotificationManagerCompat.areNotificationsEnabled()` alone is NOT enough! A user can leave app-level notifications ON while muting a single channel (`channel.importance == IMPORTANCE_NONE`) or channel group (`group.isBlocked`). Check all three before assuming alerts are visible.
4. **Lifecycle Cleanup:** Remove obsolete channels with `deleteNotificationChannel(oldId)` (note: Android keeps a hidden count of deleted channels visible in App Info to deter spammy channel-churning workarounds!).

---

## Authoritative Sources

- [FCM HTTP v1 Migration & Payloads — Firebase Documentation](https://firebase.google.com/docs/cloud-messaging/concept-options)
- [Sending Notification Requests to APNs — Apple Developer Documentation](https://developer.apple.com/documentation/usernotifications/sending-notification-requests-to-apns)
- [Notification Trampoline Restrictions (Android 12) — Android Developers](https://developer.android.com/about/versions/12/behavior-changes-12#notification-trampolines)
- [Create and Manage Notification Channels — Android Developers](https://developer.android.com/develop/ui/views/notifications/channels)
- [Notification Runtime Permission (`POST_NOTIFICATIONS`) — Android Developers](https://developer.android.com/develop/ui/views/notifications/notification-permission)
- [About Android App Links — Android Developers](https://developer.android.com/training/app-links/about)
- [Supporting Universal Links in Your App — Apple Developer Documentation](https://developer.apple.com/documentation/xcode/supporting-universal-links-in-your-app)
