// Softarc Sheriff (TypeScript) - Screaming Component Encapsulation & Dependency Rules
// Install: bun add -d @softarc/sheriff-core @softarc/eslint-plugin-sheriff
// Run CLI: bunx sheriff verify
import { noDependencies, sameTag, SheriffConfig } from "@softarc/sheriff-core";

export const config: SheriffConfig = {
  entryFile: "public.ts",
  enableBarrelLess: false,
  modules: {
    "src/shared/kernel": ["type:shared-kernel"],
    "src/plugins/<plugin>": ["type:plugin", "plugin:<plugin>"],
    "src/delivery/<surface>": ["type:delivery"],
    "src/main": ["type:main"],
    "src/<component>": ["type:component", "component:<component>"],
  },
  depRules: {
    "type:shared-kernel": noDependencies,
    "type:component": [sameTag, "type:shared-kernel"],
    "type:plugin": ["type:component", "type:shared-kernel"],
    "type:delivery": ["type:component", "type:shared-kernel"],
    "type:main": ["type:component", "type:plugin", "type:delivery", "type:shared-kernel"],
  },
};
