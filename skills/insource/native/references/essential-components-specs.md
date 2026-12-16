# Essential Mobile Components Engineering Specifications (24 Components)

This reference provides complete, non-superficial behavioral contracts for the 24 essential mobile components outside the four primary containers covered in `references/component-engineering-catalogue.md`. Each specification answers the 12 core engineering questions: problem, use/do-not-use, presentation, open/close, gestures, keyboard, navigation, lifecycle interruption, iOS vs. Android differences, accessibility, and stack verification.

---

## Group A: Contextual Overlays & Transient Feedback

### 1. Popovers
- **Problem / Use / Not:** Displays concise contextual info or quick controls anchored directly to a trigger. Use for tips, quick formatting controls, or tablet pickers. Do NOT use for multi-field forms, critical alerts, or scrollable lists on compact phones.
- **Presentation / Gestures / Collision:** Anchored to trigger rect with automatic viewport-edge flip and safe-area clamping (min 8-12 pt edge margin). Fade + subtle scale open; tap outside or `Esc` dismisses.
- **Keyboard / Nav / Lifecycle:** Dismisses or repositions cleanly if IME opens; System Back closes popover first; ephemeral tips auto-dismiss cleanly on backgrounding.
- **iOS vs. Android / A11y / Verify:** iOS `.popover` auto-adapts to a sheet on compact iPhone (opt-in `.presentationCompactAdaptation(.popover)` only for tiny tooltips); Android uses Compose `Popup` / `PlainTooltip` / `RichTooltip`. Trap focus inside interactive popovers and restore focus to trigger on close. Verify zero clipping in RTL and at 200% font scale.

### 2. Context Menus
- **Problem / Use / Not:** Reveals secondary object actions (Pin, Copy, Share, Delete) without cluttering dense cards or message bubbles. Do NOT hide primary discoverable actions exclusively inside a context menu.
- **Presentation / Gestures:** Long-press (~350-450 ms, movement < touch slop) fires `.medium` haptic. On iOS, lifts a live preview over a blurred scrim with a floating menu supporting **single-gesture press-lift-scrub-release** (finger stays down, scrubs items with selection ticks, lifts to execute). On Android, opens an anchored M3 menu or enters Contextual Action Bar mode.
- **Keyboard / Nav / Lifecycle:** Dismisses before opening IME; Back closes menu first; OS interruption/call cancels cleanly with zero side effects.
- **iOS vs. Android / A11y / Verify:** SwiftUI `.contextMenu` / UIKit `UIContextMenuInteraction`; Compose `combinedClickable` + `DropdownMenu`; RN `zeego`. **MUST** expose every action as an accessibility custom action (`accessibilityAction` / `customActions`) and disable text-selection leaks on trigger chrome.

### 3. Dropdown Menus
- **Problem / Use / Not:** Single selection from 3-8 short choices triggered by a button or overflow icon. Do NOT use for 50+ items (use a searchable Modal Bottom Sheet).
- **Presentation / Gestures:** Expands smoothly downward (or upward if near bottom safe area) along Y-axis from trigger. Tap outside or Back closes.
- **Keyboard / Nav / Lifecycle:** Closes on IME open; preserves selected value across rotation.
- **iOS vs. Android / A11y / Verify:** iOS Liquid Glass Pull-Down `Menu` with leading checkmark on active item; Android M3 `DropdownMenu`. Declare `menu`/`menuitem` roles and announce selected state.

### 4. Snackbars and Toasts
- **Problem / Use / Not:** Brief, non-blocking confirmation of a completed action, optionally paired with a single 1-tap `Undo` or `Retry`. Do NOT use for critical errors requiring careful reading, multi-button choices, or permanent offline status.
- **Presentation / Gestures:** Bottom floating pill sliding up with 1-2 concise lines max; auto-dismisses after 3-5s (longer when an action button is present); supports swipe-to-dismiss.
- **Keyboard / Nav / Lifecycle:** Floats cleanly above the IME when keyboard is open; survives a brief screen pop (e.g., deleting an item from Detail pops back to List while keeping `"Deleted [Undo]"` reachable!).
- **iOS vs. Android / A11y / Verify:** Android M3 `Snackbar` anchored strictly **above Bottom Navigation Bar and FAB** (never overlapping FAB!); iOS subtle floating pill/top banner. Announce via `UIAccessibility.post(.announcement)` / `LiveRegionMode.Polite`. **Accessibility Timer Rule:** Extend or suspend auto-dismiss when VoiceOver/TalkBack is active (`AccessibilityManager.getRecommendedTimeoutMillis`).

