# 04 — Live Surfaces, Overlays, PiP, Multi-Window & OS Shell Entry Points

> **Worked Before/After Examples:** See `examples/02-ios-push-extensions-actions-and-live-activities.md` and `examples/04-compat-adapter-otp-and-fgs-timeouts.md`.

Ambient real-time trackers, floating chat orbs, marquee tickers, camera-flash triggers, floating video windows, home-screen shortcuts, Quick Settings toggles, and widgets all sit **outside** standard static notification cards and obey separate OS contracts.

---

## 1. Live Surfaces: iOS Dynamic Island & Live Activities vs. Android 16 Live Updates

### iOS Dynamic Island & Live Activities (`ActivityKit`, iOS 16.1+)
- **Architecture:** **Not** a notification, **not** an overlay, and **not** a background service. Your app hands lightweight SwiftUI layouts to `SpringBoard` via `ActivityKit` and goes to sleep. Updates arrive via zero-CPU OS timers (`Text(timerInterval:)`) or an **ActivityKit Push Token** (`apns-push-type: liveactivity`, **<= 4 KB** payload; **8 hours live + 4 hours static lock-screen pin = 12h max**; **~30 MB RAM**; system-throttled update budget).
- **Four Morphing States (iPhone 14 Pro+ Dynamic Island):**
  1. **Idle:** Minimal black sensor pill.
  2. **Compact:** Left (`Leading`) + Right (`Trailing`) slots for 1 active task.
  3. **Minimal (Split):** Primary pill + detached circular orb when **2** Live Activities run concurrently.
  4. **Expanded:** Long-press expands downward for discrete interactive buttons (`AppIntent`s); quick tap opens parent app. *(Locked screen renders the same Live Activity as a full-width card).*

### Android's Three-Tier Live Surface Landscape
1. **OEM Vendor-Locked Capsules (`G4`):** Realme `Mini Capsule`, OPPO/OnePlus `Live Alerts`, Honor `Magic Capsule`, Xiaomi `HyperIsland`, Samsung `Now Bar` (One UI 7+). Restricted to OEM system apps & select partners.
2. **Official Cross-OEM Standard — Android 16 `ProgressStyle` Live Updates (API 36):** `Notification.ProgressStyle` + `setRequestPromotedOngoing` renders segmented progress trackers (points, segments, tracker icon) as a live **Status Bar Chip** (~7-char cap) and promoted lock-screen card — strictly scoped to ongoing time-bound journeys (deliveries, rideshares, navigation, calls; no custom `RemoteViews`).
3. **Third-Party Play Store Simulators (e.g., `dynamicSpot`):** Combine `NotificationListenerService` + overlay around punch-hole camera on older Android devices (Android 10+).

### Live Turn-by-Turn GPS Navigation
- **Android:** Runs a `location` Foreground Service with a `setColorized(true)` ongoing card and auto-enters **Picture-in-Picture** via `onUserLeaveHint()` on Home press.
- **iOS:** **Apple Maps** holds a `G4` first-party privilege for full lock-screen takeover & screen wakes. Third-party nav apps (Google Maps, Waze) cannot take over the lock screen and must use **Live Activities / Dynamic Island** + iOS's blue background-location pill.

---

## 2. Floating Chat: `Bubbles API` vs. Manual `WindowManager` Overlays

| Capability | Android `Bubbles API` (Android 11+) | `WindowManager` Overlay (`SYSTEM_ALERT_WINDOW`) |
| :--- | :--- | :--- |
| **Physics, momentum & edge snap** | **0% control** (hardcoded in `SystemUI`) | **100% control** (`VelocityTracker` + `SpringAnimation`) |
| **Stacking** | **0% control** (shared cross-app stack, **max 5 orbs** + Overflow) | **100% control** (app-isolated or custom fan-out) |
| **Dismiss gesture** | Magnetic bottom `X` owned by OS (`setDeleteIntent` fires *after* dismiss) | **100% control** (custom drop zones & swipe gestures) |
| **Expanded content UI** | **100% control** (real embedded `Activity`: `resizeableActivity="true"`, `allowEmbedded="true"`) | **100% control** (custom `View` hierarchy) |
| **Needs `SYSTEM_ALERT_WINDOW`?** | **No** (requires `MessagingStyle` + long-lived `ShortcutInfo`) | **Yes** (manual Special App Access + Play scrutiny; **disabled on Android Go**) |
| **iOS Equivalent** | **None** | **Permanently prohibited (`G1`)** |

