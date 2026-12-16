# Native Experience Principles, Platform Conventions, and the 6-Level Cross-Platform Substitution System

This reference establishes the engineering philosophy of native mobile UX, documents current authoritative iOS and Android platform conventions (2026 baseline), and provides an actionable 6-level framework for adapting experiences across platforms without collapsing them into a generic lowest common denominator.

**Epistemic Labels Used Across This Skill:**

- **[Official Platform]:** Guaranteed or specified in Apple HIG / UIKit / SwiftUI, Android Developers, or Material Design 3 official documentation.
- **[Framework]:** Behavior provided by a specific cross-platform runtime or official ecosystem library.
- **[Pattern]:** Proven cross-industry mobile engineering practice.
- **[Architecture Rec]:** Structural recommendation established by this playbook.

---

## 1. Operationalizing the Seven Dimensions of Native Experience

Native feel is not surface decoration. Each of the seven dimensions maps directly to concrete engineering requirements and measurable acceptance gates:

| Dimension | What Failure Looks Like | Concrete Engineering Rules | Verification Gate |
|---|---|---|---|
| **A. Interaction Authenticity** | Every touch behaves like an HTML link: delayed click, no drag-out cancel, generic modals for everything. | Implement `delaysContentTouches` (~150 ms in scroll views, 0 ms outside), 70 pt button drag-out hysteresis, platform feedback dialects (iOS opacity/tint dimming vs. Android origin-aware ripple), and task-matched containers. | Quick tap (<150 ms) flashes row; starting scroll never flashes row; dragging 80 pt off button cancels cleanly. |
| **B. Physical Responsiveness** | Animations run on fixed timers, ignore release velocity, snap on mid-flight grab, and drop below 60 fps. | Use damped harmonic springs preserving `initialVelocity`, exponential scroll inertia, platform overscroll (iOS rubber-band / Android stretch), and off-main-thread compositor execution at 120 Hz VRR when active. | Mid-flight sheet/drawer grab shows 0 px jump; motion-to-photon latency < 25 ms; active scroll jank < 0.5%. |
| **C. Workflow Continuity** | Opening login, permissions, or a picker wipes form inputs, resets scroll to 0, or redirects to Home. | Separate transient UI state, persistent app state, navigation state, and resumable workflow state. Route interruptions through contextual gates and execute pending actions once on return. | Interrupting an in-progress form with auth, permission, or app switch restores exact field values, scroll offset, and route. |
| **D. Platform Identity** | Material FAB and ripples on iOS; iOS centered titles, back chevrons, and switches on Android. | Resolve every screen through the 6-Level Cross-Platform Substitution System (Section 3) while keeping brand tokens and user intent unified. | Native iOS and Android users operate primary flows via muscle memory on first try without visual friction. |
| **E. Perceived Performance** | White launch flash, full-screen blocking spinners on tab switches, 220 ms tap delay, layout shift on image load. | Hold OS splash until frame 1 cached UI paints; reserve media aspect ratios; acknowledge touches on frame 0; use local-first reads and safe optimistic mutations. | Cold start to interactive cached frame < 400-600 ms; 0 white flash frames; 0 layout jump during media decode. |
| **F. Lifecycle Awareness** | Switching to a banking app resets navigation to Home; background timers drain battery; offline taps fail silently. | Persist restoration bundles within OS limits (<= 1 MB on Android Binder), obscure sensitive snapshots on `resignActive`/`FLAG_SECURE`, pause off-screen work, and queue safe offline operations. | App survives `adb shell am kill` / Xcode background kill and resumes exact destination and unsent draft. |
| **G. Accessibility by Architecture** | Screen reader reads "Button, button", focus escapes behind modal sheets, 200% text clips, Arabic arrows point backward. | Bake semantic roles, live announcements, modal focus trapping, 44 pt / 48 dp touch targets, AX vertical reflow, Reduced Motion, and logical RTL mirroring into base primitives. | Passes VoiceOver/TalkBack full-flow walkthrough, 200% AX text scale, Reduced Motion, and Arabic RTL with zero blockers. |

---

## 2. Current Platform Conventions: iOS vs. Android (2026 Authoritative Baseline)

### 2.1 iOS (Apple HIG, UIKit, SwiftUI, iOS 26 Liquid Glass) **[Official Platform]**

