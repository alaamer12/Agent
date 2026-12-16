# Framework-Specific Native Engineering Playbooks

Not all mobile stacks offer equal native capabilities. Pretending a WebView behaves like UIKit — or writing custom JS scroll engines on React Native when native primitives already exist — produces slow, fragile apps.

**Mandatory Dependency Inspection Rule:** Before recommending or installing ANY package in any stack, inspect the existing repository (`Package.swift`, `Podfile`, `build.gradle.kts`, `libs.versions.toml`, `package.json`, `pubspec.yaml`, `capacitor.config.*`) to verify current versions, architecture flags (RN New Arch, Compose BOM, Flutter Impeller, Capacitor version), maintenance health, and whether a built-in OS or already-installed library already solves the problem.

---

## 1. Honest Cross-Stack Capability Matrix

| Capability | Swift / SwiftUI / UIKit | Kotlin / Compose / Views | React Native (New Arch) | Flutter (Impeller) | Ionic / Capacitor / WebView | Mobile Web / PWA |
|---|---|---|---|---|---|---|
| **120 Hz Motion & VRR** | Direct OS compositor | Direct OS compositor | High (UI-thread Reanimated + Worklets) | Very High (Impeller precompiled Metal/Vulkan) | Medium (DOM limits; iOS WKWebView often 60 Hz clamped) | Medium (browser-governed) |
| **Native Nav & Back Gestures** | Built-in (`NavigationStack`) | Built-in (`NavHost` + Predictive Back) | Native via `react-native-screens` | Emulated (`CupertinoPageRoute` + `PredictiveBackPageTransitionsBuilder`) | Emulated in JS (edge-swipe fights WKWebView/browser) | Browser history + custom transitions |
| **Text Input, Caret & Autofill** | 100% OS-native | 100% OS-native | 100% OS-native views | Engine-bridged (`PlatformTextInput`; subtle IME drift) | Web `<input>` inside WebView | Browser `<input>` |
| **Platform Idiom Fidelity** | 100% iOS (incl. iOS 26 Liquid Glass) | 100% Android (incl. M3 Expressive) | High (real native views + per-OS composition) | Medium-High (emulated; lags annual OS chrome shifts) | Low-Medium unless Ionic adaptive modes + native plugins | Low (respects browser chrome) |
| **Offline & Backgrounding** | Full (`BGTaskScheduler`, `URLSession.background`) | Full (`WorkManager`, Foreground Services) | Good (via native modules / Expo tasks) | Good (via native plugins) | Limited inside WebView (needs native Capacitor plugins) | Service Worker + IndexedDB (strict iOS Safari caps) |

---

## 2. Playbook 1: iOS (Swift / SwiftUI / UIKit)

- **Native Components & Nav:** SwiftUI (`NavigationStack`, `NavigationSplitView`, `.sheet` + `.presentationDetents`, `.confirmationDialog`, `.searchable`, `PhotosPicker`, `ShareLink`, `Menu`, `DatePicker`, `Toggle`), per-tab `NavigationPath`, `.navigationTransition(.zoom(sourceID:in:))`, `.interactiveDismissDisabled(isDirty)`.
- **Gestures, Motion & Haptics:** `.spring(duration:bounce:)` / `UIViewPropertyAnimator` + `UISpringTimingParameters(dampingRatio:initialVelocity:)`; `UIGestureRecognizerDelegate` for nested arbitration; `.sensoryFeedback(...)` / `UIFeedbackGenerator` with `.prepare()` on pointer down.
- **Safe Areas, Keyboard & iOS 26 Liquid Glass:** `.safeAreaInset(edge:)`, `UIKeyboardLayoutGuide`, `.scrollDismissesKeyboard(.interactively)`, `ToolbarItemGroup(placement: .keyboard)` for numeric Done/Next; apply `.glassEffect()` inside `GlassEffectContainer` ONLY to floating navigation/control layers (never scrolling content); remove opaque `.presentationBackground(Color.white)` overrides on sheets so iOS 26 inset Liquid Glass renders naturally; use `ConcentricRectangle` and `.tabBarMinimizeBehavior(.onScrollDown)`.
- **System Integration & When UIKit Interop Is Justified:** `ASWebAuthenticationSession`, StoreKit 2, SwiftData/GRDB, `NSUserActivity`/`@SceneStorage`, App Groups for Widgets/Live Activities. Drop to UIKit (`UIViewControllerRepresentable`) for ultra-dense `UICollectionView` compositional layouts, custom interactive `UIPercentDrivenInteractiveTransition`, or rich `UITextView` editors.

