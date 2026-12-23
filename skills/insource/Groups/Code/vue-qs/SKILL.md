---
name: vue-qs
state: stable
last_updated_at: 2026/12/17
description: "Type-safe URL query parameters state management for Vue 3 and Nuxt using vue-qs (port of nuqs). Guides setup, parsers, bidirectional binding, Arabic/i18n URL encoding, and critical reactivity traps."
specialized: vue

---

# `vue-qs` Skill

A comprehensive operational guide for managing URL query parameter state in Vue 3 and Nuxt 3/4 using [`vue-qs`](https://github.com/iamsomraj/vue-qs).

Full downloaded official documentation is preserved in this repository at:
`.viber/references/vue-qs/` (guide, options, parsers, adapters, testing, server SSR).

---

## 1. Quick Setup & Framework Adapters

### In Nuxt 3 / 4 (`apps/client`)
Add the module to `nuxt.config.ts`. It automatically registers the Vue Router adapter and auto-imports composables and parsers:

```ts
// nuxt.config.ts
export default defineNuxtConfig({
  modules: ['vue-qs/nuxt'],
  vueQs: {
    // Optional global defaults
    defaultOptions: {
      history: 'replace', // or 'push'
      limitUrlUpdates: { method: 'debounce', timeMs: 250 },
    },
  },
})
```

Auto-imported symbols in Nuxt:
`useQueryState`, `useQueryStates`, `parseAsString`, `parseAsInteger`, `parseAsFloat`, `parseAsBoolean`, `parseAsArrayOf`, `parseAsJson`, `parseAsStringEnum`, `parseAsStringLiteral`, etc.

### In Vue 3 Single Page Apps (`apps/admin`)
Install the plugin with the Vue Router adapter in `main.ts`:

```ts
import { createApp } from 'vue'
import { createVueQs } from 'vue-qs'
import { createVueRouterAdapter } from 'vue-qs/adapters/vue-router'
import App from './App.vue'
import router from './router'

const app = createApp(App)
app.use(router)
app.use(createVueQs({ adapter: createVueRouterAdapter(router) }))
app.mount('#app')
```

---

## 2. Core Composables & The Reactivity Contract

### A. Single Parameter: `useQueryState`
Returns a standard **writable `Ref<T>`**. Mutate and read using `.value`:

```ts
import { useQueryState, parseAsString, parseAsInteger } from 'vue-qs'

// Bound to ?search=... with default empty string
const search = useQueryState('search', parseAsString.withDefault(''))

// Bound to ?page=... with integer validation and default 1
const page = useQueryState('page', parseAsInteger.withDefault(1))

// In script:
search.value = 'laptop'
page.value = 2

// In template:
// <input v-model="search" />
// <button @click="page++">Next</button>
```

### B. Multiple Parameters: `useQueryStates`
Returns a **`reactive` object** (`reactive({ ... })`). Read and mutate properties **directly on the object without `.value`**:

```ts
import { useQueryStates, parseAsStringEnum, parseAsInteger } from 'vue-qs'

const filters = useQueryStates({
  dir: parseAsStringEnum(['rtl', 'ltr'] as const).withDefault('rtl'),
  lang: parseAsStringEnum(['ar', 'en'] as const).withDefault('ar'),
  page: parseAsInteger.withDefault(1),
})

// Correct usage in script:
filters.dir = 'ltr'
filters.lang = 'en'
filters.page = 3

// Correct usage in template:
// <button @click="filters.dir = 'rtl'">RTL</button>
// <div>Current: {{ filters.lang }}</div>
```

---

## 3. 🚨 CRITICAL MISTAKE / REACTIVITY TRAP (DO NOT REPEAT)

### The Mistake: Destructuring `useQueryStates`
In Vue, destructuring a `reactive` object strips its reactivity proxy:

```ts
// ❌ WRONG: Destructuring breaks Vue's reactivity proxy!
const { lang, dir } = useQueryStates({
  lang: parseAsStringEnum(['ar', 'en'] as const).withDefault('ar'),
  dir: parseAsStringEnum(['rtl', 'ltr'] as const).withDefault('rtl'),
})

// ❌ WRONG: Causes "TypeError: Cannot create property 'value' on string 'ar'"
lang.value = 'en'

// ❌ WRONG: Reassigns a local const variable, does NOT update the URL
dir = 'ltr'
```

### The Correct Pattern:
Always preserve the object reference:
```ts
// ✅ CORRECT: Keep the reactive object intact
const settings = useQueryStates({
  lang: parseAsStringEnum(['ar', 'en'] as const).withDefault('ar'),
  dir: parseAsStringEnum(['rtl', 'ltr'] as const).withDefault('rtl'),
})

// ✅ Mutate properties directly:
settings.lang = 'en'
settings.dir = 'ltr'

// (Alternative if individual refs are strictly required):
import { toRefs } from 'vue'
const { lang, dir } = toRefs(settings)
lang.value = 'en' // Now works as a Ref
```

---

## 4. Built-in Parsers & Examples

| Type | Parser | Example URL Representation |
|---|---|---|
| **String** | `parseAsString.withDefault('')` | `?q=shoes` |
| **Integer** | `parseAsInteger.withDefault(1)` | `?page=2` |
| **Float** | `parseAsFloat.withDefault(0.0)` | `?minPrice=19.99` |
| **Boolean** | `parseAsBoolean.withDefault(false)` | `?inStock=true` |
| **String Enum** | `parseAsStringEnum(['ar', 'en'] as const)` | `?lang=ar` |
| **Array of Strings** | `parseAsArrayOf(parseAsString)` | `?tags=shoes,clothing,sale` |
| **JSON Object** | `parseAsJson<{ min: number; max: number }>()` | `?range={"min":10,"max":100}` |
| **ISO Date** | `parseAsIsoDate` | `?from=2026-11-24` |

---

## 5. Arabic & Unicode Query Handling

`vue-qs` handles Unicode without custom encoders. Both **Arabic keys** and **Arabic values** are supported natively:

```ts
// Arabic Key and Value:
const categoryAr = useQueryState('الفئة', parseAsString.withDefault('الكل'))
categoryAr.value = 'ملابس_رياضية'
// URL becomes: ?الفئة=ملابس_رياضية

// Arabic Array of Tags:
const tagsAr = useQueryState('الوسوم', parseAsArrayOf(parseAsString).withDefault([]))
tagsAr.value = ['تخفيضات', 'شحن_مجاني']
// URL becomes: ?الوسوم=تخفيضات,شحن_مجاني
```

---

## 6. Options & URL Update Control

Pass options per update or in the parser:
```ts
// Debounce typing (e.g. search box)
const search = useQueryState('q', parseAsString.withOptions({
  limitUrlUpdates: { method: 'debounce', timeMs: 300 },
  history: 'replace', // Don't push 50 history entries while typing
}))

// Instant navigation on selection
function selectCategory(cat: string) {
  category.value = cat // uses default options
}
```

---

## 7. Testing in Unit / Headless Environments

In Vitest or Playwright tests, use `createTestingAdapter`:

```ts
import { createApp } from 'vue'
import { createVueQs, useQueryState, parseAsString } from 'vue-qs'
import { createTestingAdapter } from 'vue-qs/adapters/testing'

const adapter = createTestingAdapter({
  searchParams: '?lang=ar&search=test',
  hasMemory: true, // keeps state in memory across updates
  onUrlUpdate: (event) => {
    console.log(event.queryString) // ?lang=en
  }
})

const app = createApp(MyComponent)
app.use(createVueQs({ adapter }))
```

*(Note for Node/Bun headless: Ensure `window`, `document`, and `SVGElement` are initialized via `happy-dom` before mounting components).*