### 5. Banners
- **Problem / Use / Not:** Persistent, non-blocking screen-level status (Offline mode, Expired payment method, Pending sync error) with 1-2 inline recovery actions. Do NOT use for transient "Copied!" confirmations.
- **Presentation / Gestures / Keyboard:** Pinned cleanly below Top App Bar (pushing scroll content down rather than overlapping it). Compact enough to stay readable when IME opens; persists across navigation until resolved or dismissed.
- **iOS vs. Android / A11y / Verify:** M3 Banner (Elevation Level 1) / iOS subtle grouped status strip. Polite live region; reachable at top of screen reading order; verify zero text clipping at 200% Dynamic Type.

---

## Group B: Action Triggers & Selection Controls

### 6. Floating Action Button (FAB)
- **Problem / Use / Not:** Surfaces the single highest-frequency primary creation action on a screen (Compose, New Task). Do NOT use for destructive actions, do NOT stack multiple competing FABs, and do NOT force a circular Material FAB onto iOS tab-bar screens.
- **Presentation / Gestures:** Bottom-end corner (Level 3, 6 dp elevation); Extended FAB smoothly collapses to icon FAB on downward scroll and expands on upward scroll.
- **Keyboard / Nav / Lifecycle:** Hides cleanly when IME opens or during list multi-select mode; persists state across rotation.
- **iOS vs. Android / A11y / Verify:** **Android primary idiom** (`FloatingActionButton` / `ExtendedFloatingActionButton`); **iOS Level-4 Substitution** replaces FAB with a top-trailing toolbar button (`+` / `square.and.pencil`). Min 56x56 dp with clear `contentDescription`.

### 7. Native Pickers
- **Problem / Use / Not:** Bounded structured selection (quantity, currency, repeat interval). Do NOT use for 500-item unsearchable lists.
- **Presentation / Gestures:** iOS wheel/menu picker with selection haptic ticks per detent; Android M3 Exposed Dropdown or Modal Bottom Sheet radio list.
- **Keyboard / Nav / Lifecycle:** Dismisses software keyboard before opening; Back cancels uncommitted change; restores selection on rotation.
- **iOS vs. Android / A11y / Verify:** SwiftUI `Picker`; Compose `ExposedDropdownMenuBox`; RN `@react-native-picker/picker` or native sheet. Announce `adjustable` value changes cleanly.

### 8. Date and Time Selectors
- **Problem / Use / Not:** Accurate selection of dates, date ranges, or clock times without forcing fragile manual string formatting.
- **Presentation / Gestures / Keyboard:** Graphical calendar or compact wheels (iOS `DatePicker`); M3 `DatePickerDialog` / `TimePicker` with built-in keyboard-entry mode toggle (Android). Closes software keyboard unless user explicitly switches to typed date mode; Back cancels; respects user locale, first day of week, and 12h/24h system clock setting.
- **iOS vs. Android / A11y / Verify:** Native calendar grid navigation in VoiceOver/TalkBack; verify min/max date bounds disable out-of-range dates semantically.

### 9. Segmented Controls
- **Problem / Use / Not:** Switching between 2-4 tightly related modes or sub-views (Day/Week/Month, Map/List). Do NOT use for primary app navigation or >4-5 labels.
- **Presentation / Gestures:** iOS sliding spring pill inside rounded track (supports both tap AND horizontal thumb drag-scrub with selection haptics); Android M3 `SingleChoiceSegmentedButtonRow` (outlined connected segments with checkmark on active segment).
- **Keyboard / Nav / Lifecycle:** Independent of IME; Back does not step through prior segment clicks; active segment survives rotation and restoration.
- **iOS vs. Android / A11y / Verify:** Role `tab` or `radio`, announce `selected`. Verify labels never clip or collide at 150-200% font scale (allow compact wrapping or convert to horizontal scroll chips at AX sizes).

### 10. Native Switches and Selection Controls
- **Problem / Use / Not:** Binary instant-apply settings (**Switch**), multi-select form choices (**Checkbox**), or mutually exclusive form choices (**Radio**). Do NOT use a Switch when the change does not take effect until a separate Save button is pressed (unless unmistakably framed as a form field).
- **Presentation / Gestures:** Frame-0 visual + light haptic response. iOS `UISwitch` stretches its inner white knob horizontally on touch-down before toggling (supports both tap and drag); M3 Switch scales thumb and shows optional check/X icon.
- **Keyboard / Nav / Lifecycle:** Never triggers keyboard; optimistic UI toggle with smooth rollback + Snackbar if remote setting save fails.
- **iOS vs. Android / A11y / Verify:** On iOS, prefer checkmark list rows over square checkboxes (`Toggle` for switches); on Android, use M3 `Switch`, `Checkbox`, `RadioButton`. Min 44 pt / 48 dp touch target; announce `on`/`off`/`checked`.

---

## Group C: Discovery, Lists & Direct Manipulation

