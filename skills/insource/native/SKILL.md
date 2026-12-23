---
name: native
last_updated_at: 2026/12/17
description: Design, architect, implement, audit, and verify genuinely native-feeling mobile experiences across iOS and Android (Swift/SwiftUI/UIKit, Kotlin/Jetpack Compose/Views, React Native, Flutter, Ionic/Capacitor/WebView, and mobile web/PWA). Use whenever building, refactoring, or auditing mobile interactions, cross-platform iOS/Android adaptations, bottom sheets, drawers, dialogs, navigation stacks, contextual authentication gates and workflow resumption, gestures, springs, haptics, mobile forms, keyboard choreography, safe areas, startup/splash handoff, lists, media/audio focus, offline resilience, lifecycle restoration, accessibility, or running a /native audit.
specialized: none
state: stable
argument-hint: "[audit|design|build|review] [mobile surface or flow]"

---

# Native

Build mobile applications that feel forged for the host device rather than adapted from a desktop or web mindset.

Every touch must produce an immediate, proportionate response. Every transition must communicate spatial hierarchy. Every gesture must remain interruptible and cancellable. Every interrupted workflow (authentication, permissions, checkout, media pickers, connectivity loss, backgrounding, or OS process death) must preserve user intent and resume cleanly.

## When to Use

- Designing or implementing mobile screens, navigation flows, bottom sheets, drawers, dialogs, pickers, lists, media players, or forms on iOS or Android.
- Fixing a mobile or hybrid application that feels webby, rigid, disconnected, or uncanny.
- Adapting a shared product design between iOS and Android without forcing identical platform mechanics.
- Engineering workflow continuity, especially contextual authentication gates that expand to full-screen login and resume the exact original action.
- Solving gesture conflicts, nested scrolling inside sheets or drawers, keyboard avoidance, focus chaining, safe areas, splash handoff, or edge-to-edge layouts.
- Designing offline resilience, optimistic updates, lifecycle restoration, biometrics/privacy shields, or mobile accessibility (VoiceOver, TalkBack, Dynamic Type, Reduced Motion, RTL).
- Running a code-grounded `/native` audit with static inspection heuristics, prioritized findings, and verification gates.

## Engineering Philosophy: What Native Experience Actually Means

Native experience is NOT rounded cards, blur effects, copying platform colors, adding arbitrary animations, placing a bottom bar, swapping HTML buttons for native buttons, making a layout responsive, or installing a UI kit.

True native experience emerges from seven coupled engineering dimensions:

1. **Interaction authenticity:** Every control obeys its platform interaction contract (press feedback timing, drag-out cancellation, focus semantics, dismissal rules).
2. **Physical responsiveness:** Surfaces respond continuously to touch, velocity, momentum, interruption, and release rather than playing rigid timed animations.
3. **Workflow continuity:** The app never forgets where the user was or what they entered when auth, permissions, modals, external browsers, or OS interruptions occur.
4. **Platform identity:** iOS and Android have distinct navigation models, sheet/drawer conventions, control placements, and system surfaces. Preserve user intent, not identical chrome.
5. **Perceived performance:** Hold OS splash until frame 1 cached UI paints, acknowledge touches on frame 0, avoid blocking full-screen spinners, and use optimistic updates only where safe.
6. **Lifecycle awareness:** Treat backgrounding, interruption, process termination, state restoration, deep links, audio focus changes, and network loss as normal execution paths.
7. **Accessibility by architecture:** Build semantic roles, focus order, touch targets, Dynamic Type reflow, contrast, RTL mirroring, and Reduced Motion into components from day one.

## Core Ownership Rule

A single **Window-Level Interaction and Lifecycle Coordinator** owns touch arbitration, gesture handoff, safe-area and keyboard insets, navigation transition intent, and lifecycle restoration. Frame-by-frame physics runs on the OS compositor or UI render thread. Leaf UI components and asynchronous network callbacks never unilaterally hijack gestures, unmount active interactive transitions, or overwrite navigation state.

## Progressive-Loading Reference Map

Load only the references needed for the current task. Never dump all references into context for a focused change.