---

## 3. Bullet / Marquee Notifications & `NotificationListenerService` Automation

Android 1.5–4.4 scrolled every alert across the status bar via `setTicker()`; Android 5.0 replaced visual tickers with Heads-Up banners (retaining `setTicker()` strictly for screen readers).

- **OEM Bullet Notifications (OPPO / OnePlus / Realme Game Space):** Intercepts standard notifications from allowlisted chat packages (`com.whatsapp`, `org.telegram.messenger`, `com.facebook.orca`), suppresses Heads-Up banners, and draws right-to-left marquee text on a **`FLAG_NOT_TOUCHABLE` overlay** so taps pass through to game buttons. *(Legacy Messenger Chat Heads keep floating over games because they are separate `SYSTEM_ALERT_WINDOW` overlays, not standard notification banners).*
- **Third-Party Pipeline (Bullet, Edge Lighting, Flash Alerts, Tasker/MacroDroid):**
  `Any App posts Notification` -> `NotificationListenerService.onNotificationPosted(sbn)` -> Filter by package/sender/keywords -> Trigger **(a)** `FLAG_NOT_FOCUSABLE | FLAG_NOT_TOUCHABLE` overlay, **(b)** `CameraManager.setTorchMode()` (needs **zero `CAMERA` permission** on Android 6+!) or `VibrationEffect.createWaveform()`, or **(c)** TTS / `RemoteInput` auto-reply / webhook.
  - **Duplicate Banner Suppression:** Guide user to mute *"Pop on screen"* per chat app, request `ACCESS_NOTIFICATION_POLICY` (DND during games), or call `cancelNotification()` (also clears shade).
- **Native OS Flash Alerts vs. Third-Party Apps:** Both Android 14+ (*Accessibility -> Flash notifications*: camera + screen flash) and iOS (*LED Flash for Alerts*) ship **all-or-nothing global toggles** only. Android allows granular third-party filter apps via `NotificationListenerService` (subject to Android 15 OTP redaction & Play local-only privacy rules). **iOS makes third-party flash/notification automation structurally impossible** (no `NotificationListenerService`, no background torch access, no generic Shortcuts notification trigger).

---

## 4. Picture-in-Picture (`PiP`) & Multi-Window Workspaces

- **PiP:**
  - **Android (8.0+):** Video, video calls, and live navigation maps via `enterPictureInPictureMode()`. Aspect ratio strictly bounded **`1:2.39` to `2.39:1`** (`0.418`–`2.39` — crashes outside!), ~3 custom actions max.
  - **iOS (`AVPictureInPictureController`):** iPad iOS 9+, iPhone **iOS 14+**; strictly video playback and video calls ONLY.
- **Multi-Window Matrix:**
  - **iPhone (iOS):** Zero split-screen, zero floating windows (video PiP only).
  - **iPad (iPadOS):** Split View (2 apps), Slide Over, Windowed Apps, Stage Manager, persistent Dock.
  - **Android Phones:** Split Screen (2 apps, Android 7+), OEM Freeform / Pop-up View / FlexDrop, external DeX on select Samsung phones.
  - **Android Tablets (Stock / Galaxy Tab):** Split Screen (up to **3 apps** on Samsung), Pop-up View / Freeform, Android 12L Taskbar, Android 15/16 Desktop Windowing, on-device **Samsung DeX**.
- **Universal Developer Rule:** Only the **user and OS** decide when to split or float an app. Never attempt programmatic floating-window launches; support responsive resizing (`resizeableActivity="true"`, enforced on `sw600dp+` large screens in Android 16, and iPadOS `Multiple Scenes`).

---

## 5. OS Shell Entry Points: Shortcuts, System Settings, Quick Tiles & Widgets

### A. App Shortcuts (Android 7.1+) vs. Home Screen Quick Actions (iOS 9+)
Long-press menus NEVER auto-generate; developers must declare them explicitly:
- **Android (`Static` XML + `Dynamic` `ShortcutManagerCompat.pushDynamicShortcut` + `Pinned` `requestPinShortcut`):** Practically capped at **4 visible items** in launchers (ordered by `rank`; `pushDynamicShortcut` may store more for Direct Share/Assistant). Marking a Dynamic Shortcut `setLongLived(true)` is the **exact prerequisite** for Android Direct Share and `Bubbles API` eligibility. Co-displays active notification previews below shortcuts.
- **iOS (`Static` `Info.plist` + `Dynamic` `UIApplication.shared.shortcutItems`):** Hard **4-item cap** (Static slots fill first). No pinned home-screen icons; dynamic updates allowed **only in foreground**; never shows notification previews.