### 11. Search Interfaces
- **Problem / Use / Not:** Querying and filtering large datasets (catalogs, messages, settings). Do NOT add a search bar to a 5-item settings screen.
- **Presentation / States:** Support four distinct states cleanly: (1) Inactive search bar (or iOS pull-to-reveal / iOS 26 floating search island), (2) Active empty query showing Recent Searches + Popular Filters (with clear-history control), (3) Debounced typing (~200-300 ms) cancelling stale in-flight requests (`AbortController`/Task cancel) so an older slow response NEVER overwrites newer results!, and (4) Zero-results empty state with `"Clear search"` CTA.
- **Keyboard / Nav / Lifecycle:** Auto-focuses input with `Search` return key; interactive scroll-to-dismiss keyboard while browsing results; **pressing Back from a tapped search result MUST return to the exact active query, filters, and scroll position** rather than resetting Search!
- **iOS vs. Android / A11y / Verify:** SwiftUI `.searchable`; Compose M3 `SearchBar` (with Predictive Back collapse). Debounce polite screen-reader result count announcements (`"14 results found"`).

### 12. Swipe Actions (List Rows)
- **Problem / Use / Not:** Fast one-handed triage on homogeneous list rows (Archive, Pin, Mark Read, Delete). Do NOT make swipe the ONLY way to reach an action.
- **Gestures & Invariants (CRITICAL):**
  - Lock strictly to X-axis past touch slop (`|dx| > |dy| * 1.15`).
  - **Reserve outer 24-32 pt screen edges for OS back gestures** so leading row swipes never hijack iOS edge-swipe back or Android Predictive Back!
  - **Single-Open-Row Invariant:** Opening swipe actions on Row B (or beginning vertical scroll) MUST automatically spring-close Row A!
  - Partial swipe snaps open to reveal action pills; full swipe past threshold (~60-70% row width) expands the primary pill with `.medium` haptic snap and commits on release (with Undo Snackbar for reversible actions, or confirmation for destructive irreversible actions).
- **iOS vs. Android / A11y / Verify:** SwiftUI `.swipeActions`; Compose `SwipeToDismissBox`; RN `ReanimatedSwipeable`. **MUST** mirror every swipe action as an accessibility custom action.

### 13. Pull-to-Refresh
- **Problem / Use / Not:** Explicit user-triggered refresh of dynamic feeds/inboxes. Do NOT attach to static forms or inside drag-to-dismiss modal sheets where downward pull at `offset == 0` belongs to sheet dismissal.
- **Presentation / Gestures / Error Contract:** Active ONLY at `scrollY == 0`. Progressive gesture-linked indicator fill -> `.medium` haptic at threshold -> smooth hold -> non-jarring height collapse. **Error Rule:** If refresh fails (offline/500), keep the existing populated list intact and display a calm non-blocking Snackbar (`"Couldn't refresh — Offline"`) — NEVER replace existing content with a full-screen error view!
- **iOS vs. Android / A11y / Verify:** SwiftUI `.refreshable`; Compose `PullToRefreshBox`; RN `RefreshControl`. Provide an accessible Refresh action for VoiceOver/TalkBack and keyboard users.

### 14. Expandable Content (Accordions)
- **Problem / Use / Not:** Progressive disclosure of optional details (FAQ, order line-items, advanced filters). Do NOT hide mandatory validation errors inside a collapsed accordion (auto-expand any section containing a validation error on submit!).
- **Presentation / Lifecycle:** Animate height with a spatial spring and rotate chevron smoothly; persist expanded IDs across rotation; keep focused child input visible above keyboard.
- **iOS vs. Android / A11y / Verify:** SwiftUI `DisclosureGroup`; Compose `AnimatedVisibility`. Announce `expanded`/`collapsed` state traits.

### 15. Carousels
- **Problem / Use / Not:** Horizontal browsing of visual peer cards inside a vertical feed (photos, featured stories). Do NOT hide critical text workflows or primary actions off-screen in a carousel.
- **Gestures & Geometry:** Strict directional axis lock (`isDirectionalLockEnabled`), velocity-projected snapping (`d = 0.990` on iOS; `HorizontalPager` / `scrollTargetBehavior(.viewAligned)`), peek of the next card to afford scrollability, and consistent card heights so vertical feed below never jumps. Leave leading gutter so edge card swipes never fight OS Back.
- **iOS vs. Android / A11y / Verify:** Preserve active index on resume. Provide accessible page announcements (`"Item 2 of 6"`) and screen-reader swipe/increment controls.

---

## Group D: System Bridges, Permissions & Media