- **Materials and Hierarchy (iOS 26 Liquid Glass):** Liquid Glass is a light-refracting functional material reserved strictly for the **navigation and control layer** floating above app content (floating pill tab bars, search island, toolbars, buttons, pull-down menus, sidebars). Never apply Liquid Glass to scrolling content surfaces (lists, tables, media, cards), and never stack glass on glass (use `GlassEffectContainer` with shared sampling region and `glassEffectID` for morphing). Choose `Regular` for standard floating chrome and `Clear` only for small controls over bright/bold media; tint selectively for semantic emphasis (`.glassProminent` for primary confirmation actions, `.glass` for secondary). System controls automatically adapt to Reduce Transparency, Increase Contrast, Reduce Motion, and iOS 26.1+ Tinted Mode.
- **Geometry and Concentricity:** Continuous superellipse corners (G2 squircles via `.continuous` / `CALayerCornerCurve.continuous`) and concentric nesting (`R_outer = R_inner + padding`; `ConcentricRectangle` / `.containerConcentric` in iOS 26+). Physical hairlines (`1 / UIScreen.scale` = 0.333 pt at 3x) inset to text leading edge on grouped lists and omitted below the last row.
- **Navigation Grammar:** Floating pill bottom tab bars (with optional trailing search island and `.tabBarMinimizeBehavior(.onScrollDown)`; sidebar on iPadOS) with independent per-tab navigation stacks. Large Titles (34 pt Bold) collapsing to 17 pt Semibold inline titles with progressive scroll-edge fade/blur legibility underneath floating chrome. Push transitions slide incoming from trailing edge while outgoing parallaxes ~30% with edge shadow; 1:1 interactive leading-edge swipe-back (right edge in RTL) scrubs views, bar titles, and originating row deselection together.
- **Modality and Controls:** Sheets in iOS 26 automatically receive inset Liquid Glass styling (avoid overriding with opaque `Color.white` `.presentationBackground`). Page sheets scale down the parent view (~0.92-0.94x); resizable sheets use `.medium` and `.large` detents (`UISheetPresentationController` / `.presentationDetents`); dirty forms set `isModalInPresentation = true` / `.interactiveDismissDisabled(true)`. Primary actions live in the top trailing toolbar or prominent bottom control rather than a circular floating FAB. Contextual choice lists use native Action Sheets (destructive in red, Cancel separated at bottom) or Liquid Glass Pull-Down / Context Menus.
- **Sensory and Scroll:** Exponential scroll deceleration (`d = 0.998/ms` normal, `0.990/ms` fast), asymptotic rubber-band overscroll (`c ~= 0.55`), status-bar tap to scroll to top, pre-warmed `UIFeedbackGenerator` Taptic Engine haptics, and `AVAudioSession.Category.ambient` obeying the hardware Silent Switch.

### 2.2 Android (Android 16 / API 36, Material 3 Expressive) **[Official Platform]**

