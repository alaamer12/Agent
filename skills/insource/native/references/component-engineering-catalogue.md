# Mobile Component Engineering Catalogue: Containers, Sheets, Drawers, Dialogs & Navigation

Selecting the right container is half of native feel. Putting a multi-step form inside a dialog, a quick filter inside a full screen, or a deep navigation hierarchy inside a bottom sheet breaks platform mental models immediately. For the 24 supporting mobile components (popovers, search, swipe actions, pickers, notifications, etc.), load `references/essential-components-specs.md`.

---

## 1. Master Component Selection Decision Matrix

Use this matrix BEFORE writing any screen or overlay code:

| Component | Primary User Task | Modality & Parent Visibility | Expected Duration / Complexity | Keyboard Tolerance | Primary Gesture | Preferred Platform Fit | Do NOT Use When |
|---|---|---|---|---|---|---|---|
| **Full-Screen Destination (Push)** | Deep reading, multi-step workflow, complex form, independent navigable content | Non-modal stack child; replaces viewport | Medium to long; may push deeper children | **Excellent** (full viewport + native IME scroll) | iOS leading edge-swipe back; Android Predictive Back | Both iOS & Android | Quick 1-tap toggle, filter, or confirmation where losing parent context hurts |
| **Full-Screen Modal Route** | Focused self-contained creation, full-screen auth, checkout, media editor | Modal; blocks parent with explicit Cancel/Done | Medium to long; has own internal sub-stack | **Excellent** | Explicit Cancel/Done; Android Predictive Back (with dirty guard) | Both iOS & Android | Simple browsing or quick pickers |
| **Modal Bottom Sheet** | Contextual choices, filters, compact forms (1-4 fields), item preview, contextual auth prompt | Modal; parent dimmed & visible behind (scaled on iOS) | Short (5-45s); single focused step | **Good** when sheet auto-expands to large detent + scrolls | Drag handle / nested scroll handoff; swipe down to dismiss | Both iOS & Android | Multi-step wizards, >5 form fields, or deep nested stacks (>2 levels) |
| **Persistent (Standard) Bottom Sheet** | Co-existing secondary surface alongside interactive canvas (maps, audio mini-player, inspector) | Non-modal; user interacts with parent AND sheet simultaneously | Continuous session utility | **Fair** (only when expanded to full detent) | Drag between peek / half / full detents; never fully dismisses | Both iOS (Maps-style undimmed detent) & Android | Blocking decisions or tasks that require full attention |
| **Navigation / Contextual Drawer** | Secondary app-level navigation (5+ destinations), tablet side rail, or desktop/Android contextual filter panel | Modal on compact phone; docked/non-modal on tablet (`sw600dp+`) | Quick navigation switch or persistent workspace pane | **Poor** on phone modal drawer; Good on tablet side panel | Edge swipe from start edge (watch conflict with system Back!) | Primary on Android & iPadOS/Tablets; **rare on iPhone** | Primary 3-5 tab navigation on phones; forms or confirmations |
| **Dialog / Alert** | High-consequence confirmation, destructive guard, critical blocking error, brief 1-field rename | Modal; strictly interrupts workflow | Immediate (<5s); 1-2 short buttons | **Poor** (only 1 short field max) | Tap action button; Android Back dismisses only if non-blocking | Both (with OS button order & styling) | Long text, scrollable lists, >3 choices, or multi-field forms |
| **Action Sheet (iOS) / Action Bottom Sheet (Android)** | 2-6 contextual actions acting on a specific object (Share, Edit, Duplicate, Delete) | Modal; anchored to bottom thumb zone | Immediate (<5s); 1 tap commits | **None** | Tap option or backdrop/Cancel; swipe down on Android | Native Action Sheet on iOS; Modal Bottom Sheet on Android | Complex forms, nested menus, or >7 ungrouped actions |
| **Popover / Anchored Menu** | Lightweight options or tips tied directly to a specific trigger button | Light-dismiss modal anchored to trigger rect | Immediate (<5s) | **None** | Tap outside to dismiss; press-drag-release on iOS pull-down menu | iPadOS/iOS Pull-Down Menu & Popover; Android Dropdown Menu | Critical destructive confirmations or long scrollable forms on phones |

### Quick Selection Decision Tree

