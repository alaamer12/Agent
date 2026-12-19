# 02 — Notification Anatomy, Templates, Action Limits, Media & Lock-Screen Wake

> **Worked Before/After Examples:** See `examples/01-android-templates-channels-and-trampoline-fix.md` and `examples/02-ios-push-extensions-actions-and-live-activities.md`.

Everything rendering *inside* the notification shade, lock screen, status bar, and app icon badges obeys strict OS layout cages and template contracts.

---

## 1. Six Notification Delivery Sources

| Source | Android Mechanism | iOS Mechanism | Key Architectural Behavior |
| :--- | :--- | :--- | :--- |
| **1. Local / Scheduled** | `WorkManager`, `AlarmManager`, Geofencing | `UNTimeIntervalNotificationTrigger`, `UNCalendarNotificationTrigger`, `UNLocationNotificationTrigger` | On-device with zero server dependency; iOS caps pending local alerts at **64 per app**. |
| **2. Remote Push** | FCM HTTP v1 (`FirebaseMessagingService`) | APNs HTTP/2 (direct or via FCM) | Delivered over one shared OS-managed low-power socket; **4 KB** payload cap. |
| **3. Silent / Data-Only Push** | FCM `data` payload without `notification` block | APNs `content-available: 1` (`apns-priority: 5`, `apns-push-type: background`) | Wakes app silently with zero UI/sound; heavily throttled by Doze / App Standby / `dasd` (<= 2–3/hr on iOS). |
| **4. Pre-Display Rich Processing** | `FirebaseMessagingService.onMessageReceived` (~10–20s window) | `UNNotificationServiceExtension` (`mutable-content: 1`, **30s / ~24 MB RAM cap**) | Decrypts E2E payloads (WhatsApp/Signal) or downloads media before OS renders the card. |
| **5. Cell Broadcast / Emergency** | AOSP `CellBroadcast` Module (Modem) | Government Alerts / Enhanced Safety Alerts | Broadcast over cellular towers (WEA, AMBER, earthquake) with zero internet/app dependency; bypasses mute switches (`G4`). |
| **6. System / Kernel Alerts** | `android` / `SystemUI` platform-signed packages | `SpringBoard` / iOS daemons | USB mode, low storage, thermals, USB debugging; impossible for third-party apps to forge (`G4`). |

---

## 2. Six Presentation Surfaces & Icon Indicators

A single notification can appear across up to six surfaces based on priority, channel, and user preferences:

1. **Status Bar Icon (Android only):** Monochrome alpha-only small icon beside clock. iOS deliberately omits status-bar notification icons.
2. **Heads-Up / Banner:** Top-edge floating alert while unlocked (`IMPORTANCE_HIGH` on Android; `Active` / `Time-Sensitive` on iOS).
3. **Notification Shade / Notification Center:** Pull-down stack of active, grouped, expandable cards.
4. **Lock Screen & Always-On Display (AOD):** Ambient lock-screen card or AOD icon/edge glow subject to privacy redaction.
5. **App Icon Indicators (Sharp Platform Split):**
   - **Android (`Notification Dot` + Long-Press Preview):** Palette-tinted dot derived automatically from active shade cards (OEMs like Samsung/Realme allow numeric counts). Long-pressing an Android icon reveals **both** App Shortcuts AND a live `Notifications` card preview that users can read/swipe away.
   - **iOS (`Badge Number` ONLY):** Red counter driven explicitly by the app or APNs `"badge"` integer (NOT automatically tied to active Notification Center cards!). Long-pressing an iOS icon shows Quick Actions and OS actions (`Edit Home Screen`, `Require Face ID`, `Remove App`) — **never** notification previews.
6. **Dynamic Island / Android 16 Status Bar Chips:** Covered in `references/04-live-surfaces-overlays-and-shell-entry-points.md`.

---

## 3. Two-Level Expansion (Grouping & Card Collapse)

1. **Level 1 — Grouping / Bundling:**
   - **Android:** Assign `setGroup("KEY")` + a summary notification (`setGroupSummary(true)`). Even without developer grouping, Android 7.0+ enforces **Auto-Bundling** the moment an app posts **>= 4 active notifications**.
   - **iOS:** Set `threadIdentifier` for conversation/topic grouping; users can override globally in OS Settings (`Automatic`, `By App`, `Off`).
2. **Level 2 — Individual Card Expansion:**
   - Every card has a compact **Collapsed** state (1–2 lines + optional thumbnail) and expands (chevron / two-finger pull on Android; long-press on iOS) to show full text, 16:9 media, message history, or action buttons.

---

## 4. Standard Templates, Direct Reply & Rich Media

### Domain-Agnostic Templates (Open for Any App)
- **`BigTextStyle`:** Expands short alerts into multi-paragraph text (emails, long incident details).
- **`InboxStyle`:** Multi-line digest summary (typically used on group summary cards).
- **`BigPictureStyle` (Android) / `UNNotificationAttachment` (iOS):**
  - Android: Square `LargeIcon` thumbnail collapsed -> 16:9 widescreen image expanded (+ animated GIF/WebP & `showBigPictureWhenCollapsed(true)` on Android 12+).
  - iOS: Processed inside `UNNotificationServiceExtension`, supports high-res images (**<= 10 MB**), GIFs, audio (**<= 5 MB**), and **auto-playing silent MP4 video loops (<= 50 MB)** directly inside expanded notifications.