- **Mandatory Edge-to-Edge (Zero Opt-Out):** For apps targeting Android 16 (API 36), `R.attr.windowOptOutEdgeToEdgeEnforcement` and legacy `setDecorFitsSystemWindows()` opt-out paths are disabled/removed. Content draws edge-to-edge behind transparent status and gesture navigation bars everywhere; use `enableEdgeToEdge()`, `ViewCompat.setOnApplyWindowInsetsListener` or Compose `Modifier.windowInsetsPadding` / `safeDrawingPadding`, `ProtectionLayout` (`GradientProtection`/`ColorProtection`) where contrast scrims are needed, and inset-aware Material 3 composables without double-applying `Scaffold` padding.
- **Mandatory Predictive Back (Three-Phase Progress):** Predictive Back is the enforced default for cross-activity, cross-task, back-to-home, and in-app transitions. Audit and eliminate deprecated `onBackPressed()` overrides and `KEYCODE_BACK` traps. Note that raw `OnBackInvokedCallback` signals only commit/cancel — use AndroidX `PredictiveBackHandler` (Compose) or `OnBackPressedCallback` with `handleOnBackProgressed` / `handleOnBackCancelled` for live 1:1 progress-driven animations, gated cleanly with `enabled` only when there is state to intercept (such as unsaved edits). Official Predictive Back motion specs: full-screen surfaces scale down to **90%** (5% margin/side), horizontal shift `((screenWidth / 20) - 8) dp`, minimum **8 dp** edge gap, **35%** fade-through threshold, and `STANDARD_DECELERATE` (`PathInterpolator(0f, 0f, 0f, 1f)`).
- **Material 3 Expressive & Elevation:** Material 3 Expressive updates shape, motion, and color tokens inside standard `com.google.android.material` and Compose Material3 libraries. Express depth via tonal surface elevation (`surfaceContainerLowest` -> `surfaceContainerHighest`): Level 0 (`0 dp`) unscrolled app bar, cards, lists, buttons, nav rail, docked side sheet; Level 1 (`1 dp`) banner, modal bottom sheet, modal navigation drawer, modal side sheet; Level 2 (`3 dp`) scrolled app bar, menu, nav bar, toolbar; Level 3 (`6 dp`) dialogs, FAB, date/time pickers, search. Six canonical M3 transition patterns:
  1. **Forward and backward:** Platform defaults (never full-width horizontal lateral slide).
  2. **Lateral:** Swipeable peer tabs/pages only (no fade; never for top-level nav bar switches).
  3. **Top-level:** Quick fade-through for Navigation Bar, Navigation Rail, and Navigation Drawer switches.
  4. **Enter and exit:** Components crossing bounds (never fade a bottom sheet during slide entry/exit; never use for page pushes).
  5. **Container transform:** High-emphasis morph reserved for focal moments.
  6. **Skeleton loaders:** Spatial placeholders matching final content geometry.
- **Material 3 Expressive Motion Discipline:** Separate **Spatial springs** (position, size, shape, rotation — subtle overshoot permitted) from **Effects springs** (color, opacity — critically damped, zero overshoot) across `fast`, `default`, and `slow` tokens. Apply restraint: never bolt exuberant bouncy springs onto high-frequency or safety-critical flows where users value speed over flourish.
- **Adaptive Large Screens & Embedded Pickers:** On Android 16 (`targetSdk 36`), displays `sw600dp+` ignore portrait/aspect-ratio/resizability locks by default (excluding games), requiring adaptive layouts (`NavigationBar` -> `NavigationRail` -> `PermanentNavigationDrawer`). Android 16 also supports an **Embedded Photo Picker** inside app surfaces for inline zero-permission media selection. Native `.so` libraries must be 16 KB page-aligned.

---

## 3. The 6-Level Cross-Platform Substitution System ("Design Once, Resolve Twice")

**[Architecture Rec]** Cross-platform engineering fails when teams either (a) ship one platform's UI verbatim on the other, or (b) treat adaptation as swapping colors and icons. Resolve every shared product feature through six explicit substitution levels, preserving **user intent** over identical chrome:

### Level 1: Numeric Metrics
Measurable geometric, typographic, and interaction thresholds that differ between platforms.

| Aspect | Specification |
|---|---|
| **What Must Be Preserved** | Visual hierarchy proportions, content density readability, accessible minimum touch clearance, and brand typography voice. |
| **What May Change** | Minimum hit targets (**44 x 44 pt** iOS vs. **48 x 48 dp** Android), touch slop (~8-10 pt iOS vs. `scaledTouchSlop` ~8 dp Android), default nav bar height (44 pt inline / 96 pt large iOS vs. 64 dp M3 top app bar), corner geometry (G2 continuous squircle / `ConcentricRectangle` iOS vs. M3 shape scale `xs/s/m/l/xl` Android), hairline thickness (`1/scale` pt iOS vs. `1 dp` outlineVariant Android), list row vertical padding, and font scaling curves (`UIFontMetrics` vs. Android 14+ non-linear `sp`). |
| **How to Decide** | Define semantic design tokens (`target.min`, `divider.hairline`, `bar.topHeight`, `radius.sheet`) once in code and resolve values per platform at the token compile/runtime layer. |
| **Mistakes to Avoid** | Hardcoding `1px`/`1pt` thick dividers on 3x iOS screens; shrinking Android hit targets below 48 dp; applying circular G1 `borderRadius` to iOS hero cards or sheets. |
| **Framework Implementation** | **SwiftUI/UIKit:** `UIFontMetrics`, `1 / UIScreen.main.scale`, `.continuous` / `ConcentricRectangle`. **Compose:** `MaterialTheme.shapes`, `minimumInteractiveComponentSize()` (48 dp), `sp`. **React Native:** `Platform.select({ ios: ..., android: ... })`, `StyleSheet.hairlineWidth`. **Flutter:** `ThemeData(platform: ...)`, `kMinInteractiveDimension` (48) vs. `kMinInteractiveDimensionCupertino` (44). **Capacitor/Web:** CSS custom properties switched via `data-platform="ios" | "android"` + `1px` scaled via `transform: scaleY(0.333)` on 3x iOS. |

