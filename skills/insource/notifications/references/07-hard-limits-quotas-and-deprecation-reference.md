# 07 — Hard Limits, Quotas & Deprecated API Graveyard (Android vs. iOS)

> **Unifying Architectural Trajectory:** Both OSes are replacing open-ended background execution with strict, auditable, time-bounded contracts. The **only** execution pattern completely free of time caps and battery throttling on both platforms is running continuous monitoring **off-device on a server** and waking mobile clients strictly via visible push when a real event occurs.

---

## 1. Background Execution, Foreground Services & Scheduling Quotas

### Android Background Track Decision Tree
1. **Finishes in seconds while user interacts?** -> Coroutines / thread pool.
2. **Immediate, user-perceptible, non-deferrable?** -> Typed **Foreground Service** + visible notification.
3. **Deferrable or periodic?** -> **`WorkManager`** (or Exact Alarm strictly for clocks/calendars).

| Android API | Status & History | Hard Android Limits | Gate | iOS Counterpart | Hard iOS Limits |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **FGS — `dataSync`** | Migrate away (6h cap **Android 15**) | Max **6h / 24h** shared across app's `dataSync` services; invokes `onTimeout()` seconds before ANR; cannot restart until user foregrounds app | `G1`+`G2` | `BGProcessingTask` + Background `URLSession` | Non-deterministic (usually charging + idle), few mins; `nsurlsessiond` handles transfers |
| **FGS — `mediaProcessing`** | Time-capped (**Android 15**) | Max **6h / 24h** (separate budget from `dataSync`); must stop immediately on `onTimeout()` | `G1` | `BGContinuedProcessingTask` (iOS 26+) / `BGProcessingTask` | Finite user-initiated tasks with visible progress; aborted under thermal/battery pressure |
| **FGS — `shortService`** | Brief (**Android 14**) | Max **3 minutes** / launch; ignores `START_STICKY`; no background restart; ANR if `onTimeout()` ignored | `G1` | `beginBackgroundTask` | Shrunk 10m (iOS 4–6) -> 3m (iOS 7–12) -> **~30 seconds** (iOS 13+) before `0x8badf00d` kill |
| **FGS — `specialUse`** | Play review (**Android 14**) | **No OS time cap**; requires `PROPERTY_SPECIAL_USE_FGS_SUBTYPE`; Play rejects without video proof | `G2` *(open sideload)* | **None** | Completely prohibited at OS level (`G1`) |
| **Background FGS Launch** | Blocked (**Android 12/14/15**) | Throws `ForegroundServiceStartNotAllowedException`; Android 15 blocks `BOOT_COMPLETED` for `dataSync`, `camera`, `microphone`, `mediaPlayback`, `phoneCall`, `mediaProjection` | `G1` | `Suspended` state | Blocked since iOS 4; requires OS wake trigger (Push/Location/BLE) |
| **`WorkManager` Periodic** | Active floor | **15-min minimum interval** (**5-min** flex min); **10-min max** single run; deferred in Doze | `G1` | `BGAppRefreshTask` | No guaranteed cadence; **~30s runtime**; halted if swiped away or Low Power Mode active |
| **`WorkManager` Expedited** | Quota-bound (**Android 12**) | Bounded by `App Standby Bucket` quotas (short bursts of a few minutes) | `G1` | `beginBackgroundTask` | ~30s foreground-exit window |
| **`App Standby Buckets`** | Mandatory (Android 9; `Restricted` 11/12) | 5 tiers: **Active**, **Working Set** (<=2h job delay), **Frequent** (<=8h), **Rare** (<=24h, ~5 high-priority FCM/day), **Restricted** (1 job & 1 alarm/day) | `G1` | `dasd` (`Duet Activity Scheduler`) | Closed-source scoring engine throttling/dropping background tasks & silent pushes |
| **Exact Alarms (`AlarmManager`)** | Strictly gated (12/13/14+) | `SCHEDULE_EXACT_ALARM` denied by default Android 14+; in Doze `setExactAndAllowWhileIdle` throttled to **~1 / 9 min**; Play locks `USE_EXACT_ALARM` to clocks/calendars | `G1`+`G2` | `UNCalendarNotificationTrigger` / `AlarmKit` | Local pending queue capped at **64 per app** (excess silently dropped); zero bg code |
| **`Doze Mode`** | Mandatory (Android 6+) | Halts network/WakeLocks/jobs when stationary + screen-off + on-battery; maintenance windows back off **1h -> 2h -> 4h -> up to 6h** | `G1` | Suspension + Low Power | Suspends ~30s after leaving foreground regardless of motion; halts bg work in Low Power |
| **`BroadcastReceiver.onReceive`** | Brief (implicit blocked Android 8) | Hard **~10s foreground / ~60s background** timeout before ANR (even with `goAsync()`) | `G1` | **None** | No generic system broadcast bus or `BOOT_COMPLETED` |