1. **Must the user interact with the underlying canvas at the same time (map + place details, mini-player)?** -> **Persistent Bottom Sheet** (or non-modal Side Sheet on tablet).
2. **Is it a critical binary decision or destructive guard with <= 2 short actions?** -> **Dialog / Alert** (or iOS Action Sheet if contextual to an item).
3. **Is it a short contextual menu of 2-6 actions tied to a trigger button?** -> **Popover / Context Menu / Pull-Down Menu** (or Action Sheet if triggered from a row/bottom bar).
4. **Is it a single-step contextual task (filter, preview, quick add, contextual auth prompt) where seeing the parent preserves spatial memory?** -> **Modal Bottom Sheet**.
5. **Does it require 5+ form fields, multi-step navigation, deep reading, or standalone deep-linkability?** -> **Full-Screen Destination** (push for hierarchy, full-screen modal for isolated creation/auth).
6. **Is it switching between 5+ top-level areas on Android or providing a persistent workspace sidebar on tablet?** -> **Navigation Drawer / Rail**. (On phones with 3-5 top-level sections, always prefer **Bottom Tabs**.)

---

## 2. Deep Dive 4.1: Bottom Sheets (All 18 Sub-Topics + Stack Code)

### 2.1 Sheet Types, States & Detents

- **Modal Bottom Sheet:** Blocks parent interaction behind a dimmed scrim (`rgba(0,0,0,0.32-0.45)`). On iOS, full/large sheets subtly scale down the parent view (`~0.92-0.94x`) with concentric rounded corners and automatic inset Liquid Glass on iOS 26+.
- **Persistent (Standard) Bottom Sheet:** Co-exists with parent content (`largestUndimmedDetentIdentifier` on iOS; `BottomSheetScaffold` in Compose M3). Parent remains interactive while the sheet sits at `.peek` or `.medium`.
- **Standard vs. Expanded States & Multiple Detents:** Define 1-3 purposeful snap points:
  - *Content-sized (`fit`)* for compact confirmations/pickers (never waste half the screen with blank space).
  - *Medium (`~45-55%`)* for previews, filters, contextual auth prompt.
  - *Large (`~90-94%`)* for scrollable content, search inside sheet, or keyboard-open forms.
- **When Full-Screen Is Better:** Upgrade to a full-screen route when: (a) >2 nested steps are needed, (b) >4-5 keyboard form fields or file uploads exist, (c) the screen must be standalone deep-linkable, or (d) landscape phones leave <220 pt above the IME.

### 2.2 Drag, Velocity, Nested Scroll & Scroll Ownership

- **Drag-to-Expand & Drag-to-Dismiss:** Dragging the grabber/header tracks 1:1. Over-dragging past the highest detent applies asymptotic rubber-band resistance — NEVER expose a detached gap at the bottom of the sheet!
- **Velocity-Based Gestures:** Project resting offset from finger release velocity `v` (not static midpoint alone). A brisk downward flick (`v > 800-1200 pt/s`) steps down or dismisses cleanly; releasing mid-drag passes exact `initialVelocity` into the settle spring.
- **Nested Scrolling & Scroll Ownership Handoff (CRITICAL):**
  1. Below max detent (`.medium`): dragging UP inside scrollable content expands the sheet to `.large` FIRST (`prefersScrollingExpandsWhenScrolledToEdge = true` on iOS; `NestedScrollConnection` pre-scroll on Android) before inner scroll moves.
  2. At `.large`: dragging UP scrolls inner content normally.
  3. Dragging DOWN scrolls inner content to `scrollOffset == 0`. On the exact frame `scrollOffset` hits `0`, remaining downward delta + velocity transfer **without lifting the thumb** to dragging the sheet down (`AXIS_LOCKED_DRAG -> HANDOFF_PARENT_DRAG`).
  4. Never let inner list and sheet container fight or scroll simultaneously.

### 2.3 Keyboard, Safe Areas, Backdrop & Focus

