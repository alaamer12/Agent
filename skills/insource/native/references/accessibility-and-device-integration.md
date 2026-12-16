# Accessibility and Deep Device Integration

Accessibility is a core structural property of every mobile component and workflow, not a post-launch QA pass. Designing accessibility into primitives simultaneously improves one-handed usability, sunlight legibility, external keyboard workflows, foldable ergonomics, and RTL markets.

---

## 1. Screen Readers: VoiceOver (iOS) and TalkBack (Android)

- **Labels, Values, and Hints:** Write concise localized labels (`"Close"`, `"Archive"`, `"Favorite"`) without embedding the role word (`"Close button"` causes VoiceOver to speak `"Close button, button"`!). Put dynamic state in `value` (`"75%"`, `"3 of 12"`, `"On"`), and use `hint` sparingly only when outcome is non-obvious.
- **Semantic Roles & Heading Navigation:** Declare true traits (`button`, `header`, `link`, `selected`, `adjustable`, `image`, `searchField`, `tab`). Marking section titles as `header` lets VoiceOver/TalkBack users jump sections via the rotor/granularity menu.
- **Group Composite Rows:** Combine multi-line cards/rows (avatar + sender + time + subject + preview) into **one semantic element** (`accessibilityElement(children: .combine)` / Compose `Modifier.semantics(mergeDescendants = true)`) so screen-reader users swipe once per card instead of five times.
- **Custom Actions for Gesture-Only Controls (MANDATORY):** Mirror every swipe-row action, long-press context action, and drag-reorder action via `accessibilityAction` / `UIAccessibilityCustomAction` (iOS), Compose `customActions`, or RN `accessibilityActions`.
- **Hide Decorative Chrome:** Mark decorative icons, dividers, and skeleton boxes hidden (`accessibilityHidden(true)` / `contentDescription = null` / `importantForAccessibility="no"`).
- **Focus Order, Modal Trapping & Live Announcements:**
  - Traverse strictly top-to-bottom, start-to-end (mirroring automatically in RTL).
  - Modal Bottom Sheets, Modal Drawers, Dialogs, Action Sheets, and Popovers MUST trap focus (`accessibilityViewIsModal = true` / Compose modal semantics), focus the modal heading on open, and **restore focus deterministically to the triggering element on close**.
  - Announce async changes politely (`UIAccessibility.post(.announcement, argument:)` / `LiveRegionMode.Polite`): submit validation errors, debounced search result counts, Snackbars, and offline/online status. Honor system AT timeout (`AccessibilityManager.getRecommendedTimeoutMillis`) so actionable Snackbars never vanish before AT users can reach Undo.

---

## 2. Physical, Visual, and Sensory Accommodations

| Requirement | iOS Contract | Android Contract | Verification Gate |
|---|---|---|---|
| **Touch Target Size** | Minimum **44 x 44 pt** interactive hit area (expand invisibly via hit-slop if glyph is smaller). | Minimum **48 x 48 dp** (`minimumInteractiveComponentSize()`). | >= 8 pt/dp clearance between adjacent targets. |
| **Dynamic Text Scaling** | **Dynamic Type** (`UIFontMetrics`, `@ScaledMetric`) across standard + AX1-AX5 (~200%+). | **Non-linear `sp` scaling** (Android 14+ up to 200%). | At >= 140% scale, **reflow horizontal rows into stacked vertical columns** with zero single-line truncation. |
| **Contrast & Transparency** | WCAG AA (**4.5:1** body, **3:1** large/UI). Honor Increase Contrast, Reduce Transparency, and iOS 26.1+ Tinted Liquid Glass. | WCAG AA across Light, Dark, and **Material You Dynamic Color** palettes. | Verify floating translucent chrome over bright photos AND busy lists with Reduce Transparency ON & OFF. |
| **Reduced Motion** | `accessibilityReduceMotion` | `ANIMATOR_DURATION_SCALE == 0` / `prefers-reduced-motion` | Swap slides/zooms/parallax/bounces for 150-200 ms cross-dissolves; stop continuous shimmers. |
| **Color Independence & Bold Text** | Honor Differentiate Without Color + Bold Text. | Never signal error, status, or active tab by color alone. | Pair color with icon, shape, underline, or text label. |

---

## 3. Hardware Keyboards, Orientation, Foldables, Safe Areas & Dark Mode

