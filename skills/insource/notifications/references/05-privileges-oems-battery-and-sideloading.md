# 05 — Privilege Hierarchy, OEM Battery Killers, Root Security & Sideloading vs. Google Play

> **Worked Before/After Examples:** See `examples/04-compat-adapter-otp-and-fgs-timeouts.md` and `examples/05-audit-finding-and-verification-harness.md`.

Understanding **who controls which layer** resolves why identical APKs behave differently across Pixels, Xiaomis, Samsungs, Realmes, sideloaded personal builds, and Google Play releases.

---

## 1. Privilege Topology: Android's 3-Tier Pyramid vs. Apple's 2-Tier Model

### Android (Three Separate Authorities)
1. **Tier 1 — Google Alone (AOSP + Closed-Source GMS):** Owns the unified FCM persistent socket, `Google Prompt` first-party sign-in UI over active apps, Play Protect, Play Integrity, and annual Play/SDK rules.
2. **Tier 2 — OEMs (`Platform Signing Key` + `/system/priv-app`):** Samsung (One UI), Xiaomi (HyperOS/MIUI), OPPO/Realme (ColorOS/Realme UI), Honor modify AOSP and hold `@SystemApi` + `signature|privileged` allowlists: direct `SystemUI`/`WindowManager` control (Bullet Notifications, FlexDrop, Pop-up View, DeX, Edge Lighting), `START_ACTIVITIES_FROM_BACKGROUND` (blocked for normal apps since Android 10), silent `INSTALL_PACKAGES`, and proprietary battery daemons.
3. **Tier 3 — Third-Party Apps (Public SDK Sandbox):** Isolated Linux UID (`10000+`). Standard notifications, PiP, `WorkManager`, and FCM are open; overlays, Notification Listener, Accessibility, and Full-Screen Intent require manual opt-in + Play policy review.

### Apple (Two Tiers — Zero OEM Layer)
1. **Tier 1 — Apple First-Party (`Private Frameworks` + `LaunchDaemons`):** Lock-screen Maps takeover, AirPods/2FA popups, boot-started daemons (iMessage, Find My), system-wide Apple Watch forwarding. Touching private APIs triggers automatic App Store rejection.
2. **Tier 2a — Managed Entitlements (`G3` Written Approval):** `Critical Alerts`, `Family Controls / Screen Time`, `CarPlay`, `CallKit`.
3. **Tier 2b — Standard Public iOS SDK:** APNs (requires **$99/yr** Developer account), `ActivityKit` Live Activities, `UNNotificationServiceExtension`, `WidgetKit`, video PiP, non-deterministic `BGTaskScheduler`.

### The Standard Contract (How Apps Work Across OEMs Without OEM Code)
- **~95% Standard Contract:** Apps publish standard `NotificationCompat` fields (`MessagingStyle`, `EXTRA_TITLE`, `EXTRA_TEXT`, `CATEGORY_MESSAGE`) and stop; OEMs consume that contract inside Game Space Bullet Notifications, Edge Lighting, and Wear OS.
- **Defensive Workarounds (`Build.MANUFACTURER`):** Used *only* to mitigate OEM breakage (e.g., guiding Xiaomi/Realme users to hidden `Autostart` / unrestricted battery screens).
- **Direct Hardware SDKs (Rare):** Reserved for massive platforms justifying vendor-specific work (S Pen, Galaxy Flip cover screen).

---

## 2. OEM Battery Killers & Hardware Longevity Effects

Beyond stock AOSP Doze and App Standby Buckets, OEMs layer proprietary killers: **Xiaomi `PowerKeeper`**, **Samsung `Sleeping` / `Deep Sleeping Apps`**, and **OPPO/Realme `Athena`**.
- **Notification Delays & Secret Whitelists:** Identical APKs work instantly on Pixel yet suffer 30+ min delays or silent drops on Xiaomi/Realme while OEMs silently whitelist global giants (WhatsApp, WeChat). *(Android 14+ introduced Google–OEM alignment initiatives starting with Samsung to improve compliance).*
- **The Task-Killer Paradox & Hardware Lifespan:** Over-aggressive OEM killing forces repeated CPU-heavy Cold Starts (burning *more* daily battery). Across 2–5 years on identical silicon/cells, OEM thermal charging ceilings (44°C vs. 38°C), 80% charge caps, Bypass Charging, LTPO HAL stepping, and background UFS flash I/O directly govern battery health and OLED longevity.
- **Architectural Defense:** Never depend on persistent client polling to survive OEM killers — run continuous watching **off-device on a server** and deliver high-priority **visible FCM pushes** (with in-app troubleshooting links to OEM battery settings only for critical local-only apps).

