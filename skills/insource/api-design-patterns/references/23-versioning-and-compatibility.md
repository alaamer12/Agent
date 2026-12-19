# 23: Versioning and Compatibility (Chapter 24)

## 1. First-Principles Motivation (The "Why")

Software never stays frozen -- even if you never add features, security patches and legal mandates (like GDPR) force API changes. Because Web APIs are **Rigid + Public** (Ch 2), shipping changes carelessly breaks live consumer applications, while freezing v1 forever stalls progress. **Versioning** isolates breaking changes behind explicit version boundaries so you maximize new functionality delivered while minimizing consumer disruption.

---

## 2. Defining Backward Compatibility: The Hidden Compatibility Spectrum

Two server versions (`v1` and `v1.1`) are **backward compatible** if you can silently route existing `v1` client traffic to `v1.1` and client code continues working as expected. The trap: **"backward compatible" is NOT a universal binary mathematical law -- it is a policy defined against your specific audience's expectations!**

Every API MUST explicitly decide and document its stance on **five subtle gray zones**:

### Gray Zone 1: Adding New Functionality (Fields, Resources, Methods)
- **New Fields on Existing Resources:** Usually compatible for cloud servers, **but BREAKING for memory-constrained IoT devices** (extra bytes per item multiplied across `List` responses causes OOM crashes!).
- **New Resources:** Usually compatible, *unless* consumers run full-account backup scripts that silently miss the new resource type, OR the new resource introduces a **new dependency** (e.g., auto-creating a default `MessagePolicy` sub-resource that suddenly blocks existing `DeleteChatRoom` calls until deleted first!).

### Gray Zone 2: Fixing Bugs
- **`500 Internal Server Error` -> `200 OK`:** Almost always safe (nobody legitimately depends on server crashes).
- **Erroneous `200 OK` -> `400 Bad Request` (Exercise 4):** **Potentially BREAKING!** Existing callers may accidentally omit a required field and rely on the buggy `200 OK` empty response. Under SemVer, tightening validation so previously succeeding calls fail is often a **Major** change for stability-first audiences.
- **Precision Bug Fix (`0.1 + 0.2`: `0.30000000000000004` -> `0.3`):** Safe for casual apps, potentially surprising for strict test suites or financial reconciliation; conversely, rocket trajectory APIs MUST fix precision bugs immediately.

### Gray Zone 3: Mandatory Legal & Security Changes (e.g., GDPR, Zero-Day Patches)
- Lawyers and attackers do not wait for your deprecation calendar.
- **Tactics to Minimize Pain:** Launch a compliant new version ahead of the legal deadline, provide maximum advance notice, and at the deadline enforce geo-scoped blocking or sunset the noncompliant version.

### Gray Zone 4: Under-the-Hood Changes (Latency & ML Model Drift)
- **Latency Shifts:** `100ms -> 50ms` or `150ms` is compatible. **`100ms -> 10,000ms` (10 seconds) is BACKWARD INCOMPATIBLE** -- it forces consumers to rewrite synchronous call sites into asynchronous architectures and triggers client timeouts!
- **ML Model Upgrades ("Chihuahua or Muffin"):** Upgrading an image/translation model improves accuracy for User A while breaking regression tests or workflows for User B who relied on deterministic outputs. Stability-sensitive ML APIs must pin model versions explicitly.

### Gray Zone 5: Semantic & Behavioral Changes (Subtle Deadliest Category)
- Example: Adding a 1-message/second rate limit to `ChatRoom`.
  - If the 2nd message returns `429`: existing burst scripts immediately fail.
  - If the 2nd message silently queues for 1 second: burst scripts succeed on `sendMessage`, **then mysteriously fail 5 lines later** when `listMessages().length != 2`!
- Changing default values (Exercise 1) or list ordering is almost always a semantic breaking change if clients rely on the prior default.

---

## 3. Comparing the 3 Canonical Versioning Strategies

### Strategy 1: Perpetual Stability (e.g., Google Cloud `v1`, `v2`)
- **Flow:** Launch `v1` -> roll all backward-compatible changes directly into `v1` -> accumulate breaking changes into `v2` -> launch `v2` -> optionally deprecate `v1` years later.
- **Pros:** High stability, simple choice set, maximizes users in the `Okay` bucket.
- **Cons:** Poor for ultra-strict pinners (IoT devices) because `v1` still evolves additively; if the compatibility bar is too strict, versions explode (`v1..v100`).

### Strategy 2: Agile Instability (Sliding Window Lifecycle)
Maintains strictly **one `Preview`** and **one `Current`** version at any moment, moving every version through a fixed-cadence state machine:

