# Mandatory Native Audit, Codebase Grep Heuristics, Verification Gates & Worked Self-Tests

A `/native` audit is an evidence-based inspection of actual source files, manifests, navigation configs, gestures, state ownership, and runtime behavior — NEVER generic UI advice.

---

## 1. Operational 19-Area Native Audit Checklist

Inspect the actual repository across all 19 areas before generating findings:

1. **Navigation:** Per-tab stack isolation, swipe-back / Predictive Back, synthetic deep-link back stacks, zero `replace("Login")` context wipes.
2. **Component Selection:** Proper task-to-container fit (Page vs. Modal Sheet vs. Persistent Sheet vs. Drawer vs. Dialog vs. Action Sheet vs. Popover).
3. **Gestures:** Touch slop, `delaysContentTouches`, 70 pt drag-out cancel, axis lock, touch-to-stop momentum guard, nested scroll handoff, single-open swipe row, zero conflict with OS back edges.
4. **Motion:** Interruptible velocity-preserving springs vs. rigid CSS cubic-bezier, M3 Spatial vs. Effects discipline, zero sheet fade during slide, Reduced Motion cross-dissolve.
5. **Touch Responsiveness:** 0 ms non-scroll tap response, 44 pt / 48 dp invisible hit-slop, exclusive touch locks, zero 300 ms delay, zero chrome text-selection leaks.
6. **Haptics:** Pre-warmed semantic micro-haptics on real thresholds, silent-switch ambient audio, zero coarse buzzes or tap spam.
7. **Forms:** Semantic keyboards, autofill/passkeys, SMS OTP hints, non-punitive blur/submit validation, clear-on-fix, draft persistence.
8. **Keyboard:** Frame-locked avoidance, zero double bottom safe-area gap, interactive scroll-to-dismiss, iOS numeric accessory toolbar, sheet auto-expansion on focus.
9. **Focus:** `Next -> Next -> Submit` chaining, first-error focus + scroll-to-error (auto-expanding collapsed accordions), modal focus trapping, deterministic restoration on close.
10. **Safe Areas:** True edge-to-edge bleed, zero opaque safe-area boxes, Dynamic Island / cutout clearance, Android 16 API 36 compliance (zero opt-out flags).
11. **System UI Integration:** Dynamic status-bar icon luminance, OS Share Sheet, zero-permission / Embedded Photo & Document Pickers, In-App System Browser, iOS 26 Liquid Glass hierarchy (controls only).
12. **Lifecycle & Startup:** Manual splash hold (zero white flash), bundled fonts, privacy snapshot blur (`resignActive`/`FLAG_SECURE`), memory cache purge, process-death restoration (< 1 MB Binder cap), biometric grace period.
13. **Workflow Continuity:** Preservation of scroll anchor, drafts, selections, and pending intents across pickers, payments, permissions, and external browsers.
14. **Authentication Gates:** Shared `AuthSessionEngine`, contextual prompt -> full-screen expansion -> single-use idempotent resume (or renewed confirmation if security-sensitive), ZERO secrets in `PendingContinuation`.
15. **Offline & Real-Time:** Frame-0 cached reads, safe-optimistic vs. server-confirmed boundary, durable outbox + backoff + conflict handling, pull-to-refresh error preservation, scrolled-up chat bottom-pinning guard.
16. **Accessibility:** VoiceOver/TalkBack labels (no role duplication), grouped cards, custom actions for swipe rows, 200% Dynamic Type AX reflow, WCAG AA + Reduce Transparency, hardware keyboard navigation, true RTL mirroring & BiDi isolation.
17. **Platform Differences:** 6-level substitution fidelity (metrics, semantic roles, composition, placement, glyphs, platform-exclusive elements).
18. **Performance & Media:** 120 Hz VRR pacing, list virtualization + `bindId` epoch, off-main-thread display-size image downsampling, bounded video decoder pool (1 active + 1-2 prepared), Audio Focus/Ducking/`BECOMING_NOISY`, bounded blur layers, 16 KB `.so` alignment.
19. **Error & Interruption Handling:** Dirty-form guards, atomic in-flight Back lock, single-flight 401 refresh mutex with account-mismatch guard, graceful permission denial/revocation, cancelled gesture zero-unmount invariant.

---

## 2. Concrete Stack-by-Stack Codebase Grep / Static-Inspection Heuristics

When auditing an existing codebase, hunt systematically for these exact high-signal red flags before reading further:

