# Platform targeting: web, mobile, desktop

The same feature often ships on several platforms (web, iOS, Android, macOS, Windows, Linux, a CLI, a backend). Flags behave very differently on each, because **what you can still change after release differs**: a web deploy replaces code for everyone in minutes; an installed app or desktop build stays exactly as shipped until the user updates, and old versions linger for months or years.

## Contents
- Three questions to answer first
- How platforms differ
- Targeting model: one flag, platform in the context
- Capability beats version; compose the decision
- Platform claims are not security
- Mobile specifics
- Desktop specifics (macOS, Windows, Linux)
- Web specifics
- Platform difference: capability vs product decision
- Consistency across platforms and launch order
- Closing (hard-off) per platform
- Retiring a flag that clients evaluate
- Testing per platform
- Recording it in the dossier

## Three questions to answer first

1. **Scope:** on which platforms does the feature exist at all, and which are in this change? (`platforms:` in the dossier front matter.)
2. **Delivery:** how does each platform *receive* the decision (server-evaluated per request, SDK with cached values, bundled config) and how fast must a change propagate?
3. **Reversibility:** for each platform, which *already-shipped* builds contain the feature code, and what can you still do to them? (This fills the dossier's Platform matrix.)

If you cannot answer 3 for a platform, you do not yet know how to close the feature there.

## How platforms differ

| | Web | Mobile (iOS, Android) | Desktop (macOS, Windows, Linux) | Backend / API |
|---|---|---|---|---|
| Update path | Deploy; users get it on next load (long-lived tabs and cached bundles lag) | Store review, then user updates; no binary rollback | Auto-updater or installer; enterprise-managed fleets lag; channels (stable/beta) | Deploy; mixed versions during rollout |
| Old versions | Hours to days | Months to years; every shipped version still evaluates flags | Weeks to years | Minutes (rolling) |
| Flag delivery | Server-evaluated, or SDK + bootstrapped value | SDK with local cache; works offline | SDK with local cache; may be offline for long periods | Evaluate per request |
| Kill-switch speed | Seconds | Seconds if connected and the SDK refreshes; otherwise next launch | Same as mobile | Seconds |
| Code removal | Instant at deploy | Only in the **next** build; installed builds keep the code | Only in the next build | Instant at deploy |
| Typical leak | Bundle, flag payload | Binary strings, manifests, entitlements, store metadata, local cache | Local config files, devtools, installer contents | API still reachable |

## Targeting model: one flag, platform in the context

**Default: one flag key per feature decision, and platform is an attribute of the evaluation context.** The rules (percentage, per-platform overrides, minimum version) live in the flag service or config, not in forked keys scattered through code.

Context attributes worth passing on every evaluation:

- `platform` (`web`, `ios`, `android`, `macos`, `windows`, `linux`, `server`)
- `app_version` / build number, `channel` (stable, beta, internal), `os_version`, `arch`, `device_class`, `locale`
- Stable identity for bucketing: `user_id` when signed in (sticky across devices), otherwise a persisted `device_id`

```json
{ "key": "onboarding.new-flow",
  "rules": [
    { "if": { "platform": "ios",     "app_version": ">=6.12.0" }, "percent": 25 },
    { "if": { "platform": "web" },                                "percent": 100 },
    { "if": { "platform": "android" },                             "percent": 0 }
  ],
  "default": false }
```

```ts
// client builds the context once, the server (or SDK) evaluates it
const ctx = { userId, platform: "ios", appVersion: "6.12.1", channel: "stable", osVersion: "18.2" };
const on = await isEnabled("onboarding.new-flow", ctx);   // safe default compiled into this binary: false
```

**When to split into separate keys** (`onboarding.new-flow.web`, `.ios`): only when the platforms ship **different implementations on independent schedules** and you need independent owners, review dates, and retirement. Share a prefix, and give each its own dossier row set or dossier. Do not make one platform's flag depend on another's: cross-platform flag dependencies are unsupported in some tools and always hard to reason about. Coordinate launch order in the rollout plan instead.

## Capability beats version; compose the decision

Gating on `app_version >= X` is fragile (semver parsing, hotfix branches, builds that cherry-pick). Prefer **capability negotiation**: the client reports what it can do (`capabilities: ["export_v2"]`), and the server enables the feature only for clients that declare it. Use a version rule as a coarse fallback.

The decision is always a conjunction:

```
enabled = server supports it  AND  client build supports it (capability/version)  AND  flag targeting says on  AND  user is entitled
```

A flag that is "on" for a client whose binary lacks the feature must produce *nothing* (not an error): missing, unknown or unparsable version → safe default.

## Platform claims are not security

`platform`, `app_version` and `channel` come from the client; they can be spoofed. Use them for rollout, compatibility and UX targeting, never to grant access. Anything sensitive is decided from server-known facts (account, entitlement, tenant) and enforced server-side. A local override (debug menu, config file, env var) may force a flag only in development builds, never in production builds, and never for a server-enforced feature.

## Mobile specifics

1. **Ship the kill switch with the feature.** A binary cannot be rolled back. A flag check added in version N+1 does nothing for installed version N. The first build that contains the feature must already contain the flag check, with the feature dark (safe default off).
2. **The default is compiled in.** It cannot be changed after release, so choose it with the worst case in mind: first launch, no network, provider failure. For a release flag it is *off*; for a kill switch on healthy functionality it is *on*.
3. **Cache last-known values** with a TTL; refresh at launch and on foreground; define what happens when the cache is stale and the network is down (usually: keep last known value up to a limit, then fall back to the safe default).
4. **Propagation is best-effort.** Persistent streaming connections die in the background (OS limits). Combine polling on launch/foreground with push-triggered refresh for urgent kill switches, and state the realistic latency in the dossier. Don't promise "instant" for devices that are offline.
5. **Old versions never stop evaluating.** Every shipped build keeps asking about its flags. A flag referenced by a two-year-old build is still live infrastructure. See "Retiring a flag that clients evaluate".
6. **Pair flags with store-level staged rollouts** (phased release / staged rollout) for the *binary* risk; use flags for the *feature* risk. They address different failures.
7. **Native manifests and metadata are part of the surface.** Permission strings, entitlements, background modes, URL schemes/universal links/app links, push categories, widgets/extensions, privacy declarations, store listing text and screenshots. A feature that is flagged off but still declares a permission or collects data in the binary can trigger store review questions and mismatched privacy disclosures. For hard-off, remove these in the next build and record them as inventory rows.
8. **Degrade gracefully when the server says "gone".** If an old client calls an endpoint that is now 404/410 (feature closed server-side), the app must not crash or loop: show nothing or a neutral state. Test old-build behavior against the closed server.
9. **Force-upgrade is a last resort,** not a flag substitute. If you must drop an old contract, announce a minimum supported version via a flag/config the old builds already understand.

## Desktop specifics (macOS, Windows, Linux)

1. **OS and arch are targeting attributes** (`os`, `os_version`, `arch`), and per-OS builds may differ. Treat each OS as a platform row in the matrix when the code differs.
2. **Updater and channels.** Auto-update may be disabled, delayed, or controlled by an enterprise admin (MSI/pkg deployments, MDM). Assume a long tail of old builds. Use release channels (internal, beta, stable) as an additional targeting dimension and rollout stage.
3. **Offline for long periods** is normal: cache last-known flags with a TTL and a documented fallback.
4. **Local state is inspectable.** Flag caches, config files and devtools are readable and editable by the user. Same rule as above: local state never grants access to a server-enforced feature.
5. **Process boundaries (Electron/Tauri/native):** evaluate in the trusted process (main/backend) and pass only needed values to the UI layer; do not ship the whole flag set to the renderer.
6. **Signing, notarization, installers and store packaging** (Mac App Store, Microsoft Store, direct download) are part of the release path: a hard-off that needs a rebuild also needs a re-sign and re-publish; record this in "Reopen needs a release?".
7. **OS differences are not always flag material.** If Windows lacks an API that macOS has, that's a capability check (see next section), not a product flag.

## Web specifics

- Evaluate server-side where possible, bootstrap the value into the first response to avoid flicker, and don't ship all flags to the browser.
- If code must not reach unentitled browsers, exclude it at build time or serve it as a separately delivered chunk to entitled sessions.
- **Stale clients:** long-lived SPA tabs, service workers, PWAs and CDN caches keep serving old bundles after a deploy. Version your API, tolerate old clients, and purge caches when a feature closes.
- Browser and device differences (Safari vs Chromium, mobile web) are usually capability checks; reserve flags for product decisions.

## Platform difference: capability vs product decision

- **Capability** ("this OS/browser/device can't do it") → feature detection or a platform guard in code, always on, not a flag. It never gets "rolled out".
- **Product decision** ("we want it on iOS first") → a flag with platform targeting, with an owner and end date.

Conflating them creates permanent flags that really encode platform limits. Conversely, don't hard-code "iOS only" into code when it's a launch-order decision that will change.

**Compile-time vs runtime per platform.** Native code can use conditional compilation (`#if os(...)`, Gradle flavors/source sets, build configurations) for code or resources that must not exist in some builds (a platform that lacks the capability, or a closed feature that must not ship). That's a build-time exclusion: it can't be flipped remotely. Use it for "must not ship", and a runtime flag for "may be on or off".

## Consistency across platforms and launch order

- **Sticky bucketing by user id**, not device id, when the user is signed in, so a user in the 10% sees the feature on both web and phone. Anonymous traffic buckets by a persisted device id and may differ across devices; say so.
- **Order for a coordinated launch:** backend capability first (dark) → clients that already contain the code → turn on per platform in the planned order. Because web can ship instantly and mobile cannot, launch plans often become "mobile build with the feature dark is already in users' hands; flip on when web and backend are ready".
- A platform that ships later should reuse the **same key** (with its own rule) if the feature decision is shared, so the owner, review date and dossier stay unified.
- If a platform lags or is abandoned, its rule stays explicit (e.g. `android: 0%`), not silently absent, so the dossier matches the config.

## Closing (hard-off) per platform

"Close the feature" means different things per platform:

| Platform | What closing can do | Residual |
|---|---|---|
| Web, backend | Remove entry points, unregister routes, remove from build: effective at deploy | None after deploy and cache purge |
| Mobile | Server stops serving it (404/410) and/or a remote flag turns it off; **the shipped binaries still contain the code and UI** | Old builds keep rendering UI that calls a dead server: they must degrade gracefully. Real removal happens only in the next build |
| Desktop | Same as mobile; plus long tail of builds that never update | Same |

So for hard-off in a multi-platform feature: (1) close the **server** first (it protects every client), (2) make shipped clients degrade via flag or graceful failure, (3) remove the code in the **next** release of each client, and record in the Platform matrix which builds still contain it and from which version it is gone. Reopen then means: for platforms whose shipped builds still contain the code, flip the flag/serve the endpoint again; for platforms where it was removed from builds, restore code and ship a release first.

## Retiring a flag that clients evaluate

On backend and web the stale rule is "100% for the review period, then delete the code, then delete the flag". For clients with old builds in the wild, add:

1. **Remove the flag check from client code** in a new release (keep the winning behavior).
2. **Keep the flag definition in the flag service** (at its final value) until the minimum supported version of every platform is a build that no longer evaluates it. Deleting it earlier makes old builds fall back to their compiled-in default, which may flip behavior for part of your user base overnight.
3. If a platform has no min-supported-version policy, check evaluation counts per app version in the flag service before deleting.
4. Server code that still serves old clients' contract stays until those clients are out of support.

## Testing per platform

- Run the OFF and ON checks for **each platform that has client code** (see `testing.md`), plus the server OFF checks once.
- **Old-client contract tests:** with a closed or changed server, simulate the previous client build(s) (header/version/capabilities) and assert graceful behavior.
- **Provider failure and first launch:** no network, empty cache, stale cache past TTL → documented safe default on each platform.
- **Mixed fleet:** an old build and a new build with the same flag, both correct.
- **Kill-switch drill** on mobile/desktop: flip the flag and measure how long a connected device takes to obey; record the measured latency in the dossier.
- Platform guards (capability checks) get their own platform-specific tests; they are not flag states.

## Recording it in the dossier

- Front matter: `platforms: web, ios, android` (default `all`). With more than one platform, the dossier **must** include a `## Platform matrix` section: one row per platform with *shipped builds contain the code?*, *min version/channel*, *how it is closed*, *propagation latency*, *reopen needs a release?*. `ff_new.py --platforms web,ios,android` scaffolds it, and `ff_check.py` verifies every listed platform has a row.
- Surface inventory: one row per platform implementation (the paths carry the platform: `ios/…`, `android/…`, `web/…`, `desktop/…`), including manifests, entitlements, store metadata and installer/updater config.
- Reopen steps list platform-specific order and which require a store/updater release.