### B. System Settings Integration (`IA_SETTINGS` Lock vs. Designated Slots & `Settings.bundle`)
- **Arbitrary Injection Blocked (`G4`):** Android's `com.android.settings.action.IA_SETTINGS` requires OEM `/system/priv-app` signing; unsigned third-party apps are silently ignored. iOS blocks arbitrary Settings rows completely.
- **Android Designated Slots:** Declaring `AccessibilityService` (`android:settingsActivity`), `AccountAuthenticator`, `AutofillService`, `VpnService`, `InputMethodService`, `PrintService`, or `DreamService` registers your app automatically inside its matching Settings subpage. Adding `<category android:name="android.intent.category.NOTIFICATION_PREFERENCES" />` adds an *"Additional settings in the app"* link inside system Notification Settings.
- **iOS Designated Slots & `Settings.bundle`:** Extensions (`Call Directory`, Safari Web Extensions, VPN, Keyboard, Credential Provider) appear in their designated Settings pages. Additionally, bundling **`Settings.bundle` (`Root.plist`)** renders native toggles, sliders, and pickers directly inside **Settings -> Apps -> [Your App]** (impossible on Android's App Info screen).

### C. Quick Settings Tiles vs. iOS 18 `ControlWidget` (Open to Everyone!)
- **Android `TileService` (Android 7+):** Custom hardware-style toggle in Quick Settings shade (`onClick()` toggles; long-press opens app settings `Activity`).
- **iOS `ControlWidget` (iOS 18+, `WidgetKit` + `AppIntents`):** Native buttons/toggles placed in **Control Center**, **Lock Screen** corners, and the **Action Button**.

### D. Home-Screen Widgets: Jetpack Glance / `AppWidget` vs. `WidgetKit`
Widgets are **pre-rendered static snapshots**, NEVER continuous live loops:
- **Android (`AppWidgetProvider` / Glance):** Runs over `RemoteViews` (**1 MB Binder limit**, bitmap cap ~1.5x screen, no continuous animation/`WebView`). Auto-update interval `updatePeriodMillis` has a **hardcoded 30-minute minimum floor** (smaller intervals are clamped up to 30 min by the OS).
- **iOS (`WidgetKit`, iOS 14+; Interactive iOS 17+):** `TimelineProvider` pushes timestamped snapshots to `SpringBoard` and exits. Budget **~40–70 reloads / 24h** (~15–60 min), **~30 MB RAM cap**, discrete `AppIntent` buttons/toggles only (no scroll/text inputs). Server-triggered reload uses `apns-push-type: widgets`.

---

## Authoritative Sources

- [Displaying Live Data with Live Activities (`ActivityKit`) — Apple Developer Documentation](https://developer.apple.com/documentation/activitykit/displaying-live-data-with-live-activities)
- [Progress-Centric Notifications (`ProgressStyle` / Android 16) — Android Developers](https://developer.android.com/about/versions/16/features/progress-centric-notifications)
- [Use Notification Bubbles for Conversations — Android Developers](https://developer.android.com/develop/ui/compose/notifications/bubbles)
- [Use Picture-in-Picture (PiP) — Android Developers](https://developer.android.com/develop/ui/views/picture-in-picture)
- [`ShortcutManager` API Reference — Android Developers](https://developer.android.com/reference/android/content/pm/ShortcutManager)
- [Create Custom Quick Settings Tiles (`TileService`) — Android Developers](https://developer.android.com/develop/ui/views/quicksettings-tiles)
- [Manage and Update `GlanceAppWidget` — Android Developers](https://developer.android.com/develop/ui/compose/glance/glance-app-widget)
- [WidgetKit & `ControlWidget` — Apple Developer Documentation](https://developer.apple.com/documentation/widgetkit/creating-controls-to-perform-actions-across-the-system)
- [Updating Widgets with WidgetKit Push Notifications — Apple Developer Documentation](https://developer.apple.com/documentation/WidgetKit/Updating-widgets-with-widgetkit-push-notifications)
- [Implementing an iOS Settings Bundle — Apple Developer Archive](https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/UserDefaults/Preferences/Preferences.html)