- `references/principles-and-platform-conventions.md` - Operationalized 7 dimensions, 2026 iOS 26 Liquid Glass and Android 16 / Material 3 Expressive baselines, and the **6-Level Cross-Platform Substitution System** (Metrics, Semantic Roles, Composition, Placement, Glyphs, Platform-Exclusive Elements) with decision tables and framework mappings.
- `references/component-engineering-catalogue.md` - **Master Component Selection Matrix**, decision tree, and deep specs with stack code for **Bottom Sheets** (18 sub-topics), **Drawers** (13 sub-topics), **Dialogs and Action Sheets**, and **Navigation and Screen Components**.
- `references/essential-components-specs.md` - Deep 12-question specifications for **24 Essential Mobile Components** (popovers, context menus, dropdowns, snackbars, banners, FABs, pickers, date/time, search, swipe actions, pull-to-refresh, accordions, segmented controls, carousels, share sheets, file pickers, camera/photos, permissions, notifications, empty states, skeletons, progress, forms, switches).
- `references/workflow-continuity-and-auth-gates.md` - 4-layer state taxonomy, the fully worked **Contextual Auth -> Full-Screen Login -> Seamless Resume** architecture (shared auth core, zero-secret continuation object, idempotency, concrete SwiftUI/Compose/React Native/Flutter code, all 9 edge cases), and continuity patterns for 12 mobile workflows.
- `references/gestures-motion-haptics-feedback.md` - All 10 mobile gesture contracts, Unified Gesture Arbitration State Machine, nested gesture resolution, spring vs. timing physics, exact scroll/overscroll math, Intent vs. Actual transition state machine, concrete cross-stack gesture/spring code, semantic haptics (and when NOT to use them), and feedback sync.
- `references/forms-keyboard-and-focus.md` - Semantic keyboards, autofill/passkeys, Return-key `Next -> Submit` focus chaining, iOS numeric Input Accessory Toolbars, non-punitive inline validation, first-error focus/scroll, keyboard choreography inside full screens/sheets/drawers/dialogs, and concrete stack code.
- `references/startup-lists-media-and-realtime.md` - Cold/warm/hot launch & manual splash handoff, bundled fonts (zero FOUT/FOIT), post-first-paint SDK deferral, bidirectional/paginated lists & scroll anchoring, multi-select lists, real-time streaming bottom-pinning, image decode downsampling & BlurHash/ThumbHash, inline feed video decoder pools, Audio Focus/Ducking/PiP, and thermal/Low Power Mode discipline.
- `references/lifecycle-offline-and-resilience.md` - Safe Optimistic vs. Conditional vs. Server-Confirmed matrix, screen state machine (including pull-to-refresh error preservation), cached reads, durable offline outbox & conflict resolution, OS lifecycle matrix, Android 1 MB Binder restoration discipline, chunked background uploads, single-flight 401 refresh, biometric lock grace periods, and In-App Review timing.
- `references/accessibility-and-device-integration.md` - VoiceOver/TalkBack architecture (labels, grouping, custom actions, modal focus trapping, polite announcements, AT snackbar timeout), 44 pt / 48 dp hit targets, Dynamic Type 200% AX reflow, Reduced Motion/Transparency, hardware keyboards, Android 16 `sw600dp+` foldables & hinges, edge-to-edge safe areas, Dark Mode depth, true RTL mirroring & BiDi isolation, contextual permissions, and zero-permission/Embedded Photo Pickers.
- `references/framework-playbooks.md` - Honest cross-stack capability matrix and implementation playbooks for Swift/SwiftUI/UIKit, Kotlin/Compose/Views, React Native (New Arch), Flutter (Impeller), Ionic/Capacitor/WebView, and Mobile Web/PWA, including dependency-inspection rules and real limitations.
- `references/audit-and-verification.md` - Operational 19-area `/native` audit, concrete **stack-by-stack codebase grep red-flag heuristics**, `P0`/`P1`/`P2` + epistemic status tags, 7-field finding schema, performance budgets, hostile chaos/process-death/RTL suites, and 6 worked acceptance scenarios (A-F).

## Mandatory 10-Step Native Decision Workflow

Execute these steps whenever designing, implementing, or upgrading any mobile feature:

1. **Identify user objective and interruption context:** What task is the user completing, and what live state already exists on screen?
2. **Inspect the actual repository stack first:** Read lockfiles, manifests, `Info.plist`, `build.gradle.kts`, `package.json`, `pubspec.yaml`, or `capacitor.config.*`. Never invent APIs or add packages without verifying existing dependencies, compatibility, and maintenance.
3. **Locate the screen in the navigation hierarchy:** Classify as top-level destination, hierarchical child, peer tab, contextual overlay, or full-screen modal flow.
4. **Select the right container via the decision matrix:** Choose among Full Page, Modal Bottom Sheet, Persistent Bottom Sheet, Drawer, Dialog, Action Sheet, or Popover based on task complexity, modality, and keyboard need (`references/component-engineering-catalogue.md`).
5. **Apply the 6-Level Cross-Platform Substitution System:** Keep user intent, domain rules, and brand tokens shared; resolve metrics, semantic roles, composition, placement, glyphs, and platform-exclusive elements per OS (`references/principles-and-platform-conventions.md`).
6. **Design state and workflow continuity before UI polish:** Partition transient UI, navigation, persistent app, and resumable workflow state. Design continuation contracts before implementing gated flows (`references/workflow-continuity-and-auth-gates.md`).
7. **Specify physical feel and gesture arbitration:** Define touch latency, nested scroll/drag handoff, spring vs. timing motion, reduced-motion fallback, and purposeful haptics (`references/gestures-motion-haptics-feedback.md`).
8. **Verify keyboard, focus, startup, and media discipline:** Guarantee active inputs and primary actions stay visible above the IME across full screens, sheets, and drawers; guard cold start, scroll anchoring, image downsampling, and audio focus (`references/forms-keyboard-and-focus.md` and `references/startup-lists-media-and-realtime.md`).
9. **Harden lifecycle, offline resilience, and accessibility:** Separate safe optimistic mutations from server-confirmed writes, stay under OS restoration limits, and bake VoiceOver/TalkBack, Dynamic Type, contrast, and RTL into base components (`references/lifecycle-offline-and-resilience.md` and `references/accessibility-and-device-integration.md`).
10. **Verify against budgets and hostile scenarios:** Validate frame pacing, back/cancel behavior, gesture conflicts, keyboard resize, process death, offline recovery, and RTL/200% text scale (`references/audit-and-verification.md`).