---

## 2. Notifications, Push (`FCM`/`APNs`) & Live Surface Quotas

| Mechanism | Hard Android Limits | Gate | iOS Counterpart & Hard Limits |
| :--- | :--- | :--- | :--- |
| **Active Count & Rate Limit** | Max **25 active notifications** / app (cut from 50 in Android 12+); ~5 updates/sec throttle; Android 15 Cooldown lowers rapid burst volume | `G1` | Max **64 pending local notifications** / app (excess silently dropped); OS collapses bursts |
| **Actions & Custom UI** | **3 actions** max (**5 fixed slots** `MediaStyle` 13+); `RemoteViews` **64dp collapsed / 252dp expanded**; **1 MB Binder** IPC; no `EditText`/`WebView`/scroll | `G1` | **4 actions** max (**first 2** in compact views); no collapsed custom UI; `ContentExtension` **~24–50 MB RAM** |
| **Full-Card Color (`setColorized`)** | Ignored unless bound to **active FGS** + standard template | `G1`+`G2` | Prohibited on standard notifications (Live Activities / Content Extensions only) |
| **Permission & Channels** | `POST_NOTIFICATIONS` mandatory opt-in (Android 13+, suppressed after 2 denials); Channels mandatory & immutable (Android 8+) | `G1` | Opt-in mandatory (+ `.provisional` since iOS 12); no OS Channels (app-wide toggle only) |
| **OTP Redaction** | Auto-redacted from untrusted listeners (**Android 15**); **3h delay** programmatic SMS OTP (**Android 17**) | `G1` | Third-party notification listeners never existed |
| **`Full-Screen Intent`** | Locked-screen wake only; auto-grant & Play restricted to calls/alarms (Android 14+) | `G1`+`G2` | `CallKit` + `PushKit` strictly for real VoIP calls |
| **Cloud Push (`FCM` vs. `APNs`)** | **4 KB** max payload; max **4 `collapse_key`s**/device; **100** offline messages (**28-day** max TTL); collapsible burst 20 (refill 1/3 min); high-priority deprioritized if no visible alert shown | `G1` | **4 KB** max (**5 KB** VoIP); offline stores only **1 newest**/collapse; silent push (`priority: 5`) <= **2–3/hr** & dropped in Low Power; unreported VoIP push **crashes & revokes** (iOS 13+) |
| **Pre-Display Processing** | `FirebaseMessagingService.onMessageReceived`: **~10–20s** short wake window | `G1` | `UNNotificationServiceExtension`: hard **30s timeout** & **~24 MB RAM**; attachments **5 MB audio / 10 MB image / 50 MB video** |
| **Live Surfaces** | Android 16 `ProgressStyle`: ongoing journeys only, no custom `RemoteViews`, ~7-char status chip | `G1`+`G2` | `ActivityKit`: **8h live + 4h static = 12h max**; **4 KB** payload; **~30 MB RAM**; OS-throttled updates |
| **Mute / DND Bypass** | `CallStyle`, alarms, or manual `ACCESS_NOTIFICATION_POLICY` | `G1`+`G2` | `Critical Alerts` (`G3` written Apple approval — medical/security/severe weather only) |

---

## 3. Widgets, Floating Surfaces, Location & Sideloading Quotas