```text
  +---------+  promote  +---------+  next promoted  +------------+  TTL expires  +---------+
  | PREVIEW |---------->| CURRENT |---------------->| DEPRECATED |-------------->| DELETED |
  +---------+           +---------+                 +------------+               +---------+
  All changes           ONLY mandatory              ONLY mandatory               Removed /
  permitted             security/legal              security/legal               inaccessible
```

*Example (monthly release, 2-month deprecation):* Jan `v1=Preview`; Feb `v1=Current, v2=Preview`; Mar `v1=Deprecated, v2=Current, v3=Preview`; May `v1=Deleted`.
- **Pros:** Fastest feature delivery, minimal active versions to maintain.
- **Cons:** **Every client integration is guaranteed to break on a timer!** Unusable for "write-once, run-for-years" enterprise/government clients; great for actively maintained startup/platform ecosystems.

### Strategy 3: Semantic Versioning (`MAJOR.MINOR.PATCH`, e.g., `1.4.2`)
- **MAJOR (`2.0.0`):** Backward-incompatible change per policy.
- **MINOR (`1.5.0`):** Backward-compatible new functionality (`1.0.0` clients run safely on `1.5.0`).
- **PATCH (`1.4.3`):** Backward-compatible bug fixes only.
- **Pros:** Balances stability (clients can pin down to exact minor/patch) with rapid feature delivery; maximizes `Happy` users across startups and enterprises.
- **Cons:** **Operational & Choice Explosion** -- running dozens of frozen service binaries concurrently requires strong container/gateway orchestration, and too many version strings create choice anxiety. (Combine with a clear deprecation window.)

---

## 4. The 3 Fundamental Trade-Off Spectra & User Satisfaction Buckets

1. **Granularity vs. Simplicity (Paradox of Choice):** Infinite pinned snapshots overwhelm users and trap them in chronological "time machines" (cannot cherry-pick a v2 feature onto v1); a single eternal version alienates stability-sensitive users.
2. **Stability vs. New Functionality:** Perfect stability (never even patching OS/TLS) is impossible; rapid churn angers banks/governments. Match the dial to your audience -- never make it up on the fly!
3. **Happiness vs. Ubiquity (The 4 User Buckets):** Users divide into **`Cannot Use`**, **`Mad`**, **`Okay`**, and **`Happy`**.
   - Optimizing only for `Happy` pushes too many users into `Cannot Use`.
   - Optimizing only to shrink `Cannot Use` pushes the majority into `Mad`.
   - **Goal:** Minimize `Cannot Use` AND `Mad`, centering the bulk of users in `Okay` + `Happy`.

### Exercise Insights (Ch 24.5)
- **Exercise 2 (Large Stability-First Bank + Agile Startups):** Offer a **dual-track or SemVer/date-pinned policy** (startups track `Current`/`Preview` or latest minor; the bank pins to a Long-Term Support major/date version with guaranteed multi-year stability).
- **Exercise 3 (Embarrassing Launch-Day Typo `porn_number` vs. `port_number`):** Check actual traffic/adoption telemetry first! If zero external production callers exist (hours after launch), fix immediately; if live consumers already exist, add `port_number` as an alias, deprecate `porn_number`, and remove it in the next major version.

---

## 5. Cross-Chapter Contracts

- **Ch 24 -> Ch 2 (`Twapi`):** Explains why adding pagination later is a silent breaking change.
- **Ch 24 -> Ch 8 (`FieldMask`):** Drives why `FieldMask` silently ignores unknown fields across versions.
- **Ch 24 -> Ch 25 (`Soft Delete`):** Changing hard delete to soft delete alters delete behavior/return type -- generally warrants a major version bump unless data has zero strict immediate-erasure expectations.

---

## 6. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** Publish an explicit backward-compatibility policy covering all 5 gray zones; choose Perpetual Stability, Agile Instability, or SemVer intentionally based on audience profile; publish deprecation timelines before launch.
- **2026 Bridge:** Communicate deprecation programmatically via **`Deprecation`** (`RFC 9745`) and **`Sunset`** (`RFC 8594`) HTTP response headers + `Link: <...>; rel="sunset"`. Enforce non-breaking PR checks automatically in CI using **oasdiff** (OpenAPI) or **buf breaking** (Protobuf). For Stripe-style date-based versions (`2026-06-01`), route thin per-version response transformers over one core backend instead of deploying 50 separate binaries!
- **Audit Codes:** `API-220` (Public API shipped with zero versioning strategy or deprecation policy), `API-221` (Breaking rename/removal/validation-tightening deployed without major version bump), `API-222` (Field default value or response ordering changed silently in-place), `API-223` (10x+ latency regression or ML model swap shipped without version opt-in), `API-224` (Deprecated version removed without advance notice or `Deprecation`/`Sunset` headers), `API-225` (Missing automated CI breaking-change diff gate).
