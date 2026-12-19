# Domain Expansion: UI, Frontend & Visual Fidelity

Load this module when the user's request involves pages, components, landing pages, design migrations, themes, responsive layouts, animations, SEO, accessibility, or frontend performance. Select only the sub-areas relevant to the task.

## 1. Visual Fidelity & Design System
- Match layout hierarchy, section ordering, typography scale, font weights, color tokens, backgrounds, gradients, borders, shadows, radii, spacing/padding/margins, and component dimensions.
- Respect existing design tokens and component layers; avoid arbitrary magic values when a token exists.
- Preserve both **dark and light themes** with proper contrast and surface hierarchy.

## 2. Responsive & Multi-Device Matrix
Verify layouts across breakpoints and orientations (never assume desktop alone is sufficient):
- Small mobile phones and large mobile phones.
- Tablets and large tablets.
- Standard desktop and wide desktop screens.
- Portrait and landscape orientations.
- Check hero composition, navigation adaptation, text wrapping, grid reflow, image framing, CTA placement, footer layout, and absence of horizontal overflow or clipping.

## 3. Localization (i18n) & RTL / LTR
- Use the project's real localization system — never hardcode user-visible strings or produce mixed-language UI.
- Implement RTL and LTR structurally at the layout level (prefer logical CSS properties like `margin-inline`, `padding-inline`, `inset-inline`).
- Handle **directional vs. non-directional icons** intentionally: flip directional navigation/flow icons (arrows, chevrons, back buttons) in RTL; do **not** blindly mirror non-directional icons (checkmarks, clocks, brand marks, media controls).
- Format numbers, currencies, dates, and plurals according to active locale.

## 4. Interaction States & Motion
- Implement real **loading (skeleton/spinner)**, **empty**, **success**, and **error** states for every dynamic surface.
- Deliver purposeful, native-feeling transitions, gestures, and micro-interactions — never janky layout jumps.
- Respect `prefers-reduced-motion`.

## 5. Accessibility (WCAG 2.2 AA)
Treat accessibility as a core requirement, not an afterthought:
- Semantic HTML landmarks and valid heading hierarchy.
- Full keyboard navigation and clearly visible focus indicators.
- Meaningful accessible names, `aria-*` roles/states/properties, and screen-reader announcements (including RTL/Arabic screen-reader behavior where applicable).
- Sufficient color contrast across all themes.
- Proper focus trapping and return-focus management for modals, dialogs, drawers, bottom sheets, menus, and popovers.
- Adequate mobile touch target sizes, associated form labels/instructions/errors, and text alternatives or summaries for charts and visual data.
- Never assume a third-party component is accessible out of the box — configure and verify it.

## 6. SEO & Visibility (When Applicable to Web Routes)
- Page title, meta description, canonical URL, Open Graph, and social sharing metadata.
- Structured data (JSON-LD) only where valid and appropriate.
- Accurate language/locale (`lang`, `hreflang`) metadata and image `alt` text.
- **Public vs. private indexing discipline:** Respect route visibility policies. Never accidentally make private/authenticated workspaces indexable or expose user data in metadata.
- Avoid duplicate or conflicting metadata tags.

## 7. Performance & Initial Loading
- Minimize initial JavaScript payload and render-blocking CSS.
- Optimize font loading, image formats/dimensions, and lazy-load below-the-fold media.
- Prevent Cumulative Layout Shift (CLS) with explicit media/container dimensions.
- Prefer server rendering / static generation where appropriate; avoid unnecessary client hydration, duplicate bundles, expensive startup work, or redundant initial API requests.
- Keep third-party scripts isolated and minimal. Measure actual load/render metrics rather than assuming speed.

## 8. Assets & Media Hygiene
- Organize and name assets consistently following the project's media pipeline.
- Process/crop sprites, avatars, or icons accurately.
- Where required illustrations do not yet exist, provide clean intentional fallbacks (and generation prompts/inventory notes if requested) without blocking functional delivery.

## 9. Styling Quality & Linting
- Inspect and obey the project's stylesheet linter (e.g., Stylelint) and CSS architecture.
- Keep selectors low-specificity, modular, and scoped; prevent styles from leaking across separate apps or frameworks (e.g., marketing vs. app UI).
- Remove unused styles; never disable lint rules to force a pass.