### Level 2: Semantic Roles
What a control, surface, or feedback mechanism *means* in the system, independent of how it is painted.

| Aspect | Specification |
|---|---|
| **What Must Be Preserved** | Functional meaning (primary vs. secondary vs. destructive action, surface hierarchy, modal interruption level, active/selected/error states). |
| **What May Change** | Surface depth representation (iOS 26 Liquid Glass control layer + translucent vibrancy + elevated dark grays vs. Android M3 tonal surface containers + Dynamic Color), press feedback dialect (iOS opacity/tint dimming + glass touch illumination vs. Android origin-aware ripple + state layer), and destructive styling cues. |
| **How to Decide** | Name tokens by **role** (`surface.navigation`, `surface.sheet`, `action.destructive`, `feedback.press`, `feedback.selection`), never by visual implementation (`blur.light`, `ripple.blue`). |
| **Mistakes to Avoid** | Putting Material ink ripples on iOS buttons; adding heavy black drop shadows to M3 cards; applying Liquid Glass to scrolling content cards on iOS 26. |
| **Framework Implementation** | **SwiftUI:** `.tint`, `.glassEffect()` (controls only), `Color(.secondarySystemGroupedBackground)`. **Compose:** `MaterialTheme.colorScheme.surfaceContainer*`, `LocalIndication` ripple. **RN:** Role-mapped theme provider using `Pressable` opacity on iOS and `android_ripple` on Android. **Flutter:** `Theme.of(context).colorScheme` vs. `CupertinoTheme`. **Capacitor/Web:** Semantic CSS variables resolving backdrop blur/opacity press on iOS vs. tonal fill + ripple handler on Android. |

### Level 3: Composition
How multiple primitives are assembled into one composite control or view pattern.

| Aspect | Specification |
|---|---|
| **What Must Be Preserved** | Information architecture, user inputs collected, validation rules, error clarity, and task completion flow. |
| **What May Change** | **Text fields:** iOS inline/stacked label above rounded filled input vs. Android M3 Outlined/Filled field with floating animated label. **Segmented choices:** iOS sliding pill inside rounded track vs. Android M3 Segmented/Connected Button group. **Grouped settings:** iOS inset-grouped rounded cards with inset leading-text hairlines vs. Android full-width M3 list sections with category headers. **Dialogs:** iOS centered alert (2 buttons side-by-side: Cancel left, Primary/Destructive right) vs. Android M3 elevated dialog (text buttons trailing-aligned: Dismiss left, Confirm right). |
| **How to Decide** | Ask: "If I hide our brand logo, does this composite control match the platform's own Settings, Mail, or Calendar app?" |
| **Mistakes to Avoid** | Reversing Cancel/Confirm button order on alerts; forcing Android floating labels into dense iOS grouped settings forms; building custom HTML `<select>` dropdowns on mobile. |
| **Framework Implementation** | Build thin **Adaptive Composite Wrappers** (`AppSwitch`, `AppDialog`, `AppActionMenu`, `AppTextField`, `AppSegmentedControl`) that share one typed props contract and render platform-native compositions underneath. |

### Level 4: Placement
Where an interaction, navigation entry, or feedback element lives inside the screen and navigation hierarchy.