- **Keyboard Interaction:** Focusing a text input inside a `.medium` sheet automatically expands the sheet to `.large` (or smoothly shifts via `imePadding` / `keyboardWillChangeFrame`), keeping the active field and sticky Submit button above the IME.
- **Safe Areas:** Top of `.large` sheet respects status bar / Dynamic Island; bottom content pads for `safeAreaInsets.bottom` / `navigationBars` and yields cleanly to `ime` insets (zero double bottom gap).
- **Dimming & Backdrop Interaction:** Scrim opacity tracks sheet translation 1:1 (per M3, NEVER fade the sheet surface itself during slide entry/exit). Tapping scrim triggers `onDismissRequest` subject to dismissal guards.
- **Focus Trapping & Restoration:** Trap VoiceOver/TalkBack strictly inside the modal sheet (`accessibilityViewIsModal = true` / Compose modal semantics), focus the sheet heading/grabber on open, and restore focus to the exact triggering button on close.

### 2.4 Stacking, Dismissal Guards, Async States & Restoration

- **Nested Sheets & Stacking Rules:** Never stack >2 modal sheets deep with compounding scrims. For a secondary step inside a sheet (e.g., picking a country inside an address sheet), push a child view inside the sheet's internal navigation stack OR promote the whole flow to a full-screen modal.
- **Dismissal Prevention (In-Progress Operation / Dirty Form):**
  - During an atomic/irreversible network mutation: block swipe-down, backdrop tap, and Android Back (`isModalInPresentation = true` / `confirmValueChange = { false }`), showing inline button progress.
  - With unsaved form input: intercept swipe-down/Back, rubber-band sheet back to its detent, and present a `"Discard Changes / Keep Editing"` confirmation.
- **Loading, Empty, Error, and Success States:** Size skeletons to expected content height (zero jump), render inline retry on error keeping sheet open and inputs intact, and show brief success confirmation before smooth dismiss.
- **Sheet Restoration & State Preservation:** Persist open sheet ID, active detent, and draft key in restoration state (`SavedStateHandle` / `@SceneStorage`) so backgrounding or OS process death restores the sheet cleanly.

### 2.5 Concrete Production Code: Multi-Detent Sheet with Dirty-Form Guard & Keyboard

```swift
// SwiftUI (iOS 16–26+): Multi-detent sheet, auto-expand on focus, dirty-form guard
struct EditProfileSheet: View {
    @Binding var isPresented: Bool
    @State private var detent: PresentationDetent = .medium
    @State private var name: String
    @State private var showDiscardDialog = false
    @State private var isSaving = false
    @FocusState private var isFocused: Bool
    private let initialName: String

    private var isDirty: Bool { name != initialName }

    var body: some View {
        NavigationStack {
            Form {
                TextField("Display Name", text: $name)
                    .focused($isFocused)
                    .onChange(of: isFocused) { _, focused in
                        if focused { detent = .large } // Auto-expand for keyboard
                    }
            }
            .scrollDismissesKeyboard(.interactively)
            .navigationTitle("Edit Profile")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") { attemptDismiss() }.disabled(isSaving)
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Save") { Task { await save() } }.disabled(isSaving || !isDirty)
                }
            }
        }
        .presentationDetents([.medium, .large], selection: $detent)
        .presentationDragIndicator(.visible)
        .interactiveDismissDisabled(isDirty || isSaving)
        .confirmationDialog("Discard changes?", isPresented: $showDiscardDialog, titleVisibility: .visible) {
            Button("Discard Changes", role: .destructive) { isPresented = false }
            Button("Keep Editing", role: .cancel) {}
        }
    }

    private func attemptDismiss() {
        if isSaving { return }
        if isDirty { showDiscardDialog = true } else { isPresented = false }
    }
    private func save() async { isSaving = true; defer { isSaving = false }; /* persist */ isPresented = false }
}
```

```kotlin
// Kotlin / Jetpack Compose (Material 3): ModalBottomSheet + Dirty-Form Guard + IME Padding
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun EditProfileBottomSheet(
    isDirty: Boolean,
    isSaving: Boolean,
    onDismissConfirmed: () -> Unit,
    onRequestDiscardDialog: () -> Unit,
    content: @Composable () -> Unit
) {
    val sheetState = rememberModalBottomSheetState(
        skipPartiallyExpanded = false,
        confirmValueChange = { target ->
            if (target == SheetValue.Hidden && (isSaving || isDirty)) {
                if (isDirty && !isSaving) onRequestDiscardDialog()
                false // Block silent swipe/scrim dismiss!
            } else true
        }
    )

    ModalBottomSheet(
        onDismissRequest = {
            if (isSaving) return@ModalBottomSheet
            if (isDirty) onRequestDiscardDialog() else onDismissConfirmed()
        },
        sheetState = sheetState,
        contentWindowInsets = { WindowInsets.ime.union(WindowInsets.navigationBars) }
    ) {
        Column(modifier = Modifier.fillMaxWidth().imePadding()) {
            content()
        }
    }
}
```