- **External Keyboards & Switch Control:** Full `Tab`/`Shift+Tab`/Arrow traversal with clearly visible focus rings (`:focus-visible`), `Enter`/`Space` activation, `Esc` to dismiss top modal/sheet/drawer (respecting dirty-form guards), and platform shortcuts (`Cmd+K`/`Ctrl+K` Search, `Cmd+Z` Undo).
- **Orientation, Foldables & Android 16 `sw600dp+` Mandate (`[Official Platform]`):** Never lose scroll anchor, open sheet, or form text on rotation. On Android 16 (`targetSdk 36`), displays with `sw600dp+` ignore portrait/aspect locks (excluding games) — adapt navigation cleanly via `WindowSizeClass` / `horizontalSizeClass`: Compact (<600 dp: Bottom Tabs + Modal Sheets) -> Medium (600-840 dp: Navigation Rail + Side Sheet) -> Expanded (>=840 dp: Permanent Drawer / `NavigationSplitView` two-pane). Detect foldable hinge geometry (`FoldingFeature`) so dialogs and media controls never straddle the physical crease.
- **Notches, Dynamic Island & Edge-to-Edge Safe Areas:** Bleed backgrounds, maps, and scrollable feeds edge-to-edge behind transparent system bars; pad interactive chrome via `safeAreaInsets` / `WindowInsets.safeDrawing` / `env(safe-area-inset-*)` with `viewport-fit=cover`. Toggle status-bar icon contrast (`isAppearanceLightStatusBars` / `statusBarStyle`) dynamically against underlying header luminance.
- **Dark Mode Depth:** Use elevated semantic grays on iOS (`systemBackground` `#000` -> `secondarySystemBackground` `#1C1C1E` -> `tertiarySystemBackground` `#2C2C2E`) and tonal elevation surfaces on Android M3 (higher elevation slightly lighter). Default to System Auto with optional user override.

---

## 4. True Right-to-Left (RTL) & BiDi Engineering (Arabic / Hebrew / Persian)

1. **Logical Properties Exclusively:** Use `leading`/`trailing` (iOS), `start`/`end` (Android), `EdgeInsetsDirectional` (Flutter), and `inset-inline-start` / `padding-inline-end` (CSS). Ban hardcoded `left`/`right` for layout flow.
2. **Directional Navigation & Gesture Mirroring:** Back chevrons/arrows point **right**; hierarchical push enters from the **left**; iOS interactive edge-swipe back moves to the **right edge**; drawers slide from the **right**; sliders and row swipes mirror.
3. **Icon Mirroring Rules:** **Mirror** arrows, chevrons, reply/forward, list bullets, text-align, drawers. **NEVER mirror** play/pause buttons, media playback timelines, clocks, checkmarks, brand logos, photos, phone numbers, or equations.
4. **BiDi Text & Arabic Typography:** Wrap embedded LTR tokens (URLs, emails, phone numbers, OTPs) with Unicode BiDi isolation (`\u2068...\u2069` / `dir="auto"`) so punctuation never jumps. Reserve generous line height (`1.45-1.6`) so Arabic diacritics (harakat/tashkeel) and stacked glyphs never clip.

---

## 5. Permissions, Native Pickers & Clipboard Privacy

- Prime permissions contextually right when the user invokes the feature; never ambush on cold launch; handle Denied, Permanently Denied ("Open Settings" + re-check on resume), iOS Limited Photo Access, and Android auto-revocation cleanly.
- Default to zero-permission OS pickers (`PHPickerViewController`, Android `PickVisualMedia` / Android 16 Embedded Photo Picker, `OpenDocument` / `.fileImporter`).
- Never auto-read the clipboard on foregrounding (triggers iOS privacy paste banners); read only upon explicit Paste action or `UIPasteControl`.

---

## 6. Authoritative Sources

- Apple HIG Accessibility & Right to Left: https://developer.apple.com/design/human-interface-guidelines/accessibility | https://developer.apple.com/design/human-interface-guidelines/right-to-left
- Android Compose Accessibility: https://developer.android.com/develop/ui/compose/accessibility
- Android 16 Adaptive Large Screens (`sw600dp+`): https://developer.android.com/about/versions/16/behavior-changes-16
- Android Photo Picker: https://developer.android.com/training/data-storage/shared/photopicker
