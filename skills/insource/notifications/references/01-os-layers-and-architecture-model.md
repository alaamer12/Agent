# 01 — Four OS Layers, Architectural Model & Enforcement Gates

> **Core Principle:** Mobile apps are **Intent Producers**, never screen or CPU owners. Separate every requirement into its true OS layer and enforcement gate before designing UX or promising cross-platform parity.

---

## 1. The Four OS Layers Confused as "Notifications"

Every visual alert or background trigger users call a "notification" originates in one of four independent OS subsystems:

```text
                       [ Mobile App — Intent Producer ]
         ┌─────────────────┬──────────────────┬──────────────────┐
         ▼                 ▼                  ▼                  ▼
[ Layer 1 ]         [ Layer 2 ]        [ Layer 3 ]        [ Layer 4 ]
Notification Sys    Windowing/Live     Background/Sys     In-App UI Only
NotificationMgr     WindowManager      FGS / WorkMgr      Snackbar / Toast
UNUserNotifCenter   PiP / Bubbles      BGTask / Boot      In-App Banner
FCM / APNs          Overlays / Live    VPN / A11y         Custom Modal
         │                 │                  │                  │
         └─────────────────┴──────────────────┘                  ▼
                           ▼                             App Viewport Only
              [ OS Arbiter: SystemUI / SpringBoard ]     (OS Unaware)
                           ▼
        [ Display, Lock Screen, Audio, Haptics, Battery ]
```

---

## 2. Real-World Feature Rosetta Stone (User Perception -> True Mechanism)

Use this lookup whenever a stakeholder asks *"Make it work like [App X]"*:

| User-Visible Behavior | True Android Mechanism | Underlying Architecture | iOS Equivalent & Hard Boundary |
| :--- | :--- | :--- | :--- |
| **"You haven't opened this app lately"** | Local / Scheduled Notification (`WorkManager` / `AlarmManager`) | Generated locally on-device (or in-app `Snackbar` if open); zero backend push. | `UNTimeIntervalNotificationTrigger` / `UNCalendarNotificationTrigger` (capped at **64 pending**). |
| **Instant database / server alert** | Remote Push via FCM HTTP v1 | Backend sends <= 4 KB payload to FCM; Google's persistent socket wakes device. | APNs HTTP/2 (direct or routed via FCM); <= 4 KB payload. |
| **Spotify lock-screen & shade player** | `MediaStyle` + `MediaSession` | Bound to active playback session; Android 11+ promotes into Quick Settings Media Carousel. | `MPNowPlayingInfoCenter` + `MPRemoteCommandCenter` (decoupled from notifications). |
| **ZArchiver live extraction bar** | Progress Notification (`setProgress`) + Foreground Service | Reuses same notification ID; evolves into Android 16 `ProgressStyle` Live Updates. | Standard iOS cards have **no live progress bar**; use **Live Activities** (`ActivityKit`). |
| **SHAREit persistent active card** | Ongoing Notification (`setOngoing(true)`) + FGS | Bound to active transfer service; Android 14+ allows swiping away most ongoing cards while service runs. | No generic ongoing card; use Live Activities or OS status pills (blue/orange/green). |
| **Always-on adult / content blocker** | `AccessibilityService` + `SYSTEM_ALERT_WINDOW` + local `VpnService` | Accessibility inspects URLs, local VPN filters DNS, overlay blocks browser. | **Overlays prohibited.** Restricted to **Family Controls / Screen Time API** (`G3`) + **Network Extensions**. |
| **YouTube mini video outside app** | Picture-in-Picture (`enterPictureInPictureMode`) | Windowing mode restricted to video, video calls, and turn-by-turn navigation. | `AVPictureInPictureController` (iPhone since iOS 14; video and video calls ONLY). |
| **Messenger floating circular orb** | Legacy: `SYSTEM_ALERT_WINDOW`; Modern (Android 11+): `Bubbles API` | System-managed floating orb opening an embedded resizable `Activity`. | **Not available on iPhone.** |
| **Floating WhatsApp inside Game Space** | Freeform / Floating Multi-Window (OEM: Realme FlexDrop, Samsung Pop-up) | OEM windowing mode invoked by Game Space. | **Not available on iPhone** (iPadOS only via Slide Over / Windowed Apps / Stage Manager). |
| **Alert immediately after phone reboot** | `RECEIVE_BOOT_COMPLETED` BroadcastReceiver (or Direct Boot) | System broadcasts boot completion (Android 15 blocks 6 FGS types from launching here). | **Blocked.** Third-party iOS apps cannot execute code on device boot. |
| **Google "Are you trying to sign in?" instant full-screen prompt** | Google GMS Privileged Prompt (`G4`); `Full-Screen Intent` for 3rd-party calls/alarms | GMS can raise UI over active apps; 3rd-party `Full-Screen Intent` only wakes locked screens (calls/alarms on Android 14+). | **Apple first-party only.** Third parties cannot hijack active screens; only `CallKit` renders full-screen incoming calls. |

