# Surface and leak checklist

Use this in **close** and **new** modes (before editing) to build the inventory, and again after editing to prove nothing leaks. "Hidden behind a flag" is obscured, not secured: if the only barrier is a hidden button, anyone who calls the endpoint directly is inside.

## Contents
- Five ways a "disabled" feature leaks
- Layer-by-layer checklist (what to look for, what to do, what to record)
- Discovery heuristics (how to find every place)
- Full vs partial closing
- Making OFF look like "never existed"
- In-flight work when the state flips

## Five ways a "disabled" feature leaks

1. **Delivery leak** — the feature's code, strings, endpoints or flag name were shipped to the client anyway. A client-side flag gates *execution*, not *delivery*: the implementation has been downloaded by every visitor since the day it merged. A flag payload that lists every flag, including the off ones, is the same leak in JSON.
2. **Access leak** — a path nobody remembered still works: the API behind the hidden button, a deep link, a webhook receiver, an admin screen, a GraphQL field, a gRPC method, a background-job entry point, an internal service-to-service call.
3. **Residual-effect leak** — the UI is gone but the feature still *does* things: scheduled jobs still run, events are still emitted, emails still go out, data is still collected (a privacy problem), analytics still fire, caches still serve rendered pages.
4. **Information leak** — error messages, status codes or response shapes reveal that something exists (403 vs 404, "feature disabled", a distinct error body), or flag names expose unreleased work or strategy.
5. **State leak** — different instances disagree. One server missed the deploy or has a stale cache, so some requests see ON and some OFF. Never reuse an old flag key for a new meaning; roll config and code in an order that tolerates mixed versions.

## Layer-by-layer checklist

For each layer: *look for*, *do when closing fully*, *record in the inventory*.

### Frontend / client
- **Look for:** components, routes, nav items, menu entries, buttons, banners, onboarding steps, command-palette entries, keyboard shortcuts, feature tours, i18n keys, CSS, assets, service-worker caches, deep links, mobile screens, push-notification handlers.
- **Do:** remove or gate entry points. For anything whose code or strings must not reach unentitled clients, exclude it at build time or serve it as a separately delivered chunk only to entitled sessions. Return to the client only the flags it needs, never the full list. Treat the client flag as presentation; the server decides.
- **Record:** one row per entry point (route, nav, button); note if a chunk is excluded at build time and how to restore it.

### Server routes and APIs
- **Look for:** REST routes, GraphQL types/fields/mutations (introspection!), gRPC services, WebSocket channels, server actions, form handlers, file upload/download endpoints, signed-URL endpoints, OpenAPI/Swagger/schema registrations, SDK clients, API docs.
- **Do:** unregister, or make every handler refuse *before doing any work* and respond exactly like a nonexistent route (same status, same body shape, same headers). Remove from public schema/docs so the surface isn't advertised. Do not rely on a frontend check.
- **Record:** router registration row; schema/docs row.

### Background work
- **Look for:** cron/scheduled jobs, queue consumers and producers, workers, stream processors, retry queues, dead-letter queues, delayed tasks already enqueued, batch/ETL jobs, cleanup jobs.
- **Do:** unschedule and remove consumers; decide what happens to already-queued items (drain, discard, or mark failed — write the decision down). Stop producers too, or work piles up unseen.
- **Record:** scheduler row, worker/queue config row, plus what was done with in-flight items.

### Events, webhooks, integrations
- **Look for:** events published, topics subscribed, inbound webhooks, outbound webhooks, third-party callbacks, OAuth apps, scheduled syncs, partner APIs.
- **Do:** stop emitting; stop accepting (respond like nonexistent); tell partners/inbound senders if they will see failures; avoid silently swallowing callbacks that carry money or legal obligations.
- **Record:** one row per integration, including who must be told.

### Data and schema
- **Look for:** tables/collections, columns, indexes, enums, triggers, materialized views, stored files/objects, caches, search-index mappings, derived/aggregated data, retention rules.
- **Do:** keep schema and data. Stop writes. Never drop columns/tables "because it is off" — that is not reversible. If cleanup is genuinely needed, do it as a later, separate contract step. Note retention/expiry that will run while it's off.
- **Record:** what exists, what is preserved, what needs backfill or purge on reopen.

### Permissions, roles, entitlements
- **Look for:** scopes/permissions, role defaults, plan/tier entitlements, admin toggles, tenant settings, policy files.
- **Do:** stop granting by default so the feature can't be reached even if a route is re-registered by mistake. Keep definitions if unused definitions are harmless.
- **Record:** where grants live and who has them now.