| Aspect | Specification |
|---|---|
| **What Must Be Preserved** | Discoverability, thumb reachability, logical hierarchy depth, and equal access to core tasks. |
| **What May Change** | **Primary creation action:** iOS top-trailing toolbar button (`+` / Compose) or bottom toolbar action vs. Android bottom-end **Floating Action Button (FAB)**. **Navigation title alignment:** iOS Large Title leading -> centered inline title on scroll vs. Android M3 leading-aligned (or medium/large collapsing) TopAppBar. **Back affordance:** iOS top-leading `< BackLabel` + leading-edge swipe vs. Android top-start arrow `<-` + system Predictive Back gesture from either screen edge. **Transient confirmations:** iOS subtle top banner / floating pill vs. Android bottom **Snackbar** anchored cleanly above the NavigationBar and FAB. **Contextual options:** iOS bottom Action Sheet or Pull-Down Menu vs. Android Modal Bottom Sheet or anchored Overflow Menu (`⋮`). |
| **How to Decide** | Anchor placement to where users look *before* reading the screen: iOS users scan top-trailing for "Add/Edit/Done" and bottom tabs for sections; Android users scan bottom-end for primary creation (FAB) and use system edge gestures for Back. |
| **Mistakes to Avoid** | Placing a circular Material FAB over a bottom tab bar on iOS; placing an iOS-only "Back" button that disagrees with Android's system back stack; letting an Android Snackbar cover the FAB. |
| **Framework Implementation** | Expose semantic screen slots (`primaryAction`, `secondaryActions`, `navigationChrome`, `transientFeedback`) in a shared `ScreenScaffold` that maps `primaryAction` to trailing toolbar on iOS and `floatingActionButton` on Android. |

### Level 5: Glyphs and Iconography
Platform-native symbol families, stroke weights, directional mirroring, and state transitions.

| Aspect | Specification |
|---|---|
| **What Must Be Preserved** | Unambiguous metaphor meaning, consistent visual weight relative to adjacent typography, and accessibility labels. |
| **What May Change** | **Symbol library:** **SF Symbols** on iOS (matching dynamic font weight and rendering modes: monochrome, hierarchical, palette) vs. **Material Symbols** on Android (matching outlined/rounded/filled states). **Platform-specific metaphors:** Share icon (`square.and.arrow.up` box-with-up-arrow on iOS vs. three-node connected graph `share` on Android), More/Overflow (`ellipsis` horizontal `...` on iOS vs. `more_vert` vertical `⋮` on Android), Back (`chevron.backward` on iOS vs. `arrow_back` on Android), Search/Filter/Settings conventions. |
| **How to Decide** | Map every icon through a central semantic `IconName` registry (`share`, `more`, `back`, `close`, `add`, `check`) that resolves to SF Symbols on iOS and Material Symbols on Android. Keep custom brand/domain illustrations shared. |
| **Mistakes to Avoid** | Showing the Android three-dot share icon on iOS (or vice versa); mirroring non-directional icons (play triangles, clocks, checkmarks) in RTL; using inconsistent stroke weights across a toolbar. |
| **Framework Implementation** | **SwiftUI:** `Image(systemName:)`. **Compose:** `Icons.Rounded.*` / Material Symbols vector drawables. **RN:** `expo-symbols` / native SF Symbols on iOS + Material Symbols on Android. **Flutter:** `CupertinoIcons` vs. `Icons` via an `AdaptiveIcon` map. **Capacitor/Web:** Dual-mapped SVG symbol map keyed by semantic name and platform. |

### Level 6: Platform-Exclusive Elements and Capabilities
Controls, chrome affordances, and system integrations that exist only on one OS or follow fundamentally different contracts.

| Aspect | Specification |
|---|---|
| **What Must Be Preserved** | Task outcome, user agency, privacy trust, and workflow continuity. |
| **What May Change** | **iOS-exclusive / iOS-native:** Disclosure chevrons (`>`) on tappable grouped list rows (omitted on Android lists); iOS 26 floating pill tab bar with search island + Liquid Glass control groups; status-bar tap scroll-to-top; Shake-to-Undo; Swipe-to-Go-Back from leading edge; Live Activities / Dynamic Island; `UIPasteControl`. **Android-exclusive / Android-native:** System Predictive Back preview (scaling app window to 90% and peeking previous screen/home); Hardware/gesture Back button contract across every modal/drawer/sheet; Material 3 selected checkmark inside Segmented Buttons (hidden on iOS); Dynamic Color (Material You wallpaper palette); Embedded Photo Picker; Android Navigation Drawer for deep secondary hierarchies; Home Screen widget resizing and Ongoing Notifications. |
| **How to Decide** | Never polyfill an alien platform mechanic onto the other OS (e.g., never fake an iOS Dynamic Island on Android or a Material Navigation Drawer hamburger menu on an iPhone tab app). Adopt native OS capabilities wherever they reduce friction for that OS's users. |
| **Mistakes to Avoid** | Putting `>` chevrons on every Android list row; omitting Predictive Back on Android 14-16+; leaving iOS users without a visible Back button because "Android has a system back gesture." |