## Quick Decision Rules (Always Active)

- **Bottom sheet vs. full screen:** Use a bottom sheet for quick, contextual, single-focus tasks that benefit from seeing the parent underneath. Upgrade to a full screen for multi-step flows, >4-5 keyboard form fields, deep navigation, or standalone deep-link destinations.
- **Drawer vs. tabs or sheet:** Use a navigation drawer only for 5+ top-level areas or `sw600dp+` tablet side rails, primarily on Android. On compact iPhone, prefer bottom tab bars + sheets to avoid colliding with leading-edge swipe-back.
- **Dialog vs. action sheet vs. sheet:** Restrict dialogs to brief, high-consequence interruptions (1-2 short actions, max 1 short field). Use native Action Sheets on iOS and Modal Bottom Sheets on Android for contextual option lists.
- **Contextual auth gate rule:** Never replace the active route with a generic login page and dump users on Home afterward. Show a contextual auth sheet/drawer over the live screen, expand into a shared full-screen auth flow on demand, unwind cleanly on success, restore original context, and execute once idempotently (or require renewed confirmation if security-sensitive). Never store passwords or tokens inside a continuation object.
- **Dismissal prevention rule:** Block swipe/backdrop/Back dismissal during irreversible in-flight mutations or when unsaved form edits exist (rubber-band back + "Discard / Keep Editing").
- **Back behavior hierarchy:** System Back closes the highest transient layer first (keyboard -> selection mode -> popover/menu -> dialog/sheet -> drawer -> nested stack -> tab root -> app exit), never skipping layers or stranding focus.
- **Optimistic update boundary:** Use frame-0 optimistic updates for reversible, user-scoped writes (like, bookmark, read state, archive, draft). Require explicit server confirmation for payments, inventory locks, security changes, and irreversible deletes.
- **Platform baseline (2026):** On iOS 26+, restrict Liquid Glass to floating navigation/control layers (never scrolling content or glass-on-glass) and let native sheets use automatic inset glass. On Android 16 (API 36), render true edge-to-edge (no opt-out), implement progress-driven Predictive Back via AndroidX, and support resizable `sw600dp+` layouts.

## Audit Mode Summary

When running a `/native` audit, inspect real source files using the stack grep heuristics in `references/audit-and-verification.md`. Report every issue with all 7 required fields: (1) exact location & workflow, (2) current behavior, (3) why it violates native contracts, (4) expected iOS & Android behavior, (5) stack-native implementation, (6) priority (`P0`/`P1`/`P2`) + epistemic status (`Confirmed Defect`, `Architectural Risk`, or `Unverified Recommendation`), and (7) concrete verification steps. Always separate mandatory `P0`/`P1` fixes from optional `P2` polish.

## Common Pitfalls to Reject Immediately

- Forcing identical iOS and Android chrome, button ordering, or navigation transitions across both platforms.
- Building two disconnected login flows instead of one shared authentication core with contextual and full-screen presentations.
- Driving interactive drags or sheets with fixed CSS cubic-bezier curves instead of interruptible velocity-preserving springs.
- Unmounting a route on gesture start instead of transition commit (losing state when a swipe-back is cancelled).
- Relying on legacy `onBackPressed()` on Android 14-16+ or attempting to opt out of edge-to-edge enforcement.
- Replacing an already-populated feed with a full-screen error view when a pull-to-refresh fails offline.
- Yanking a scrolled-up chat or live feed to the bottom when a new streaming message arrives instead of showing a "New messages" pill.
- Auto-playing inline feed video with exclusive audio focus that kills the user's background music/podcast.
- Storing raw tokens in `AsyncStorage`/`SharedPreferences` or large objects in Android `Bundle`/`SavedStateHandle` (>1 MB Binder crash).
- Testing only a 10-item happy path on a flagship phone while ignoring 500-item feeds, 4 GB Android devices, process death, offline drops, Arabic RTL, and 200% font scale.
