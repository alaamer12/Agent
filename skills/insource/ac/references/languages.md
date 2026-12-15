# Mechanisms by language family

**Standing note:** every mechanism here is an *example* to reason from, written `[like this]`. The project's own idiom comes
first; a hybrid, or a mechanism not listed, is always acceptable. Do not add a dependency or a pattern the project does not
already use unless asked.

Families (after the usual quadrants): **dynamic / scripted** (e.g. Python, Ruby, JavaScript) · **managed, statically typed**
(e.g. TypeScript, C#, Java, Kotlin, Swift) · **systems / compiled** (e.g. Go, Rust, C, C++) · **functional** (e.g. Elixir,
Clojure, Haskell, OCaml) · **data, config, markup, docs** (e.g. SQL, YAML/JSON, CSS, Markdown).

| move | dynamic / scripted | managed, typed | systems / compiled | functional | data / config / docs |
|---|---|---|---|---|---|
| **AC-2** named parameter | `[module constants]` · `[Enum]` · `[settings object]` | `[const module]` · `[options pattern]` · `[static final]` | `[const]` · `[typed constants]` · `[config struct]` | `[module attribute]` · `[config map]` | `[design tokens]` · `[custom properties]` · `[YAML anchors]` · `[a thresholds table]` |
| **AC-3** vocabulary + attributes | `[dict of records]` · `[Enum with attributes]` | `[union type + lookup table]` · `[enum with fields]` · `[strategy objects]` | `[map of structs]` · `[trait + enum]` | `[map of option → attributes]` · `[pattern-matched clauses over one table]` | `[one table of options and meanings]` |
| **AC-4** parametrizable duplicate | `[function with keyword arguments]` · `[decorator]` | `[function with an options object]` · `[generic]` · `[template method]` | `[function with a params struct + defaults]` · `[generic fn]` | `[function with an options list/map]` · `[higher-order function]` | `[template with placeholders]` · `[include / partial]` |
| **AC-5** shared shape | `[dataclass / schema model]` · `[TypedDict]` | `[shared type]` · `[derived types]` · `[base record]` | `[embedded struct]` · `[shared trait]` | `[shared struct / type spec]` | `[schema reference]` · `[one entity document]` |
| **AC-6** base + overrides | `[layered settings]` · `[merge of dicts]` | `[profiles]` · `[options layering]` | `[config layering]` · `[builder with defaults]` | `[Map.merge over defaults]` · `[config providers]` | `[YAML merge keys]` · `[extends]` · `[Helm values]` · `[theme variables]` |
| **AC-7** component / style system | `[template macros]` · `[partials]` | `[component with props / slots]` · `[view components]` | `[templates]` · `[widgets with parameters]` | `[function components]` · `[templates]` | `[tokens]` · `[utility classes]` · `[partials]` |
| **AC-8** message catalog | `[catalog dict keyed by code]` · `[gettext]` | `[resource bundles]` · `[i18n catalog]` | `[message table]` · `[bundles]` | `[map keyed by code]` · `[gettext]` | `[a message table keyed by state]` |
| **AC-9** name registry | `[constants module]` · `[Enum]` | `[route / event enum]` · `[typed keys]` | `[const block]` · `[consts]` | `[module of names]` | `[one parameter table cited by pages]` |
| **AC-11** derived content | `[generated docs]` · `[scripts]` | `[annotation processors]` · `[generated types]` | `[code generation step]` · `[build scripts]` | `[macros]` · `[generated docs]` | `[index generated from front matter]` · `[schema-generated pages]` |
| **AC-13** test setup | `[fixtures]` · `[parametrized tests]` | `[builders]` · `[parameterized tests]` | `[table-driven tests]` · `[helpers]` | `[property-based generators]` · `[shared setup]` | n/a |
| **AC-14** layer split | `[policy vs mechanism modules]` | `[domain vs infrastructure]` · `[interface vs implementation]` | `[traits / interfaces vs impl]` | `[pure core vs effects at the edge]` | `[definition doc vs usage doc]` |

## When more than one mechanism fits

State the trade-off and let the project's conventions (or the user) decide; for a vocabulary with per-option attributes, for example:
`[table-driven lookup]` (data-like, trivial to extend, weak when behaviour, not just values, differs per option) vs
`[polymorphism / strategy objects]` (behaviour differs per option; more indirection and more files) vs
`[a dispatch map of functions]` (a middle ground; behaviour is explicit, option set stays in one place). The right answer may
be a combination (a table for the attributes, a function only for the one option that behaves differently).

## Docs-specific forms of reference

A relative link with an anchor · an include or snippet mechanism if the docs system has one · a plain "see <owner> §<section>".
Use whichever the docs already use.