---

## 4. Real Cross-Platform Substitution Examples & Shared Token Code

### Concrete Substitution Decisions

| User Task | Naive Cross-Platform Mistake | Proper iOS Resolution | Proper Android Resolution |
|---|---|---|---|
| **Delete an item from a list** | Identical custom centered popup with two identical grey buttons on both OSes. | Swipe trailing full-commit OR tap Trash -> native **Action Sheet** (red "Delete Item" + separated "Cancel") or iOS **Alert** (Cancel left, red Delete right). | Swipe with **Snackbar + Undo** for reversible delete; for irreversible delete, **M3 Confirmation Dialog** (trailing-aligned Cancel + filled/tonal Delete). |
| **Select a date & time for a reminder** | Custom JS calendar grid blocking the screen. | Native inline or sheet-hosted **iOS Graphical / Wheel DatePicker** (`UIDatePicker`). | Native **M3 Modal DatePicker** + **M3 TimePicker** dialog/sheet respecting system 12h/24h locale. |
| **Create a new message or task** | Floating green `+` circle covering the bottom-right tab on both platforms. | Top-trailing toolbar button (`square.and.pencil` / `+`) launching a **multi-detent modal sheet** with parent view scale-down. | Bottom-end **M3 FAB / Extended FAB** morphing or opening a **modal bottom sheet** or full-screen editor with Predictive Back. |
| **Switch between 3 filter views** | Identical underline tabs everywhere. | **iOS Segmented Control** (sliding pill track, no checkmarks) in nav header or sheet top. | **M3 Segmented Button** (with selected checkmark icon) or Filter Chips row. |
| **Pick a profile photo** | Requesting full photo library permission on launch + custom grid gallery. | **`PHPickerViewController`** (zero library permission required, native search/albums). | **Android System / Embedded Photo Picker** (`PickVisualMedia`, zero storage permission required). |

### Cross-Platform Token Resolution Pattern (React Native / TypeScript)

```ts
import { Platform, StyleSheet } from "react-native";

export const PlatformTokens = {
  minTouchTarget: Platform.select({ ios: 44, android: 48, default: 44 }),
  hairlineWidth: StyleSheet.hairlineWidth,
  dividerInsetStart: Platform.select({ ios: 56, android: 0, default: 0 }),
  primaryActionPlacement: Platform.select({ ios: "toolbar-trailing", android: "fab-bottom-end", default: "toolbar-trailing" }),
  disclosureChevronVisible: Platform.OS === "ios",
  segmentedCheckmarkVisible: Platform.OS === "android",
  glyphs: {
    share: Platform.select({ ios: "square.and.arrow.up", android: "share", default: "share" }),
    more: Platform.select({ ios: "ellipsis", android: "more_vert", default: "more_vert" }),
    back: Platform.select({ ios: "chevron.backward", android: "arrow_back", default: "arrow_back" }),
  },
} as const;
```

---

## 5. Authoritative Sources

- Apple Human Interface Guidelines (Materials, Liquid Glass, Sheets, Modality, Navigation, Haptics): https://developer.apple.com/design/human-interface-guidelines/
- Apple HIG Sheets: https://developer.apple.com/design/human-interface-guidelines/sheets
- Apple HIG Playing Haptics: https://developer.apple.com/design/human-interface-guidelines/playing-haptics
- Android 16 Behavior Changes (Edge-to-Edge, Predictive Back, Adaptive Large Screens): https://developer.android.com/about/versions/16/behavior-changes-16
- Android Developers Edge-to-Edge Guide: https://developer.android.com/develop/ui/views/layout/edge-to-edge
- Android Developers Predictive Back Design & Motion Specs: https://developer.android.com/design/ui/mobile/guides/patterns/predictive-back
- Android Developers Material 3 Insets in Compose: https://developer.android.com/develop/ui/compose/system/material-insets
- Material Design 3 Transitions & Elevation Tokens: https://m3.material.io/styles/motion/transitions
