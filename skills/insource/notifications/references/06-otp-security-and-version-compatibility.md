# 06 — OTP Auto-Fill Security, Cross-Version Compatibility, Localization & Accessibility

> **Worked Before/After Examples:** See `examples/04-compat-adapter-otp-and-fgs-timeouts.md`.

---

## 1. Zero-Inbox-Access OTP Auto-Fill Pipelines

Never request `READ_SMS` for OTP autofill (banned on Google Play since Jan 2019; impossible on iOS). Use the OS-brokered cryptographic pipelines instead:

| OTP Method | Needs `READ_SMS`? | User Prompt? | Anti-Spoofing Verification |
| :--- | :--- | :--- | :--- |
| **Android `SMS Retriever API`** | No | **No (100% automatic)** | Backend appends **11-char SHA-256 App Hash** (computed from `Package Name + App Signing Certificate`). Google Play Services verifies the hash and forwards **only that single SMS** to the signed app. |
| **Android `SMS User Consent API`** | No | **Yes (1-time bottom sheet)** | Use when legacy bank SMS gateways cannot append the 11-char hash. Play Services watches 5 min for a 4–10 char code from a non-contact sender and asks the user to approve that exact message once. |
| **Android OS Keyboard Autofill** | No | 1-tap keyboard chip | OS/Gboard extracts OTP automatically without app SMS access. |
| **iOS Domain-Bound OTP (`.oneTimeCode`)** | No | 1-tap QuickType chip | Format SMS ending with **`@example.com #123456`**. iOS verifies `@example.com` against **`Associated Domains` (AASA)** and refuses to suggest the code on phishing domains or spoofed apps! |

### Closing the Notification-Listener OTP Loophole (Android 15 & 17)
- **Android 15 (API 35):** Automatically detects OTP-bearing notifications and **redacts their content** from untrusted `NotificationListenerService` apps (`G1`).
- **Android 17:** Adds a **3-hour delay** on programmatic SMS OTP reads for non-exempt apps, making `SMS Retriever API` and `SMS User Consent API` the only viable real-time Android flows.

---

## 2. Six-Generation Android Evolution Matrix (Android 10 -> 16)

Apps tested only on legacy handsets (Android 10/11) silently break on modern Android unless designed for all six inflection points:

| Release | Breaking Notification / Background Shift |
| :--- | :--- |
| **Android 11 (API 30)** | Dedicated Conversations shade section, Quick Settings Media Carousel, **`Bubbles API`**. |
| **Android 12 (API 31)** | **Notification Trampolines blocked**; `PendingIntent` mutability mandatory; custom `RemoteViews` forced into OS frame (64dp/252dp); **`CallStyle`**; active cap cut 50 -> **25**; background FGS launch blocked. |
| **Android 13 (API 33)** | Mandatory opt-in **`POST_NOTIFICATIONS`** (alerts silently drop without grant!); 5-slot fixed `MediaStyle`; **Restricted Settings** on sideloaded APKs. |
| **Android 14 (API 34)** | **`USE_FULL_SCREEN_INTENT`** auto-grant restricted to calls/alarms; users can swipe away most ongoing FGS cards; mandatory **14 typed FGS declarations** + 3-min `shortService`. |
| **Android 15 (API 35)** | **6h/24h cap** on `dataSync` & `mediaProcessing` FGS (`onTimeout()` mandatory); **`BOOT_COMPLETED`** blocked for 6 FGS types; **OTP Redaction**; **Notification Cooldown**; expanded Restricted Settings (ECM). |
| **Android 16 (API 36)** | **`ProgressStyle` Live Updates** (status-bar chip + promoted lock-screen card); mandatory responsive resizability on `sw600dp+` large screens. |

---

## 3. Four Cross-Version Compatibility Engineering Patterns

Never scatter ad-hoc `if (SDK_INT >= ...)` checks across UI classes. Select the exact pattern matching the version gap:

| Gap Type | Pattern | Implementation Rule |
| :--- | :--- | :--- |
| **1. Incremental notification APIs** (Channels, `CallStyle`, `MessagingStyle`, Shortcuts) | **`AndroidX Compat`** | Write one unified code path against `NotificationCompat`, `NotificationManagerCompat`, and `ShortcutManagerCompat` (prevents `NoClassDefFoundError` on older devices). |
| **2. Net-new OS surface absent on older OS** (iOS 14 PiP, iOS 16.1 Live Activities, Android 16 Live Updates) | **Runtime Guard + Graceful Degradation** | Gate with `if #available(iOS 16.1, *)` / `SDK_INT >= 36` and fall back cleanly to collapsible standard push updates. |
| **3. Two completely distinct engines** (Legacy `WindowManager` Chat Heads vs. Android 11+ `Bubbles API`) | **Adapter / Strategy Interface + Factory** | Define one domain interface (e.g., `FloatingChatService`), isolate legacy and modern implementations, and bind once in a factory. |
| **4. Tiny legacy OS share (< 2%)** | **Strategic `minSdk` / Deployment Target Bump** | Separate `targetSdk` (annual store mandate) from `minSdk`; raise `minSdk` once analytics drop below threshold and delete legacy adapters cleanly. |

---

## 4. Localization, RTL, Accessibility & Fatigue Hygiene

1. **Localization (Client vs. Server):** Use APNs `title-loc-key`/`loc-key` + `Localizable.strings`, FCM `title_loc_key`/`body_loc_key` + `strings.xml`, OR send `data`-only / `mutable-content: 1` payloads localized dynamically in `onMessageReceived` / `UNNotificationServiceExtension`. Always isolate embedded LTR tokens (OTPs, phone numbers, URLs) inside RTL Arabic/Hebrew notifications with Unicode BiDi isolation (`\u2068...\u2069`).
2. **Accessibility:** Provide concise, role-free labels on every action button (`"Reply"`, `"Mark as Read"` — not `"Reply button"`), attach `contentDescription` / `.accessibilityLabel` to custom `RemoteViews` / `WidgetKit` / `ActivityKit` elements, and avoid decorative emoji strings that VoiceOver/TalkBack reads verbatim.
3. **Notification Fatigue & Quiet Hours:** Enforce server-side rate caps and user-configurable Quiet Hours; pair rapid updates with `collapse_key` / `apns-collapse-id` and `setOnlyAlertOnce(true)` so Android 15 Notification Cooldown doesn't mute your alerts and users don't disable your channel permanently.

---

## Authoritative Sources

- [Request SMS Verification (`SMS Retriever API`) — Android Developers](https://developer.android.com/identity/sms-retriever)
- [Behavior Changes: All Apps (Android 15 OTP Redaction) — Android Developers](https://developer.android.com/about/versions/15/behavior-changes-all)
- [Android 17 Behavior Changes (Delayed SMS OTP Access) — Android Developers](https://developer.android.com/about/versions/17/behavior-changes-all)
- [App Security in the Agentic Era — Android Dev Summit](https://developer.android.com/events/dev-summit/talks/app-security-in-the-agentic-era)