### A. Swift / iOS Repo Red Flags
- `presentationBackground(.white)` or opaque sheet fills overriding iOS 26 inset Liquid Glass.
- `.glassEffect` applied inside `List` / `LazyVStack` / scrolling content cells (glass-on-glass / thermal cliff).
- `UIImage(data:)` or `UIImage(named:)` decoded synchronously on main thread without downsampling (`CGImageSourceCreateThumbnailAtIndex`).
- `DispatchQueue.main.sync` (deadlock/hitch risk) or blocking I/O in `didFinishLaunchingWithOptions`.
- Missing `.interactiveDismissDisabled` / `isModalInPresentation` on form sheets; missing `ToolbarItemGroup(placement: .keyboard)` when `.numberPad`/`.decimalPad`/`.phonePad` is present.
- Hardcoded `.frame(width: ...)` / `.lineLimit(1)` without `.minimumScaleFactor` or vertical AX reflow on Dynamic Type labels.
- `UIFeedbackGenerator` instantiated and fired without `.prepare()`, or audio played without `AVAudioSession.Category.ambient` / `.duckOthers`.
- Hardcoded `left`/`right` constraints or un-mirrored arrows instead of `leading`/`trailing`.

### B. Kotlin / Android Repo Red Flags
- `override fun onBackPressed()` or `KeyEvent.KEYCODE_BACK` interception (breaks Android 14-16 Predictive Back; replace with `PredictiveBackHandler` / `OnBackPressedCallback`).
- `windowOptOutEdgeToEdgeEnforcement` or `setDecorFitsSystemWindows(window, true)` (disabled on API 36; replace with `enableEdgeToEdge()`).
- `android:screenOrientation="portrait"` or `android:resizeableActivity="false"` on apps targeting API 36 (ignored on `sw600dp+` large screens!).
- Missing `Modifier.imePadding()` or double-applied `Scaffold` `innerPadding` + `systemBarsPadding()`.
- `Toast.makeText(...)` used for Undo/retry actions instead of `SnackbarHost`.
- Storing large `Parcelable` lists or strings inside `Bundle` / `SavedStateHandle` (risks `TransactionTooLargeException` > 1 MB Binder cap).
- Missing `key = { ... }` on `LazyColumn` items, object/lambda allocations in hot scroll paths, or un-pooled `ExoPlayer` created per list item.
- `SharedPreferences` storing raw auth tokens instead of Android Keystore / Encrypted storage.

### C. React Native / Expo Repo Red Flags
- `KeyboardAvoidingView` on Android (causes jump/clipping; replace with `react-native-keyboard-controller`).
- `Animated.timing` / `Animated.spring` missing `useNativeDriver: true`, or interactive pan gestures driven via JS `useState` instead of `react-native-reanimated` worklets + `react-native-gesture-handler`.
- `<Modal>` containing gesture/sheet content WITHOUT its own `<GestureHandlerRootView>` wrapper (breaks gestures on Android!).
- `FlatList` on >50 complex/media rows without `@shopify/flash-list` + `getItemType`; `<Image>` on large remote photos without `expo-image` / caching.
- `navigation.replace('Login')` or `navigation.reset(...)` on unauthenticated action (destroys user context!).
- `AsyncStorage` storing access/refresh tokens (use `expo-secure-store` / Keychain / Keystore!).
- `TouchableOpacity` / `Pressable` on small icons (<44 pt) without `hitSlop`, or identical UI on iOS & Android with zero `Platform.select` / `.ios.tsx`/`.android.tsx` substitution.
- Hardcoded `marginLeft`/`paddingRight` instead of `marginStart`/`paddingEnd` (breaks Arabic RTL).

### D. Flutter Repo Red Flags
- Deprecated `WillPopScope` instead of `PopScope` (breaks Android Predictive Back!).
- Missing `restorationScopeId` on `MaterialApp`/`CupertinoApp` or `Navigator.push` instead of `restorablePush` on stateful flows.
- `BackdropFilter` inside `ListView.builder` / `SliverList` items (GPU thermal cliff!).
- `Image.network` / `Image.file` without `cacheWidth`/`cacheHeight` downsampling.
- Hardcoded `ClampingScrollPhysics()` on iOS or `BouncingScrollPhysics()` on Android instead of platform defaults.
- Hardcoded `EdgeInsets.only(left:, right:)` instead of `EdgeInsetsDirectional.only(start:, end:)`.
- `showDialog` containing scrollable multi-field forms instead of `showCupertinoSheet` / `showModalBottomSheet`.