---

## 3. Deep Dive 4.2: Drawers (All 13 Sub-Topics + Stack Code)

- **Variants:** (1) **Modal Navigation Drawer** (slides from start edge over scrim on compact screens), (2) **Non-Modal / Permanent Side Panel** (`PermanentNavigationDrawer` / `NavigationSplitView` on `sw600dp+` tablets/foldables), and (3) **Contextual Drawer / Side Sheet** (trailing edge on wide screens; **converts to Modal Bottom Sheet on compact phones**).
- **When a Drawer Makes Sense vs. Unnecessary Complexity:** Use for 5+ peer top-level hierarchies (mail folders, enterprise workspaces, multi-account hubs) or tablet side rails. Do NOT use for 3-5 core destinations on phones (Bottom Tabs give 1-tap switching and higher discoverability) or on iPhone child routes where leading edge swipes collide with iOS interactive swipe-back.
- **Edge Gestures & Mechanics:** On Android 10+ gesture navigation, screen edges belong to **System Back**. Never rely solely on edge-swipe to open a modal drawer; always provide a 48x48 dp top-start menu button and respect `systemGestures` insets. Drag tracks 1:1 on X-axis with velocity-projected spring settle and linear scrim opacity.
- **Nested Navigation, Back Behavior & Transitions:**
  - Pressing Back while a modal drawer is open **always closes the drawer first** (never pops the screen behind it).
  - Switching top-level sections from a drawer uses a **quick fade-through** (M3 top-level transition).
  - Navigating from a drawer to a pushed child destination (e.g., `"Billing Settings"`) closes the drawer and pushes the destination **on top of the current screen** so pressing Back returns directly to the originating screen (NOT reopening the drawer!).
- **Drawer-to-Full-Screen Expansion:** When a contextual drawer hosts a task requiring deep focus or heavy typing (e.g., contextual auth prompt or checkout), expand cleanly to a full-screen modal route while keeping the originating screen mounted underneath.
- **Focus & Content Preservation:** Opening/closing a drawer NEVER unmounts or resets the underlying screen's scroll or form state. Trap VoiceOver/TalkBack focus inside open modal drawers and restore focus to the menu icon button on close.
- **iOS vs. Android Differences:** Android uses `ModalNavigationDrawer` (built-in Predictive Back peek/scale) and `NavigationRail`/`PermanentNavigationDrawer` on wide screens. Compact iOS strongly prefers Bottom Tab Bars + Sheets; iPadOS uses `NavigationSplitView` collapsible sidebars.

```kotlin
// Kotlin / Jetpack Compose: Drawer + Predictive Back + Preserving Underlying Context
val drawerState = rememberDrawerState(initialValue = DrawerValue.Closed)
val scope = rememberCoroutineScope()

// Intercept Back ONLY when drawer is open; closes drawer without touching NavController
BackHandler(enabled = drawerState.isOpen) {
    scope.launch { drawerState.close() }
}

ModalNavigationDrawer(
    drawerState = drawerState,
    gesturesEnabled = isAtTopLevelRoute, // Disable swipe-open on deep child routes
    drawerContent = {
        ModalDrawerSheet {
            NavigationDrawerItem(
                label = { Text("Billing Settings") },
                selected = false,
                onClick = {
                    scope.launch { drawerState.close() }
                    // Push on top of current screen so Back returns to untouched origin
                    navController.navigate("billing_settings")
                }
            )
        }
    }
) {
    AppNavHost(navController)
}
```

---

## 4. Deep Dive 4.3: Dialogs and Action Sheets