---

## 3. Playbook 2: Android (Kotlin / Jetpack Compose / Android Views)

- **Native Components & Nav:** M3 Compose (`Scaffold`, `TopAppBar`/`LargeTopAppBar`, `NavigationBar`, `NavigationRail`, `ModalNavigationDrawer`, `PermanentNavigationDrawer`, `ModalBottomSheet`, `BottomSheetScaffold`, `AlertDialog`, `DatePicker`, `SearchBar`, `SwipeToDismissBox`, `PullToRefreshBox`, `SnackbarHost`); Navigation Compose (`saveState = true`, `restoreState = true`); progress-driven `PredictiveBackHandler` / `OnBackPressedCallback` (NEVER deprecated `onBackPressed()`).
- **Gestures, Motion & Haptics:** `NestedScrollConnection`, `AnchoredDraggableState`, `Animatable.animateTo(target, initialVelocity, spring(...))`, M3 Expressive `MaterialTheme.motionScheme` (Spatial vs. Effects springs with restraint on high-frequency utility flows), `SharedTransitionLayout`, `HapticFeedbackConstants` (`CONFIRM`, `REJECT`, `CLOCK_TICK`, `GESTURE_START`, `TOGGLE_ON/OFF`).
- **Safe Areas, Keyboard & Android 16 Compliance:** Call `enableEdgeToEdge()` (mandatory on API 35/36; opt-out disabled on API 36), avoid double-applying `Scaffold` insets, use `Modifier.imePadding()` + `Modifier.imeNestedScroll()` / `WindowInsetsAnimationCompat`, and `ProtectionLayout` for scrims.
- **System Integration & Limits:** `SavedStateHandle` (< 1 MB Binder cap!) + Room/DataStore, `WorkManager`, `PickVisualMedia` / Android 16 Embedded Photo Picker, `BiometricPrompt`, Credential Manager (Passkeys), Chrome Custom Tabs, `WindowSizeClass` + `FoldingFeature` for `sw600dp+`, and 16 KB `.so` page alignment.

---

## 4. Playbook 3: React Native (New Architecture / Expo)

- **Runtime Baseline:** New Architecture (Fabric + TurboModules + JSI + synchronous `useLayoutEffect`). Ban JS-thread `Animated` loops for interactive drags.
- **Native Nav, Sheets & Lists:** `@react-navigation/native-stack` / `expo-router` backed by `react-native-screens` (true `UINavigationController`, Large Titles, native `formSheet` detents, Android Predictive Back); `@gorhom/bottom-sheet` (`BottomSheetScrollView`/`BottomSheetTextInput`); `@shopify/flash-list` (with `getItemType`); `expo-image` with display-size caching.
- **Gestures, Motion, Keyboard & Haptics:** `react-native-gesture-handler` + `react-native-reanimated` (100% UI-thread worklets — remember to wrap BOTH app root AND every `<Modal>` body in `<GestureHandlerRootView>`!); `react-native-keyboard-controller` (`KeyboardProvider`, `KeyboardStickyView`, `KeyboardAwareScrollView`); `react-native-safe-area-context`; `expo-haptics`.
- **Platform Substitution & Native Modules:** `.ios.tsx`/`.android.tsx` + `Platform.select` (`StyleSheet.hairlineWidth`, `expo-symbols`, `ActionSheetIOS` vs. Android Bottom Sheet, `android_ripple` vs. press opacity). Write an Expo Module / TurboModule for Live Activities, Widgets, or native background transfers.

---

## 5. Playbook 4: Flutter (Impeller)