### E. Ionic / Capacitor / WebView / PWA Repo Red Flags
- `launchAutoHide: true` (or missing `SplashScreen.hide()` handoff -> white boot flash).
- Missing `viewport-fit=cover` in `<meta name="viewport">` or missing `env(safe-area-inset-top/bottom)`.
- `height: 100vh` instead of `100dvh` (breaks under dynamic mobile browser bars).
- `navigator.vibrate(...)` (unsupported on iOS Safari; coarse buzz on Android -> use `@capacitor/haptics`).
- Missing `user-select: none; -webkit-touch-callout: none` on UI chrome or missing `touch-action: manipulation`.
- `window.alert()`, `window.confirm()`, or `window.prompt()` in mobile flows.
- CSS `transition: transform 0.3s ease` / `cubic-bezier` on draggable bottom sheets or swipeable rows.
- `StatusBar.overlaysWebView` / `StatusBar.setBackgroundColor` assumed to work on Android 16 (API 36), or missing `resizeOnFullScreen: true` in `@capacitor/keyboard`.
- Unvirtualized `.map()` rendering >100 rich feed items directly in DOM, or `backdrop-filter: blur(...)` inside scrolling feed cards.

---

## 3. Classification System & Mandatory 7-Field Finding Format

### Severity & Epistemic Status Tags
- **Priority:** `P0` (critical functionality, security, navigation, or data-loss issue), `P1` (major native UX defect or interaction break), `P2` (smaller polish, accessibility refinement, or visual consistency).
- **Status:** `Confirmed Defect` (directly seen in code/config/trace), `Architectural Risk` (will fail under real load, process death, low-RAM devices, or OS updates), `Unverified Recommendation` (inferred where runtime config was not visible).

### Mandatory 7-Field Schema (Required on Every Finding)
```markdown
### [P0/P1/P2] [Confirmed Defect | Architectural Risk | Unverified Recommendation] Short Title
1. **Location & Affected Workflow:** `path/to/file:line` — `<Workflow Name>`
2. **What Currently Happens:** Exact observed code/behavior.
3. **Why It Is Wrong:** Which native contract, user expectation, or OS guarantee it violates.
4. **Expected Platform-Appropriate Behavior:** Specific iOS behavior AND specific Android behavior.
5. **Proposed Implementation:** Concrete stack-native fix grounded in the repo's dependencies.
6. **Priority & Status:** `P0`/`P1`/`P2` · `Confirmed Defect` / `Architectural Risk` / `Unverified Recommendation`
7. **Verification Steps:** Exact manual/automated test commands and pass criteria.
```

Always split the resulting upgrade plan cleanly into **Phase 1: Mandatory Fixes (`P0` + `P1`)** and **Phase 2: Optional Polish (`P2`)**.

---

## 4. Measurable Performance Budgets & Hostile Test Suites

| Metric | Starting Budget (Mid-Tier Reference Device, Release Build) | Measurement Tool |
|---|---|---|
| **Active Gesture Frame Budget** | <= 8.33 ms at 120 Hz (<= 16.67 ms at 60 Hz); step down when static | Xcode Instruments (*Animation Hitches*) / Android Perfetto |
| **Motion-to-Photon Latency** | < 25 ms from finger contact to pixel movement | 240 fps slow-motion camera (< 6 frames) |
| **Touch-to-Visual Response (Non-Scroll)** | < 16 ms (frame 0-1) | 240 fps video + UI trace |
| **Haptic-Visual Skew** | < 10 ms via `prepare()` on pointer down | Instruments / tactile check |
| **Keyboard-to-Composer Skew** | 0 frames gap or overlap across full IME curve | 240 fps slow-motion scrub |
| **Cold Start to Usable Cached Frame** | < 400-600 ms (warm < 150 ms); 0 white flash frames | MetricKit / Android Vitals / `adb shell am start -W` |
| **60s Continuous Scroll Jank Rate** | < 0.5% janky frames; 0 consecutive frames > 2x VSync | `MXAnimationMetric` (< 5 ms/s) / `JankStats` |
| **Visible-Screen Image Decode Memory** | < 1.5x framebuffer budget (strict display downsampling) | Instruments Allocations / Android Memory Profiler |
| **30-Day PR Merge Tripwire** | Block merge if jank > 1% or IME skew > 1 frame on 4 GB Android + 60 Hz iPhone | CI Macrobenchmark + PR device checklist |