- **Confirmation Dialogs:** 1 concise title, 1-2 sentence consequence body, 2 specific verb buttons (`"Cancel"` + `"Log Out"`, never vague `"Yes"` / `"No"`).
- **Destructive-Action Confirmation:** State explicitly what will be lost and whether it is irreversible. Style destructive action in semantic red/error; never make destructive the default Enter/Return button.
- **Native Action Sheets (iOS) vs. Action Bottom Sheets (Android):** iOS uses `.confirmationDialog` / `UIAlertController(style: .actionSheet)` (destructive options at top in red, visually separated `"Cancel"` at bottom; auto-adapts to popover on iPad). Android uses `ModalBottomSheet` with leading icons and ripple rows.
- **Custom Dialogs:** Strictly non-scrollable, at most 1 short input field (e.g., `"Rename Folder"`). Anything requiring scrolling, 2+ fields, or rich media MUST become a **Modal Bottom Sheet** or **Full-Screen Modal**.
- **Permission Pre-Prompts:** Calm inline card or bottom sheet explaining *why* the permission helps right now before triggering the OS dialog (never a stark fake OS alert).
- **Progress Dialogs:** Avoid blocking modal progress dialogs; prefer inline button spinners, skeletons, or non-blocking banners. Allow a non-dismissible progress modal ONLY during brief atomic critical steps (e.g., 3DS payment verification) with timeout + recovery.
- **Dismissal & Back Rules:** Non-critical dialogs dismiss on scrim tap and Android Back. Critical confirmations and atomic operations disable scrim dismissal and block Back cleanly.
- **Platform Button Ordering (`[Official Platform]`):**
  - **iOS Alert (2 buttons):** Cancel on **leading (left)**, Primary/Destructive on **trailing (right)**. Vertical stack if long (Primary top, Cancel bottom).
  - **Android M3 Dialog:** Trailing-aligned text buttons; Dismiss/Cancel on **start (left)**, Confirm on **end (right)**.
- **Focus & Accessibility:** Announce `alertdialog`/`modal`, focus title on open, trap focus strictly, restore focus to trigger on close.

---

## 5. Deep Dive 4.4: Navigation and Screen-Level Components

- **Navigation Stacks & State Ownership:** Each bottom tab owns an **isolated navigation stack**, scroll anchor, and draft state inside `NavigationSpatialCoordinator`. Switching tabs never destroys sibling stacks; tapping an active tab pops to root (or scrolls to top if already at root).
- **Top App Bars & Toolbars:** Respect top safe-area insets. iOS uses collapsing Large Titles (34 pt -> 17 pt inline) with scroll-edge effects and Liquid Glass floating controls; Android uses M3 `TopAppBar` / `MediumTopAppBar` / `LargeTopAppBar` with scroll-linked tonal elevation (`0 dp` -> `3 dp`).
- **Back Navigation, Swipe-Back & Predictive Back:**
  - **iOS:** Leading-edge 1:1 interactive swipe-back (right edge in RTL) scrubbing views, nav titles, and return-cell deselection; commits at >50% width or velocity >300-500 pt/s; aborts with zero unmount or state loss.
  - **Android:** Progress-driven Predictive Back (`PredictiveBackHandler` / `OnBackPressedCallback`) across screens, bottom sheets, drawers, and search bars (90% scale, 8 dp margin, 35% fade-through).
- **Nested Navigation & Full-Screen Modals:** Keep nested modal stacks <= 2 levels deep. Route Back from innermost child outward before closing the modal. Full-screen modals (creation, full auth, checkout) provide explicit top-leading Cancel with dirty-form guard.
- **Deep Links & Restoration:** Synthesize a valid parent back-stack (`Home -> Category -> TargetItem`) on Universal Link / App Link launch so pressing Back navigates logically up the hierarchy instead of exiting abruptly. Persist route stacks as lightweight serializable IDs (< 1 MB Binder cap on Android).

---

## 6. Authoritative Sources

- Apple HIG Sheets: https://developer.apple.com/design/human-interface-guidelines/sheets
- Apple `UISheetPresentationController`: https://developer.apple.com/documentation/uikit/uisheetpresentationcontroller
- Android Compose Material Components (Sheets, Drawers, Dialogs): https://developer.android.com/develop/ui/compose/components
- Android Compose Bottom Sheets: https://developer.android.com/develop/ui/compose/components/bottom-sheets
- Material Design 3 Transitions: https://m3.material.io/styles/motion/transitions/applying-transitions
- Flutter `showCupertinoSheet`: https://docs.flutter.dev/cookbook/design/cupertino-sheets