---

## 3. Android's Four Linux UID Tiers (`10000+` -> `2000` -> `1000` -> `0`)

| Dimension | Standard User App | ADB Bridge (`Shizuku`) | OEM / System App | Root (`Magisk` / `KernelSU`) |
| :--- | :--- | :--- | :--- | :--- |
| **Linux UID** | `10000+` | `2000` (`shell`) | `1000` (`system`) + Platform Key | **`0` (`root`)** |
| **User-grantable inside OS?** | Yes (Settings/dialogs) | Yes (Wireless ADB; resets on reboot) | No (factory signing only) | No (bootloader unlock + boot/kernel patch) |
| **`@SystemApi` & `SystemUI`** | Blocked | Partial (`shell` scope, e.g., `WRITE_SECURE_SETTINGS`) | Full (official) | Full (`su` / Zygisk / LSPosed) — *still lacks OEM Platform Key!* |
| **Modify `/system` & Kernel** | Impossible | Impossible | OEM OTA only | Full control |
| **`Play Integrity` / Banking** | Safe | **Safe** (AVB intact) | Safe | **Broken** (Verified Boot broken) |
| **iOS Equivalent** | App Store app | None | Apple First-Party | Jailbreak (rare kernel/hardware exploits; no official unlock) |

---

## 4. Personal Sideloaded APKs vs. Google Play Store Policies

### The Three Local OS Gates Remaining on Sideloaded APKs
1. **Restricted Settings (`ECM`, Android 13+, expanded Android 15):** Browser/file-manager installs lock `AccessibilityService`, `NotificationListenerService`, and (Android 15+) `READ_SMS`, `CALL_LOG`, `SYSTEM_ALERT_WINDOW`. Unlock locally via **App Info -> `⋮` -> Allow restricted settings** (or bypass completely via **`adb install app.apk`** or a session-based installer like F-Droid).
2. **Special App Access:** Manual switches under *Settings -> Apps -> Special app access* (Overlay, Notification Access, Usage Access, All Files, Install Unknown Apps).
3. **Google Play Protect:** Unsigned APKs declaring sensitive permissions prompt *"More details -> Install anyway"*.

### Six-Domain Sideloading vs. Google Play Policy Matrix