### Four Hostile Verification Suites
1. **Chaos Gesture Suite:** Two-finger simultaneous taps; 45% aborted edge-swipe re-grabbed mid-spring; mid-fling tap (touch-to-stop must consume tap); 80 pt button drag-out cancel; mid-flight sheet catch & reverse; swipe Row B while Row A is open (Row A must auto-close).
2. **Process-Death & Offline Suite:** Background app + `adb shell am kill <pkg>` (or Android "Don't keep activities" / Xcode terminate) -> relaunch verifies exact route, scroll anchor, and draft in <500 ms with 0 white flash. Airplane Mode -> optimistic safe write + pull-to-refresh error keeps populated list intact -> reconnect drains outbox idempotently.
3. **Keyboard, Media & Focus Suite:** Full `Next -> Next -> Submit` chain + iOS numeric accessory bar + invalid submit scroll-to-error + interactive keyboard dismiss + rotation mid-typing. Play Spotify in background -> open app feed with muted video & tap UI controls -> Spotify must NEVER pause! Unplug headphones during intentional audio -> playback must pause immediately.
4. **RTL & Accessibility Torture Suite:** Switch to Arabic RTL (mirrored back arrow + right-edge swipe-back + un-mirrored play/clock icons + clean diacritics), 200% AX font scale (stacked vertical reflow, zero clipping), VoiceOver/TalkBack full pass (grouped cards, custom swipe actions, modal focus trap/restore), Dark Mode + Reduce Motion + Reduce Transparency + Silent Switch.

---

## 5. Worked Acceptance Self-Tests (Scenarios A-F)