### Notifications and content
- **Look for:** email/SMS/push templates, in-app notices, help-center/docs pages, changelog entries, marketing pages, sitemaps, robots rules, SEO pages, status-page components.
- **Do:** make sure nothing refers users to something that no longer exists; remove from sitemaps; keep templates but unreachable.

### Analytics, logging, monitoring
- **Look for:** event names, dashboards, alerts, SLOs, error-tracking tags, log fields, cost reports.
- **Do:** make sure alerts don't page for an intentionally absent feature; keep variant/flag tags on metrics while a soft-gate ramps so A/B comparisons stay valid.

### Infrastructure and config
- **Look for:** env vars, secrets, queues/topics, buckets, worker pools and concurrency, autoscaling, rate limits, CDN rules, feature-specific services, cron entries in deploy config.
- **Do:** remove or scale to zero what costs money or opens surface; record sizing decisions that were learned the hard way (concurrency, memory) because they are lost first.

### Native and platform packaging (mobile, desktop)
- **Look for:** Info.plist / AndroidManifest permissions and usage strings, entitlements, background modes, URL schemes and universal/app links, push categories, widgets/extensions/app shortcuts, privacy manifests and store privacy labels, store listing text/screenshots, installer and updater config, per-OS build flavors, bundled assets and ML models, embedded config with flag defaults.
- **Do:** remember that **installed builds cannot be changed**: close the server side first, make shipped clients degrade gracefully (404/410 must not crash or loop), and remove the code, permissions and metadata in each platform's next release. A feature that is off but still declares a permission or collects data can mismatch privacy disclosures and trigger store review questions.
- **Record:** one inventory row per platform implementation and per manifest/entitlement/metadata item, and a Platform matrix entry saying which shipped builds still contain the code. See `platform-targeting.md`.

### Tests and tooling
- **Look for:** unit/integration/e2e tests, fixtures, seeds, mocks, load tests, lint allowlists, CI jobs, docs generators.
- **Do:** park or replace tests for the closed feature with an *invariant* test that asserts absence; keep the originals available for reopening (see testing reference). Don't just delete tests — they are executable documentation of how it worked.

## Discovery heuristics

Do not trust memory or filenames alone. Search for every identifier the feature owns:

- Route paths and URL fragments, HTTP verbs on them, link hrefs
- Component, class, function, and module names (and their imports)
- i18n/translation keys and user-visible strings
- Table, collection, column, index names; model names
- Event, topic, queue, job names; cron expressions
- Env var and config key names; permission/scope strings
- Analytics event names; feature-specific CSS classes/IDs
- The feature's name in docs, OpenAPI, changelogs, emails
- Repeat the search in **each platform's tree** (`ios/`, `android/`, `desktop/`, `web/`, shared modules, generated clients) and in their manifests and store metadata.
- Then ask: *what runs without a user clicking?* (jobs, webhooks, consumers) and *what can be called without the UI?* (API, deep links, admin) — these are the usual blind spots.
- Finally, `git log -S'<identifier>' --oneline` shows commits that introduced the feature's identifiers; skim them for files you didn't think of.

Close the discovery loop by walking each layer above and writing "unchanged — nothing to do" rows where you checked and found nothing. A checked-and-empty row is information; a missing row is a question.

## Full vs partial closing

- **Full** (default): no entry point anywhere; the code behaves as if the feature never existed.
- **Partial**: some capability intentionally remains. Always write down: which capabilities stay (e.g. view existing records but not create), for whom (tenant, role, percentage, internal), which entry points enforce which rule, what happens to records created while ON once it flips OFF, and whether the partial state is stable or a step toward full. Partial states are where untested combinations hide — test each documented combination.
- Percentage and cohort rollouts must be **sticky** (stable bucketing by user/tenant id) or users will see the feature flicker.

## Making OFF look like "never existed"

- Same status code and body as an unknown route (404), including on method mismatch and with/without auth.
- No distinct headers, timing shortcuts, or error codes.
- No mention in docs, schema, sitemaps, client payloads, or error text.
- For features visible only to some roles: unauthenticated and unentitled callers get 404, not 401/403, if even the existence is sensitive.
- Check with the actual production build and a real HTTP client, not only with unit tests.

## In-flight work when the state flips

Decide and document for each:
- Requests mid-flight — usually finish; new ones refuse.
- Queued jobs — drain, discard, or mark failed.
- Open sessions/WebSockets — close with a normal "gone" behavior.
- Drafts and user-entered data — preserved and not shown, or exported; never silently destroyed.
- Caches and CDN — purge pages and API responses that were rendered while ON.
- Scheduled future actions (reminders, expirations) — keep running, or cancel; state which.