- **Rendering & Adaptation:** Impeller is default on iOS and Android API 29+ (zero first-run shader jank). Keep `BackdropFilter` bounded and NEVER inside `ListView.builder` rows. Remember Flutter draws its own canvas and does NOT automatically pick up annual OS chrome shifts (like iOS 26 Liquid Glass) unless explicitly adapted.
- **Native-Like Primitives & Nav:** Use `.adaptive` constructors (`Switch.adaptive`, `AlertDialog.adaptive`), `showCupertinoSheet` on iOS vs. `showModalBottomSheet` on Android, `BouncingScrollPhysics` (iOS) vs. `ClampingScrollPhysics` + `StretchingOverscrollIndicator` (Android 12+), `CupertinoPageRoute` (iOS edge-swipe back), `PredictiveBackPageTransitionsBuilder` (Android default), and `PopScope` (never deprecated `WillPopScope`).
- **State Restoration, Forms & Plugins:** Set `restorationScopeId` + `restorationId` + `RestorationMixin` + `restorablePush` (respecting 1 MB Binder cap!), `SpringSimulation` + `AnimationController.animateWith(...)`, `AutofillGroup` + `AutofillHints`, `cacheWidth`/`cacheHeight` on `Image`, and native platform plugins for Photo Picker, Share, Passkeys, `ASWebAuthenticationSession`/Custom Tabs, Widgets, and `WorkManager`.

---

## 6. Playbook 5: Ionic / Capacitor / WebView

- **Adaptive UI & Mandatory Hygiene:** Use Ionic adaptive `mode` (`ios`/`md`) or explicit `data-platform` token/placement substitution. Enforce `user-select: none; -webkit-touch-callout: none` on chrome, `touch-action: manipulation; -webkit-tap-highlight-color: transparent`, `overscroll-behavior: none` on `html, body` with `overscroll-behavior: contain` inside scroll viewports, and manual splash hide (`launchAutoHide: false` -> `SplashScreen.hide()` after frame 1 cached UI).
- **Safe Areas, Keyboard & Native Plugins:** `viewport-fit=cover` + `env(safe-area-inset-*)`; on Android 16 (API 36), `StatusBar.overlaysWebView` and `StatusBar.setBackgroundColor` no longer apply — draw edge-to-edge chrome and control bar icons via `StatusBar.setStyle`. Install `@capacitor/keyboard` (`resizeOnFullScreen: true` on Android), `@capacitor/haptics` (NEVER `navigator.vibrate`), `@capacitor/share`, `@capacitor/browser` (`SFSafariViewController`/Custom Tabs), `@capacitor-community/sqlite`, and native biometric/picker plugins.
- **Hard Limitations:** `WKWebView` may cap rAF at 60 Hz; offload heavy JSON/sorting to Web Workers, virtualize >50-row lists, avoid `backdrop-filter` in scrolling feeds, and coordinate custom back gestures with `WKWebView.allowsBackForwardNavigationGestures` and Android `App.addListener('backButton')`.

---

## 7. Playbook 6: Mobile Web and PWA

- **Respect Browser Boundaries:** Use `100dvh` (never `100vh`), `viewport-fit=cover` + `env(safe-area-inset-*)` in `display: standalone`, `window.visualViewport` for sticky composer avoidance, `overscroll-behavior-y: contain` inside overlays, `scroll-snap-type: x mandatory` + `touch-action: pan-y` on carousels, and never hijack browser edge-swipe Back/Forward.
- **Native-Grade Web APIs:** GPU-composited `transform`/`opacity` only, `<dialog>` / Popover API with focus trapping, View Transitions API with `prefers-reduced-motion` fallback, Web Share API (`navigator.share`), WebAuthn Passkeys, `autocomplete="one-time-code"`, `enterkeyhint`, and Service Worker + IndexedDB for offline drafts/outbox.
- **Honest Limits:** iOS Safari does NOT support `navigator.vibrate`, restricts Service Worker background lifetime, and lacks OS sheet scaling — do not fake broken haptics or fight Safari chrome.