### `MessagingStyle` + `RemoteInput` (Direct Reply & Smart Actions)
- **Inline Reply Architecture:** Both Shade Direct Reply and Heads-Up Quick Reply attach a `RemoteInput` to a `MessagingStyle` action (Android 7+) or `UNTextInputNotificationAction` (iOS). `SystemUI` renders the text field itself **without opening your app's UI**, dispatching submitted text in the background to a `BroadcastReceiver`/`Service` which sends the message and updates the notification in place. *(Note: `RemoteInput` `PendingIntent` requires `FLAG_MUTABLE` on Android 12+ so the OS can inject the typed text!)*
- **System-Generated Smart Actions (Android 10+):** Android's `NotificationAssistantService` automatically injects buttons like **"Copy code"** on OTPs, **"Open in Maps"** on addresses, and quick-reply chips even when the app declares zero actions.

---

## 5. Domain-Locked Templates: Calls & Media

Templates with elevated OS chrome (top pinning, status chips, lock-screen media carousels) are strictly enforced by runtime code (`G1`) and store review (`G2`):

### Calling: Android `CallStyle` vs. iOS `CallKit`
- **Android 12+ (`NotificationCompat.CallStyle`):** Three strict factory constructors — `forIncomingCall()`, `forOngoingCall()`, `forScreeningCall()`. Mandates a `Person`, renders Answer/Decline/Hang-up pills, requires a `Full-Screen Intent` (incoming) or active `phoneCall` FGS (ongoing), and promotes active calls to a timed status-bar Call Chip. **Always use AndroidX `NotificationCompat.CallStyle`** (calling `android.app.Notification.CallStyle` directly crashes on Android <= 11!). Never repurpose for urgent non-call alerts (`G1`/`G2`).
- **iOS (`CallKit` + `PushKit`):** Calls are NOT notifications. VoIP apps integrate `CallKit` for native full-screen lock-screen ringing, Recents integration, CarPlay, and Bluetooth controls.
  - **`G1` Fatal Runtime Enforcement (iOS 13+):** Every `PushKit` VoIP push **MUST** call `CXProvider.reportNewIncomingCall` synchronously/immediately. Failing to report a CallKit call causes iOS to **intentionally crash the app** and revoke VoIP push delivery.

### Media Playback: Android 13+ Fixed 5-Slot `MediaStyle` vs. iOS `Now Playing`
- **Android 13+ (`MediaStyle` + `MediaSession`):** `SystemUI` ignores arbitrary `addAction()` stacks and constructs the media card automatically from `PlaybackState` using **exactly 5 fixed app slots** — while the OS independently renders the **`This phone` Output Switcher**, **wavy seek bar**, and **album-art tap backdrop** (none of which count toward the 5-slot cap):
  1. **Slot 1 (Primary):** Play / Pause (mandatory).
  2. **Slot 2 (Left of scrubber):** Previous track (or custom fallback if disabled).
  3. **Slot 3 (Right of scrubber):** Next track (or custom fallback if disabled).
  4. **Slot 4:** `Custom Action 1` (e.g., Shuffle).
  5. **Slot 5:** `Custom Action 2` (e.g., Like/Heart). Any 3rd+ custom action is dropped on phone shade.
- **iOS (`MediaPlayer`):** Completely decoupled from `UNUserNotificationCenter`. Push metadata to `MPNowPlayingInfoCenter` and enable commands on `MPRemoteCommandCenter`; iOS renders **Now Playing** + AirPlay output switcher + adaptive podcast ±15s skip buttons.
- **No Custom `...` Popup Menus:** Neither Android `SystemUI` nor iOS Lock Screen lets apps open free-form popups from media cards. Tapping an app's custom `...` slot either opens the app or cycles an inline state (e.g., speed `1x -> 1.5x -> 2x`). True overflow menus are OS-generated (Android Auto extra actions; iOS grouping `like`/`dislike`/`bookmark` commands).

---

## 6. Action Button Caps, Custom UI Cages & Background Colorization

### Deterministic Action Ordering
- **Android:** Standard notifications allow **<= 3 actions** (`addAction()`) in insertion order.
- **iOS:** Register an ordered `actions` array of **<= 4 buttons** in `UNNotificationCategory`. iOS is **100% deterministic**: compact surfaces (banners, Apple Watch) ALWAYS display **`actions[0]` and `actions[1]`**, exposing remaining buttons on long-press. Put the two highest-frequency actions first! *(Sideways swipe on modern iOS reveals system `Options` / `Clear`, not app actions).*