| Surface | Hard Android Limits | Gate | iOS Counterpart & Hard Limits |
| :--- | :--- | :--- | :--- |
| **Widgets** | `updatePeriodMillis` min **30 minutes**; `RemoteViews` only; bitmap ~1.5x screen, **1 MB Binder** | `G1` | `WidgetKit`: **~40–70 reloads/24h** (~15–60 min); **~30 MB RAM**; discrete `AppIntent` buttons/toggles only |
| **Overlays (`SYSTEM_ALERT_WINDOW`)** | No bg Activity launch (10+); hidden over permission/security dialogs (12+); **0.8 max opacity** for touch-passthrough; **off on Android Go** | `G1`+`G2` | Permanently prohibited (`G1`) |
| **Chat Bubbles** | **Max 5 visible orbs** + Overflow; requires `MessagingStyle` + long-lived Shortcut; 0 physics customization | `G1` | Not available |
| **Picture-in-Picture (`PiP`)** | Aspect ratio strictly **`1:2.39` – `2.39:1`** (`0.418`–`2.39`, crashes outside!); ~3 custom actions | `G1` | iPad iOS 9+, iPhone **iOS 14+**; video & video calls ONLY |
| **Geofencing** | Max **100 active geofences**/app; rec min radius 100–150m; 2–3 min bg latency; needs `ACCESS_BACKGROUND_LOCATION` | `G1`+`G2` | Hard cap **20 active regions**/app; two-step *"Always"* location auth |
| **Background Location** | Throttled to few updates/hr without `location` FGS; Settings-only *"Always"* grant (Android 11+); Play video review | `G1`+`G2` | Continuous needs *"Always"* or blue pill; Significant-Change wakes every **~500m / ~5 min** |
| **Personal Sideloading** | **0 expiration**, unlimited apps; Restricted Settings (ECM) on browser/file-manager installs (bypassed by `adb install`) | `G1` | Free Apple ID: **max 3 apps**, **expires every 7 days**, **10 App IDs/7d**, **0 APNs Push** (**$99/yr** for 1-yr signing + Push) |

---

## 4. Deprecated & Removed Legacy APIs (The 11-Item Graveyard)

| Retired API | Platform | Status | Modern Replacement |
| :--- | :--- | :--- | :--- |
| **Unbound Background `Service` (`startService`)** | Android | Blocked Android 8 (API 26) — `IllegalStateException` | `WorkManager` or typed FGS |
| **`IntentService`** | Android | Deprecated Android 11 | `WorkManager` / Kotlin Coroutines |
| **Visual Status-Bar Ticker (`setTicker`)** | Android | Visually removed Android 5.0 (screen readers only) | Heads-Up (or OEM/Listener Bullet) |
| **Notification Trampolines** | Android | Silently blocked Android 12 (API 31) | Direct `Activity` `PendingIntent` |
| **Background Custom Toasts (`Toast.setView`)** | Android | Blocked/Deprecated Android 11 | Standard notification / in-app `Snackbar` |
| **General `READ_SMS` & `CALL_LOG`** | Android (Play) | Banned on Play Jan 2019 | `SMS Retriever`, `SMS User Consent`, `CallScreeningService` |
| **`SCREEN_BRIGHT_WAKE_LOCK`** | Android | Deprecated since Android 4.2 | `setTurnScreenOn(true)` + `Full-Screen Intent` |
| **Legacy `Background Fetch`** | iOS | Deprecated iOS 13 | `BGAppRefreshTask` (`BGTaskScheduler`) |
| **`UILocalNotification`** | iOS | Deprecated iOS 10 | `UNUserNotificationCenter` |
| **Silent VoIP Push without `CallKit`** | iOS | Fatal OS crash + revocation since iOS 13 | Standard APNs or `CallKit` for real calls |
| **`Today Extensions` Widgets** | iOS | Deprecated iOS 14; **Removed iOS 18** | `WidgetKit` |

---

## Authoritative Sources

- [Foreground Service Timeouts & Android 15 FGS Types — Android Developers](https://developer.android.com/develop/background-work/services/fgs/timeout)
- [Define Work Requests (`WorkManager`) — Android Developers](https://developer.android.com/develop/background-work/background-tasks/persistent/getting-started/define-work)
- [Optimize for Doze and App Standby / Standby Buckets — Android Developers](https://developer.android.com/training/monitoring-device-state/doze-standby)
- [`BGTaskScheduler` — Apple Developer Documentation](https://developer.apple.com/documentation/backgroundtasks/bgtaskscheduler/shared)
- [FCM Throttling and Quotas — Firebase Documentation](https://firebase.google.com/docs/cloud-messaging/throttling-and-quotas)
- [Sending Notification Requests to APNs — Apple Developer Documentation](https://developer.apple.com/documentation/usernotifications/sending-notification-requests-to-apns)
