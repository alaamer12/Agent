// eslint.bugfree.mjs : JavaScript/TypeScript enforcement (ESLint 9 flat config).
// Flat-config. Import and spread into your main config:
//   import bugfree from "./eslint.bugfree.mjs";  export default [ ...yourConfig, ...bugfree ];
//
// Strategy: ban selected raw operations everywhere, allow them in owner folders.
// Start at "warn" to measure, ratchet to "error" folder by folder.
// Escape hatch (grep-able, review these): `// eslint-disable-next-line no-restricted-syntax -- bugfree-allow: <reason>`
// ADAPT: OWNER_GLOBS to the project's helper folders; trim the rules to the categories
// that have actually bitten the project.

const OWNER_GLOBS = [   // the helper package: one directory per layer
  "**/conventions/**",
  "**/primitives/**",
  "**/shorthands/**",
  "**/business/**",
  "**/*.test.*",
];

const SEVERITY = "warn"; // change to "error" when the migration of a folder is complete

const msg = (what, use) => `Bugfree: ${what}. Use ${use} (see CONTRACTS.md). If truly legitimate: // eslint-disable-next-line <rule> -- bugfree-allow: <reason>`;

const restrictedSyntax = [
  {
    selector: "CallExpression[callee.property.name='toLowerCase']",
    message: msg("inline toLowerCase", "normalizeText (matching) or a display-casing helper"),
  },
  {
    selector: "CallExpression[callee.property.name='toUpperCase']",
    message: msg("inline toUpperCase", "a display-casing helper"),
  },
  {
    selector: "CallExpression[callee.property.name='trim']",
    message: msg("inline trim", "trimText / normalizeText / isBlank"),
  },
  {
    selector: "CallExpression[callee.property.name='toFixed']",
    message: msg("inline toFixed", "formatDecimal / a business formatter"),
  },
  {
    selector: "CallExpression[callee.property.name='toLocaleString']",
    message: msg("inline toLocaleString", "formatNumber / formatDecimal / formatTimestamp"),
  },
  {
    selector: "NewExpression[callee.object.name='Intl'][callee.property.name='NumberFormat']",
    message: msg("inline Intl.NumberFormat", "the shared formatters"),
  },
  {
    selector: "LogicalExpression[operator='??'][right.value='\u2014'], LogicalExpression[operator='||'][right.value='-']",
    message: msg("inline missing-value glyph", "UNKNOWN via a formatter"),
  },
];

const restrictedGlobals = [
  { name: "parseFloat", message: msg("parseFloat accepts trailing junk", "toNumber") },
  { name: "parseInt", message: msg("parseInt accepts trailing junk and needs a radix", "toNumber") },
];

const restrictedProperties = [
  { object: "Number", property: "parseFloat", message: msg("Number.parseFloat", "toNumber") },
  { object: "Number", property: "parseInt", message: msg("Number.parseInt", "toNumber") },
  { object: "Date", property: "parse", message: msg("Date.parse", "the date helpers (parse + skew + invalid handling)") },
  { object: "Date", property: "now", message: msg("Date.now", "an injected `now` / clock provider") },
];

export default [
  {
    files: ["**/*.{js,jsx,ts,tsx,vue}"],
    ignores: OWNER_GLOBS,
    rules: {
      "no-restricted-syntax": [SEVERITY, ...restrictedSyntax],
      "no-restricted-globals": [SEVERITY, ...restrictedGlobals],
      "no-restricted-properties": [SEVERITY, ...restrictedProperties],
    },
  },
];