### Custom Layouts & `setColorized(true)` Gate
| Customization Axis | Android | iOS |
| :--- | :--- | :--- |
| **Custom UI Mechanism** | `DecoratedCustomViewStyle` + `RemoteViews` (`TextView`, `ImageView`, `Button`, `ProgressBar`, `Chronometer`, `ViewFlipper`) | **None when collapsed/banner.** Long-press can load isolated **`UNNotificationContentExtension`** (`UIViewController`) for interactive maps/charts/carousels. |
| **Prohibited Views** | No `EditText` (use `RemoteInput`), no `RecyclerView`/scrolling lists, no `WebView` or `VideoView` | No free keyboard outside official text input action; **~24–50 MB RAM cap**. |
| **Frame & Height Cage** | Android 12+ bans fully raw unframed custom views; capped at **64dp collapsed / 252dp expanded** & **1 MB Binder IPC** | OS owns collapsed banner completely. |
| **Full-Card Color (`setColorized`)** | **`G1` Gate:** Silently ignored unless bound to an **active Foreground Service** with a standard template! | **Prohibited** on standard notifications (custom colors allowed only in Live Activities / Content Extensions). |

---

## 7. High-Leverage Notification Engine Capabilities

1. **Zero-Battery Live Chronometers:** Pass a single start/end timestamp (`setUsesChronometer(true)` on Android; `Text(timerInterval:)` in iOS Live Activities) so the OS ticks `00:01 -> 00:02` locally at zero app CPU cost.
2. **In-Place Replacement (`Same ID` / `collapse_key` / `apns-collapse-id`):** Replace live scores/tickers in place rather than spamming cards; pair with `setOnlyAlertOnce(true)` on Android so updates never re-ring or re-wake the screen.
3. **Lock-Screen Privacy Redaction (`VISIBILITY_*`):** Set `VISIBILITY_PUBLIC` (full), `VISIBILITY_PRIVATE` (show redacted `setPublicVersion(...)` placeholder until unlocked), or `VISIBILITY_SECRET` (hide completely on lock screen).
4. **Snoozing & 24-Hour History (Android Only):** Android supports half-swipe snoozing and opt-in 24-hour Notification History (Android 11+). **iOS has zero system history for dismissed notifications.**
5. **Cross-Device Dismiss Sync & Extenders:** Send a silent push invoking `cancel(notificationId)` / `removeDeliveredNotifications` when a message is read on desktop/web; attach `WearableExtender`/`CarAppExtender` for watch/car ergonomics.

---

## 8. Lock-Screen Wake Controls & Interruption Levels

### iOS Interruption Levels (iOS 15+)
Third-party iOS apps have **no `wakeScreen()` API**. Tag every notification with one of four Interruption Levels (iOS still suppresses screen wake when face-down, pocketed, or wearing an unlocked Apple Watch):
- **`passive`:** Silent delivery into Notification Center — **never** wakes screen or plays sound (scores, weather, digest).
- **`active`:** Default — wakes lock screen unless Focus Mode or Scheduled Summary holds it.
- **`timeSensitive`:** Breaks through Focus Mode & Scheduled Summary (ride arrival, security alert, urgent delivery) and wakes display.
- **`critical`:** Breaks through Focus **and physical mute switch** at full volume — strictly locked behind `G3` written Apple entitlement (medical, fire/security, severe weather).

### Android Wake Mechanics
- **`IMPORTANCE_HIGH` / `IMPORTANCE_DEFAULT`:** Requests screen wake (only if user enabled *"Wake screen for notifications"*), otherwise triggers sound/AOD/OEM Edge Lighting.
- **`IMPORTANCE_LOW` / `IMPORTANCE_MIN`:** **Never wakes the screen** — silent shade entry.
- **Forced Wake (`G1`/`G2`):** Officially permitted ONLY via `Full-Screen Intent` + `setTurnScreenOn(true)` + `setShowWhenLocked(true)` (restricted to real calls and alarms on Android 14+ & Play). Legacy `PowerManager.SCREEN_BRIGHT_WAKE_LOCK | ACQUIRE_CAUSES_WAKEUP` is deprecated and unreliable.

---

## Authoritative Sources

- [About Notifications — Android Developers](https://developer.android.com/develop/ui/compose/notifications)
- [Create a Group of Notifications — Android Developers](https://developer.android.com/develop/ui/views/notifications/group)
- [Create a Call-Style Notification (`CallStyle`) — Android Developers](https://developer.android.com/develop/ui/compose/notifications/call-style)
- [CellBroadcast Module — AOSP](https://source.android.com/docs/core/ota/modular-system/cellbroadcast)
- [Declaring Your Actionable Notification Types — Apple Developer Documentation](https://developer.apple.com/documentation/usernotifications/declaring-your-actionable-notification-types)
- [`UNNotificationServiceExtension` — Apple Developer Documentation](https://developer.apple.com/documentation/usernotifications/unnotificationserviceextension)
- [CallKit Framework — Apple Developer Documentation](https://developer.apple.com/documentation/callkit)
- [Responding to VoIP Notifications from PushKit — Apple Developer Documentation](https://developer.apple.com/documentation/pushkit/responding-to-voip-notifications-from-pushkit)
- [`MPNowPlayingInfoCenter` / `MPRemoteCommandCenter` — Apple Developer Documentation](https://developer.apple.com/documentation/mediaplayer/mpnowplayinginfocenter)
