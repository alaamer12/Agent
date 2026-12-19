# 08 — Cross-Platform Framework Playbooks (React Native / Expo, Flutter, Capacitor)

Cross-platform wrappers do **NOT** lift any OS `G1`–`G4` limit—and they introduce two extra failure traps: **(1) headless background JS/Dart isolates** that cannot touch UI state, and **(2) iOS native extension targets** (`UNNotificationServiceExtension`, `ActivityKit` Live Activities, `WidgetKit`, `ControlWidget`) that **MUST** be authored as native Swift targets inside Xcode regardless of your main framework.

Always inspect `package.json`, `pubspec.yaml`, `app.json`, `ios/`, and `android/` before recommending or installing packages.

---

## 1. Honest Cross-Stack Capability Matrix

| Capability | Native (Kotlin / Swift) | React Native / Expo (`@notifee` / `expo-notifications`) | Flutter (`firebase_messaging` + `flutter_local_notifications`) | Ionic / Capacitor (`@capacitor/push-notifications`) |
| :--- | :--- | :--- | :--- | :--- |
| **Channels, Categories, Direct Reply** | 100% native | Full via `@notifee/react-native` (Dev Build / bare) | Full via `flutter_local_notifications` / `awesome_notifications` | Basic via official plugins; rich reply needs native/community plugins |
| **Background Data-Only Push Handling** | Native service / extension | Headless JS task (`setBackgroundMessageHandler` — zero UI/nav hooks!) | `@pragma('vm:entry-point')` top-level Dart isolate (must re-init plugins!) | Limited inside WebView; needs native Android/iOS handler for killed-app decryption |
| **iOS `UNNotificationServiceExtension` (Decrypt / Rich Media)** | Native Swift target | **MUST add native Swift App Extension** (Expo config plugin or Xcode target) | **MUST add native Swift App Extension** in `ios/` | **MUST add native Swift App Extension** in `ios/` |
| **iOS Live Activities / Dynamic Island & `WidgetKit`** | Native SwiftUI target | **Native SwiftUI Widget Extension** + native bridge module | **Native SwiftUI Widget Extension** + MethodChannel / plugin | **Native SwiftUI Widget Extension** + Capacitor plugin |
| **Android 14–15 Typed FGS & `onTimeout()`** | Native `Service` | Notifee `asForegroundService` + explicit `foregroundServiceType` in Manifest | `flutter_background_service` / native Kotlin `Service` (prefer native Kotlin for `onTimeout()`!) | Native Kotlin `Service` via Capacitor plugin |
| **Android `CallStyle` / iOS `CallKit`** | Native | `react-native-callkeep` / native module | `flutter_callkit_incoming` / native | Native plugin required |

---

## 2. Playbook A: React Native & Expo

- **Expo Go Warning:** Remote APNs push, `UNNotificationServiceExtension`, Live Activities, and Notifee require an **Expo Development Build (Prebuild / CNG)** — never test production push behavior inside Expo Go.
- **Recommended Split:** Use `@react-native-firebase/messaging` (transport/tokens) + **`@notifee/react-native`** (rich local rendering, channels, `MessagingStyle`, `BigPictureStyle`, foreground services, Android 12+ trampoline-free `pressAction`).
- **Cold-Launch Tap Trap:** Always inspect `notifee.getInitialNotification()` (and `messaging().getInitialNotification()`) on mount alongside foreground `onForegroundEvent` + background `onBackgroundEvent` (registered at root `index.js`, outside React components!).
- **Android 14+ Manifest Hygiene:** Explicitly declare `android:foregroundServiceType` on Notifee's `ForegroundService` via `<service android:name="app.notifee.core.ForegroundService" ... />` or Android 14+ throws `MissingForegroundServiceTypeException`.

---

## 3. Playbook B: Flutter

- **Top-Level Background Entry Point Trap:** `FirebaseMessaging.onBackgroundMessage(_handler)` **MUST** be a top-level or static function annotated with `@pragma('vm:entry-point')` — otherwise AOT tree-shaking deletes it in release builds and background pushes fail silently!
- **Separate Isolate Trap:** The background Dart isolate shares **zero** RAM singletons with the foreground UI isolate; re-initialize `Firebase.initializeApp()`, local storage, and `FlutterLocalNotificationsPlugin` cleanly inside the handler, and keep work strictly under 10 seconds.
- **Cold / Warm / Foreground Tap Wiring:** Wire all three paths explicitly:
  1. `FirebaseMessaging.instance.getInitialMessage()` (Cold start from killed process),
  2. `FirebaseMessaging.onMessageOpenedApp` (Warm start from background),
  3. `FirebaseMessaging.onMessage` (Foreground — render via `flutter_local_notifications` or suppress if user is already viewing the target thread).
- **iOS Foreground Presentation:** Call `setForegroundNotificationPresentationOptions(alert: true, badge: true, sound: true)` (or handle manually inside `onMessage` to support active-thread suppression).

---

## 4. Playbook C: Ionic / Capacitor

- **WebView Lifecycle Constraint:** When the OS kills the WebView in the background, JS listeners in `@capacitor/push-notifications` (`pushNotificationReceived`) will **not** wake up reliably for silent decryption. For E2E encrypted pushes or custom rich processing, implement native `FirebaseMessagingService` (Android) and `UNNotificationServiceExtension` (iOS) in the native projects.
- **Deep-Link Continuity:** Handle `pushNotificationActionPerformed` and `App.addListener('appUrlOpen')` inside a single router queue that waits until auth/hydration finishes before navigating (preventing Cold-Launch race drops).
- **Android 13+ Permission:** Request `PushNotifications.requestPermissions()` contextually (never on boot), and create partitioned Android Notification Channels via `PushNotifications.createChannel(...)` at startup.