---

## 3. High-Level Platform Capability Matrix (Android vs. iOS)

| Capability | Android | iOS (iPhone) |
| :--- | :--- | :--- |
| **Runtime notification permission** | Opt-in since Android 13 (`POST_NOTIFICATIONS`); opt-out on Android <= 12 | Opt-in since early iOS (+ silent `.provisional` trial since iOS 12) |
| **Per-category OS Settings controls** | Mandatory **Notification Channels** (Android 8+) | App-wide all-or-nothing OS toggle (granular filters must live inside app) |
| **Inline direct reply** | `MessagingStyle` + `RemoteInput` | `UNTextInputNotificationAction` |
| **Live updating cards (delivery/rides)** | Android 16 `ProgressStyle` Live Updates / FGS `setProgress` | Live Activities + Dynamic Island (`ActivityKit`, iOS 16.1+) |
| **Floating chat bubbles** | Native `Bubbles API` (Android 11+) | Not supported |
| **Freeform floating app windows** | Freeform / OEM skins (phones & tablets) | Not supported on iPhone (iPadOS only) |
| **Picture-in-Picture (PiP)** | Video, video calls, and navigation | Video and video calls ONLY |
| **Drawing over other apps (Overlays)** | `SYSTEM_ALERT_WINDOW` (hardened Android 10–15; off on Android Go) | Permanently prohibited |
| **Reading other apps' notifications** | `NotificationListenerService` (OTP redacted Android 15+) | Permanently prohibited for apps (Bluetooth ANCS wearables only) |
| **Auto-start on device boot** | `RECEIVE_BOOT_COMPLETED` (FGS restrictions Android 15+) | Permanently prohibited |
| **Status bar notification icons** | Monochrome small icon beside clock | Never shown in status bar |
| **Bypassing silent / mute switch** | `CallStyle`, alarms, or user-granted `ACCESS_NOTIFICATION_POLICY` | **Critical Alerts** (`G3` written Apple entitlement) |
| **Full-screen lock-screen wake** | `Full-Screen Intent` (calls/alarms only on Android 14+ & Play) | `CallKit` for real VoIP calls ONLY |

---

## 4. The Four Restriction Enforcement Gates (`G1`–`G4`)

Always tag every constraint in a design or audit with its exact gate—illustrated with a caller-ID app like **Truecaller**:

| Gate | Sideloaded APK? | Indie Dev Access? | Enforcement Mechanism | Concrete Examples |
| :--- | :--- | :--- | :--- | :--- |
| **`G1` OS Technical Gate** | Only if code obeys OS contract | Yes | Runtime ignores call, throws exception, or kills process | `setColorized(true)` requires FGS; iOS kills app ignoring `CallKit` on VoIP push; Android 15 6h `dataSync` cap |
| **`G2` Store Policy Gate** | **Yes (open locally)** | Yes (in approved domain) | OS executes freely; Google Play / App Store rejects release | `specialUse` FGS, `USE_FULL_SCREEN_INTENT` outside calls/alarms, `REQUEST_IGNORE_BATTERY_OPTIMIZATIONS` |
| **`G3` Pre-Approval / Entitlement** | No (locked until granted) | Yes (formal application) | Public SDK stays disabled until signed approval | iOS `Critical Alerts` & `Family Controls`; Play `CALL_LOG` / `READ_SMS` declarations for Truecaller-class dialers |
| **`G4` System / OEM / Enterprise** | No (Root/MDM/ADB only) | No | Platform Signing Key, private frameworks, or `Device Owner` | `@SystemApi`, `IA_SETTINGS`, `Google Prompt`, Realme `FlexDrop`, Apple Maps lock-screen takeover |

---

## Authoritative Sources

- [About Notifications — Android Developers](https://developer.android.com/develop/ui/compose/notifications)
- [Platform Architecture — Android Developers](https://developer.android.com/guide/platform)
- [User Notifications Framework — Apple Developer Documentation](https://developer.apple.com/documentation/usernotifications)
- [FCM Architectural Overview — Firebase Documentation](https://firebase.google.com/docs/cloud-messaging/fcm-architecture)
- [App Review Guidelines — Apple Developer](https://developer.apple.com/app-store/review/guidelines/)