| Permission / Policy | Sideloaded Personal APK | Google Play Store Policy | Play-Approved Alternative |
| :--- | :--- | :--- | :--- |
| **Typed FGS (`specialUse`, `location`, `dataSync`, `phoneCall`)** | **Works** (`specialUse` has **no OS time cap**; `dataSync` still capped 6h by OS!) | Mandatory Console declaration + **YouTube demo video** per FGS type | `WorkManager`, FCM, `User-Initiated Data Transfer` |
| **`REQUEST_IGNORE_BATTERY_OPTIMIZATIONS`** | **Works immediately** on user grant | Rejected by default (strict audit: Tasker/medical/safety/non-FCM VoIP only) | High-priority FCM + `WorkManager` |
| **`USE_EXACT_ALARM` / `USE_FULL_SCREEN_INTENT`** | Auto-granted (`USE_EXACT_ALARM`); manual App Info toggle (Android 14+ FSI) | Restricted strictly to **clocks/calendars** (exact alarm) & **calls/alarms** (FSI) | `SCHEDULE_EXACT_ALARM`, `IMPORTANCE_HIGH` Heads-Up |
| **`ACCESS_BACKGROUND_LOCATION`** | Works via Settings *"Allow all the time"* | Full declaration + prominent disclosure + proof video | Foreground location / geofencing justification |
| **`READ_SMS` / `SEND_SMS` / `READ_CALL_LOG`** | **Works** (unlock Restricted Settings on Android 15+) | Strictest Play audit: Default SMS/Phone handlers & narrow anti-fraud/caller-ID only | `SMS Retriever API`, `SMS User Consent API`, `CallScreeningService` |
| **`MANAGE_EXTERNAL_STORAGE` / `READ_MEDIA_IMAGES\|VIDEO`** | **Works** via Special App Access / runtime dialog | Video review (file managers/backup/AV only); **2024–2025 Photo Picker mandate** bans broad media perms for one-off uploads | `MediaStore`, `SAF`, zero-permission **Android Photo Picker** |
| **`QUERY_ALL_PACKAGES` / `REQUEST_INSTALL_PACKAGES`** | **Works** (auto / *"Install unknown apps"*) | Strong justification required; **self-updating Play apps strictly banned** | Manifest `<queries>` block; Play In-App Updates |
| **`BIND_ACCESSIBILITY_SERVICE`** | **Works** (unlock Restricted Settings) | Harshest audit: primarily disability tools (`isAccessibilityTool="true"`); **banned** for call recording, auto-clickers, scraping | Public APIs / official integrations |
| **`BIND_NOTIFICATION_LISTENER_SERVICE`** | **Works** *(OS still redacts OTPs on Android 15+!)* | Local-only privacy disclosure; rejected if exfiltrating or harvesting for ads | Official app integrations |
| **`SYSTEM_ALERT_WINDOW` / `BIND_VPN_SERVICE`** | **Works** (Special App Access / OS VPN dialog) | Overlays banned for out-of-app ads/Tapjacking; **VPN strictly banned for system-wide ad blocking** or traffic monetization | `Bubbles API` / genuine encrypted VPN only |
| **`BIND_DEVICE_ADMIN` / `PACKAGE_USAGE_STATS` / Health Connect** | Works locally after manual toggles/consent | EMM/MDM or anti-theft only; strict privacy disclosure; Health Connect per-scope allowlist | Scoped APIs |
| **Commercial, Code-Loading & Testing Rules** | Self-update `.apk`/`.dex`, 0% external payments, ad-blockers/scrapers, $0 instant install, `targetSdk >= 23` | Zero dynamic code/APK download, mandatory Play Billing (15–30% digital goods), **$25 fee + 12 testers / 14 continuous days** (new personal accounts), annual `targetSdk` bump | Play Billing / compliant channels |

### The OS Red Line (Even a Sideloaded APK Cannot Cross Alone — Requires ADB / Shizuku / Root)
1. Silent **`INSTALL_PACKAGES`** (`signature|privileged` -> needs Shizuku/ADB, Device Owner, or Root).
2. **`WRITE_SECURE_SETTINGS`** (not in Settings UI -> one-time `adb shell pm grant <pkg> android.permission.WRITE_SECURE_SETTINGS`).
3. **`@SystemApi` & `READ_LOGS`** (`UID 1000` -> needs Shizuku `UID 2000` or Root `UID 0`).
4. **Bypassing Android 15's 6h `dataSync` / 3m `shortService` OS timeout** (hard kernel/system timeout -> switch personal APK to **`specialUse` FGS** instead).
5. **Reading OTPs via `NotificationListenerService` on Android 15+** (hard OS redaction -> use `READ_SMS` in a personal APK after unlocking Restricted Settings).
6. **`Device Owner` / Full Kiosk Mode** (requires `adb shell dpm set-device-owner` on an account-free/freshly wiped device).

---

## Authoritative Sources

- [Platform Architecture — Android Developers](https://developer.android.com/guide/platform)
- [Permissions & Privileged Allowlists / App Sandbox / SELinux / Verified Boot — AOSP](https://source.android.com/docs/core/permissions)
- [Don't Kill My App! — OEM Background Restriction Benchmarks](https://dontkillmyapp.com/google)
- [Google Play FGS & Full-Screen Intent Policy](https://support.google.com/googleplay/android-developer/answer/13392821?hl=en-GB)
- [Google Play Sensitive Permissions (`SMS`/`CALL_LOG`)](https://support.google.com/googleplay/android-developer/answer/16558241?hl=en-GB)
- [Google Play Restricted Permissions with Minimum Scope (Photo Picker)](https://support.google.com/googleplay/android-developer/answer/16935362?hl=en-GB)
- [Google Play `AccessibilityService` Policy](https://support.google.com/googleplay/android-developer/answer/10964491?hl=en-GB)
- [Google Play `VpnService` Policy](https://support.google.com/googleplay/android-developer/answer/12564964?hl=en-GB)
- [Google Play Device & Network Abuse Policy](https://support.google.com/googleplay/android-developer/answer/16559646?hl=en-GB)
- [Google Play App Testing Requirements (12 Testers / 14 Days)](https://support.google.com/googleplay/android-developer/answer/14151465?hl=en-GB)