### Scenario A: Unauthenticated Action -> Contextual Auth -> Full-Screen Login -> Seamless Resume
- **References:** `workflow-continuity-and-auth-gates.md` (Sections 1, 2.1-2.5), `component-engineering-catalogue.md` (Section 2), `forms-keyboard-and-focus.md`.
- **Execution:** User on `ArticleDetail` (scrolled to comment #14, draft `"Great analysis..."`) taps **Post Comment**. `AuthGateCoordinator` saves draft under `draftKey` and writes a zero-secret `PendingContinuation` (`continuationId`, `idempotencyKey`, `originRoute`, `scrollAnchorId`, `requiresRenewedConfirmation = false`, 15-min TTL) while keeping `ArticleDetail` mounted underneath. Presents `ContextualAuthSheet` explaining `"Sign in to publish your comment — your draft is saved"` with Passkey/Apple/Google + `"Continue with Email"`. Tapping email expands into `FullScreenAuthFlow` sharing `AuthSessionEngine`. On success, both auth overlays unwind in one step back to `ArticleDetail` (never Home), `PendingContinuation` flips `PENDING -> EXECUTING -> CONSUMED` atomically, submits once with `Idempotency-Key`, clears draft on 200 ACK, and fires `.success` haptic. Security-sensitive actions (`CHECKOUT_PAY`) or account switches trigger renewed confirmation instead of silent execution.

### Scenario B: Scrollable Form Inside Modal Bottom Sheet + Keyboard + Invalid Submit + Correction + Dismiss
- **References:** `component-engineering-catalogue.md` (Section 2.2-2.5), `forms-keyboard-and-focus.md` (Sections 2-5), `gestures-motion-haptics-feedback.md` (Sections 1.2, 3).
- **Execution:** Sheet opens at `.medium`; focusing Email auto-expands detent to `.large`, applies `imePadding` (consuming bottom safe-area inset so zero 34 pt dead gap appears), and pins `Save` CTA above IME. `Next` chains Email -> Phone (with iOS `Prev/Next/Done` accessory bar) -> Bio, scrolling each field into upper-middle view. Downward scroll inside form hands off seamlessly to sheet drag ONLY at `scrollOffset == 0`. Invalid submit fires `.error`/`REJECT` haptic, auto-expands any collapsed error section, scrolls first invalid field + inline caption clearly above keyboard, moves focus, and announces error via AT. First valid keystroke clears inline error. Swiping down or pressing Back while dirty closes IME FIRST, then hits Dirty-Form Guard (`isModalInPresentation` / `confirmValueChange`), rubber-bands back, and asks `"Discard Changes / Keep Editing"`. After valid Save, sheet dismisses and restores focus to trigger button.

### Scenario C: Open Drawer -> Navigate to Full-Screen Destination -> Press Back -> Preserve Context
- **References:** `component-engineering-catalogue.md` (Sections 3, 5), `principles-and-platform-conventions.md` (Sections 2.2, 3), `accessibility-and-device-integration.md` (Section 1).
- **Execution:** Uses `ModalNavigationDrawer` on Android compact screens (or `PermanentNavigationDrawer`/`NavigationSplitView` on `sw600dp+`; Bottom Tabs + Sheets on compact iPhone). Opening drawer traps assistive focus without unmounting or resetting the underlying screen. Selecting `"Billing Settings"` closes the drawer cleanly and pushes `"Billing Settings"` on top of the active stack. Pressing Android Predictive Back (or iOS leading edge-swipe) previews the untouched originating screen (NOT reopening the drawer!), pops `"Billing Settings"`, and restores exact scroll anchor and form state. Pressing Back while the drawer itself is open closes ONLY the drawer and returns focus to the top-start menu icon.

### Scenario D: Start Operation -> Lose Connectivity -> Background -> Process Kill -> Return
- **References:** `lifecycle-offline-and-resilience.md` (Sections 1-4), `startup-lists-media-and-realtime.md` (Section 1), `workflow-continuity-and-auth-gates.md` (Section 1).
- **Execution:** Safe-optimistic mutation updates SQLite immediately with `"Queued offline"` badge + durable Outbox entry `{ opId, idempotencyKey, payloadJson, baseVersion }`; server-confirmed financial write persists `paymentIntentId` + `idempotencyKey` without faking success. On background, app flushes lightweight restoration IDs (< 1 MB Binder cap), pauses timers/animations, applies privacy blur, and delegates large uploads to `URLSession.background`/`WorkManager`. On cold relaunch after kill, holds OS splash until restored route + cached frame 1 paints (< 500 ms, 0 white flash), shows calm non-blocking offline banner, and upon reconnect debounces 1-2s, drains outbox idempotently (or polls `paymentIntentId` status before offering retry), and updates UI without jumping scroll.

### Scenario E: Same Feature on iOS and Android (Shared vs. 6-Level Substituted)
- **References:** `principles-and-platform-conventions.md` (Sections 3, 4).
- **Execution (Orders List + Create + Filter + Delete):** Preserves user intent, domain validation, brand palette, offline resilience, workflow continuity, and semantic accessibility structure across both OSes. Resolves per OS across all 6 levels: (1) Metrics (44 pt + `0.333 pt` inset hairlines + G2 `ConcentricRectangle` vs. 48 dp + M3 shapes + `1 dp` dividers), (2) Semantic Roles (iOS 26 Liquid Glass floating chrome + press opacity dimming vs. M3 tonal surfaces + origin-aware ripple), (3) Composition (grouped cards + stacked labels + iOS Alert Cancel-left/Delete-right vs. M3 Outlined floating-label fields + trailing-button M3 Dialog), (4) Placement (top-trailing `+` toolbar button + iOS Action Sheet vs. bottom-end M3 FAB + Android Modal Bottom Sheet + Snackbar above BottomNav & FAB), (5) Glyphs (SF Symbols vs. Material Symbols), and (6) Platform-Exclusive Elements (disclosure chevrons `>`, status-bar scroll-to-top, leading-edge swipe-back vs. Predictive Back 90% scale preview, M3 segmented checkmarks, Embedded Photo Picker, Dynamic Color).

### Scenario F: Gesture Performed While Another Scrollable Component Is Active (Arbitration & Cancellation)
- **References:** `gestures-motion-haptics-feedback.md` (Sections 1.1-1.3, 2.1-2.2), `component-engineering-catalogue.md` (Section 2.2), `essential-components-specs.md` (Components 12, 15).
- **Execution (Carousel + Swipe Rows inside Vertical Feed inside Modal Sheet):** Single Window Gesture Arbiter calls `haptics.prepare()` on `POINTER_DOWN` and enters `PENDING_DISAMBIGUATION`. If feed is flinging (`|v| > v_stop`), Touch-to-Stop Guard halts scroll and consumes tap. Touches inside outer 24-32 pt edges yield immediately to OS Back. Past touch slop (`8-10 pt/dp`), locks strictly to X (`|dx| > |dy| * 1.15` -> carousel/row swipe, enforcing single-open-row invariant and cancelling vertical scroll) OR Y (vertical scroll, cancelling carousel/row swipe). On vertical drag inside modal sheet: UP expands sheet `.medium -> .large` before scrolling inner feed; DOWN scrolls feed to `offset == 0` then hands remaining delta + velocity (`HANDOFF_PARENT_DRAG`) seamlessly to sheet drag without lifting thumb. Catching the spring mid-flight interrupts at live transform (0 px jump); `OS_CANCEL` rolls back cleanly with zero route unmount or side effects.