### 16. Native Share Sheets
- **Problem / Use / Not:** Exporting links, files, or text to other apps/contacts. NEVER build a custom HTML grid of hardcoded social icons.
- **Behavior:** Close IME before presenting; delegate to OS (`UIActivityViewController` / `ShareLink` on iOS; `Intent.ACTION_CHOOSER` on Android; `@capacitor/share` / `Share.share` / `navigator.share`) providing Direct Share contacts, AirDrop/Nearby Share, Copy, and rich link previews (`LPLinkMetadata`). Handle user cancellation cleanly without error toasts.

### 17. File Pickers
- **Problem / Use / Not:** Scoped user document selection (PDFs, receipts, CSVs) with zero broad storage permission.
- **Behavior & Lifecycle:** Delegate to `UIDocumentPickerViewController` / `.fileImporter` (iOS) or `ActivityResultContracts.OpenDocument` (Android). **CRITICAL:** Before launching the external picker, persist active form draft and target upload slot to restoration state so Android killing your backgrounded process during file browsing does not lose the destination! Validate file size/MIME type gracefully.

### 18. Camera and Photo Library Flows
- **Problem / Use / Not:** Capturing or selecting photos/videos with minimal privacy friction and zero OOM crashes.
- **Behavior & Lifecycle:** Default to zero-permission OS Photo Picker (`PHPickerViewController` / SwiftUI `PhotosPicker` on iOS; `PickVisualMedia` or Android 16 Embedded Photo Picker on Android). Handle iOS Limited Photo Library gracefully with `"Manage Selected Photos"`. For Camera capture, prime permission contextually, persist temp output file URI before launching external camera activity, normalize EXIF orientation, strip unnecessary GPS EXIF on public uploads, and **downsample off-main-thread to display pixel dimensions before rendering**.

### 19. Permission Prompts
- **Problem / Use / Not:** Requesting OS access (Location, Camera, Microphone, Notifications) at peak trust. NEVER fire permission walls on cold first launch.
- **Behavior:** Show a calm inline card or contextual sheet explaining *exact user benefit* -> fire OS prompt on `"Continue"` -> on Grant, automatically resume the interrupted user action -> on Deny, provide graceful degraded functionality -> on Permanent Deny, offer a clear `"Open Settings"` button and re-check permission status in `scenePhase == .active` / `onResume()`. Support iOS Provisional Notifications and Android unused-app permission auto-revocation cleanly.

### 20. System Notifications
- **Problem / Use / Not:** Timely external re-engagement (messages, deliveries, security alerts) organized into granular Android Notification Channels and grouped iOS threads.
- **Routing Matrix:**
  - *Cold launch from tap:* Synthesize valid parent back-stack (`Home -> Inbox -> Thread 42`) so Back lands on `Inbox`.
  - *Warm launch from background:* Navigate cleanly without duplicating routes; preserve unsaved drafts if possible.
  - *Active foreground:* Suppress redundant banner if user is already viewing `Thread 42`; show subtle non-blocking in-app notification pill if viewing another tab.

---

## Group E: States, Loading & Forms

### 21. Empty States
- **Problem / Use / Not:** Guides users when a view has 0 items instead of rendering a broken blank void.
- **Three Distinct Cases (Never Conflate Them!):**
  1. *First-Use Empty:* Warm explanation of value + 1 primary creation CTA (`"Create First Project"`).
  2. *Filtered / Search Empty:* Explicit message (`"No results for 'cairo' with Active filter"`) + 1-tap `"Clear Filters"` CTA.
  3. *Offline / Error Empty (when no cache exists):* Clear cause + `"Retry"` CTA + automatic recovery when connectivity returns.

### 22. Skeleton Loading
- **Problem / Use / Not:** Preserves spatial stability during an unavoidable cold-empty network fetch (>250 ms). Do NOT show skeletons when cached local data can render immediately on frame 0!
- **Behavior:** Match exact final card/row geometry and aspect ratios (0 px layout jump on cross-fade swap). Keep Back navigation responsive during loading. Use gentle static opacity pulse under Reduced Motion, mark shapes hidden from screen readers, and announce `"Loading"` once politely.

### 23. Progress Indicators
- **Problem / Use / Not:** Shows determinate progress (uploads, multi-step imports, downloads) or inline button spinners (quick submits). Avoid blocking full-screen spinners on routine navigation.
- **Behavior:** Always show determinate percentage/bytes when total size is known; keep button width stable when swapping label for inline spinner; persist upload progress across backgrounding; provide explicit Cancel/Retry on stall.

### 24. Form Controls
- **Full Engineering Specification:** Covered in complete depth in `references/forms-keyboard-and-focus.md` (semantic keyboards, autofill/passkeys, `Next -> Submit` focus chains, iOS numeric accessory bars, non-punitive validation, scroll-to-first-error, multiline auto-grow, and keyboard choreography inside sheets/drawers/full screens).
