// eslint.layers.mjs : the one-way layer rule for a TypeScript/JavaScript project (ESLint 9 flat config).
// A file may import only from layers BELOW its own directory. Replace the directory names with yours.
//   import layers from "./eslint.layers.mjs";  export default [ ...yourConfig, ...layers ];
const up = (...dirs) => ({
  patterns: [{
    group: dirs.flatMap((d) => [`**/${d}`, `**/${d}/**`]),
    message: "Bugfree: a lower layer must not import a higher one (conventions < primitives < shorthands < business).",
  }],
});

export default [
  { files: ["**/conventions/**/*.{ts,js}"],  rules: { "no-restricted-imports": ["error", up("primitives", "shorthands", "business")] } },
  { files: ["**/primitives/**/*.{ts,js}"],   rules: { "no-restricted-imports": ["error", up("shorthands", "business")] } },
  { files: ["**/shorthands/**/*.{ts,js}"],   rules: { "no-restricted-imports": ["error", up("business")] } },
];
