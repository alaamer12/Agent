# 28: Request Retrial (Chapter 29)

## 1. First-Principles Motivation (The "Why")

Failures in Web APIs split into two fundamentally different worlds: **permanent request/business errors** (replaying an invalid payload or unauthorized request returns the exact same failure) and **transient infrastructure errors** (overloaded server, rate limit, brief failover) where retrying later succeeds. Naive retries without eligibility rules, backoff caps, jitter, or server hints cause **duplicate mutations** AND **Stampeding Herds** that finish killing an already-recovering API!

---

## 2. Three-Tier HTTP Retry Eligibility Matrix (`T1`)

Never apply a blanket "retry all 5xx / never retry 4xx" rule!

| Tier | HTTP Status Codes | Server State Guarantee | Retry Rule |
|---|---|---|---|
| **1. Generally Retriable** | **`408`** Request Timeout, **`421`** Misdirected Request, **`425`** Too Early, **`429`** Too Many Requests, **`503`** Service Unavailable | Server **never began processing** the business mutation. | **Safe to retry** (honor `Retry-After` if present, else bounded exponential backoff + jitter). |
| **2. Definitely NOT Retriable** | **`400`** Bad Request, **`401`** Unauthorized, **`403`** Forbidden, **`404`** Not Found, **`405`** Method Not Allowed, **`412`** Precondition Failed, **`501`** Not Implemented | Permanent failure of request semantics, auth, or capability. | **NEVER auto-retry** -- surface immediately to caller. |
| **3. Maybe Retriable (Conditional!)** | **`500`** Internal Server Error, **`502`** Bad Gateway, **`504`** Gateway Timeout | **Unknown!** Downstream server may have executed & committed the mutation before timing out or crashing. | Retry **ONLY IF** the method is **naturally idempotent** (`GET`, `List`, `PUT`) OR protected by **Request Deduplication** (`requestId` / `Idempotency-Key`, Ch 26)! |

---

## 3. Client-Side Algorithm: Bounded Exponential Backoff + Non-Additive Jitter

```typescript
async function callWithRetries<T>(
  fn: () => Promise<T>,
  { initialDelayMs = 1000, maxDelayMs = 32000, maxRetries = 10 } = {}
): Promise<T> {
  let retryCount = 0;
  let delayMs = initialDelayMs;

  while (true) {
    try {
      return await fn();
    } catch (e: any) {
      if (!isRetryEligible(e) || ++retryCount > maxRetries) {
        throw e;
      }

      let waitMs: number;
      const retryAfter = e?.response?.headers?.["retry-after"];
      if (retryAfter !== undefined) {
        // Server knows exact reset time -> override blind exponential backoff!
        waitMs = Number(retryAfter) * 1000;
      } else {
        // Non-additive jitter: add random [0..1000ms] WITHOUT folding it into delayMs!
        waitMs = delayMs + Math.random() * 1000;
      }

      await new Promise((resolve) => setTimeout(resolve, waitMs));
      delayMs = Math.min(delayMs * 2, maxDelayMs);
    }
  }
}
```

### Four Mandatory Algorithmic Properties
1. **Exponential Growth:** Doubles wait per attempt (`1s -> 2s -> 4s -> 8s -> 16s -> 32s`) to rapidly relieve server pressure.
2. **Hard Bounds (`maxRetries` & `maxDelayMs`):** Prevent infinite hangs and absurd multi-hour waits.
3. **Random Jitter Against Stampeding Herds (Thundering Herd):** When 100 synchronized clients all fail at `t=0`, pure deterministic exponential backoff makes all 100 slam the server together again at `t=1s`, `t=3s`, `t=7s`, knocking it down repeatedly. Random jitter spreads retries smoothly across time.
4. **Non-Additive Jitter:** Never write `delayMs = (delayMs + jitter) * 2` -- compute jitter per attempt so it does not amplify exponentially.

---

## 4. Server-Specified Retry Timing: `Retry-After` Header (`RFC 9110` / `7231`)

When the server *knows* when capacity or rate-limit quota resets (especially on **`429 Too Many Requests`** and scheduled **`503 Service Unavailable`**), an informed server instruction beats blind client guessing.

### CRITICAL RULE: Duration in Seconds ONLY -- NEVER HTTP-Date! (`T1`)
`Retry-After` legally supports either an HTTP-Date (`Fri, 31 Dec 1999 23:59:59 GMT`) or an integer duration in seconds (`120`). **ALWAYS emit integer seconds (`Retry-After: 60`)!**
- **Why Timestamps Fail (Clock Skew Hazard):**
  - With a duration (`120`), 100ms of network transit merely means the client waits `120.1s` (completely safe!).
  - With a timestamp, if the server clock reads `12:00` and the client's skewed clock reads `13:00`, sending `Retry-After: ... 13:00 GMT` causes the client to **retry immediately with 0ms delay**, defeating rate-limiting and triggering retry storms! Clocks drift across leap seconds, time zones, and broken NTP setups -- never trust synchronized client/server clocks.

---

## 5. Trade-Offs & Anti-Use Cases

- **Client Cooperation Dependency:** Servers cannot force buggy clients to obey `Retry-After` or backoff. Therefore, servers MUST still enforce hard rate-limiters, circuit breakers, and load shedding defensively on ingress.
- **No Downside to Adopting:** Standard exponential backoff + `Retry-After` has essentially zero architectural downside when paired with Ch 26 deduplication.

---

## 6. Cross-Chapter Contracts

- **Ch 29 -> Ch 26 (`Request Deduplication`):** Mandatory partner for safely retrying `500`/`502`/`504` on non-idempotent mutations.
- **Ch 29 -> Ch 10 (`LROs`):** Polling `GetOperation` also benefits from bounded exponential backoff + jitter.
- **Ch 29 -> Ch 20 (`Anonymous Writes`):** High-throughput `:batchWrite` ingestion should return `429` + `Retry-After` seconds under backpressure.

---

## 7. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** 3-tier eligibility (`408/421/425/429/503` always; `403/405/412/501` never; `500/502/504` only if idempotent/deduplicated), bounded exponential backoff with non-additive random jitter, `Retry-After` header in integer seconds only.
- **2026 Bridge:** In addition to `Retry-After` (seconds), modern high-scale APIs pair **`RateLimit` / `RateLimit-Policy`** (`IETF draft-ietf-httpapi-ratelimit-headers`) and apply **Full Jitter** (`random(0, min(maxDelayMs, base * 2^attempt))`) or **Decorrelated Jitter** in SDKs alongside a **Client Retry Budget** (stop retrying if >10% of client traffic is retries, preventing retry amplification cascades across microservice hops).
- **Audit Codes:** `API-270` (Client/SDK retries non-idempotent mutation on `500`/`502`/`504` without `requestId` dedup), `API-271` (Client retries permanent `400`/`403`/`404`/`405`/`412` errors), `API-272` (Retry loop has no `maxRetries` or `maxDelayMs` cap), `API-273` (Deterministic exponential backoff omits random jitter causing stampeding herds), `API-274` (Server emits `Retry-After` as HTTP-Date timestamp instead of integer seconds), `API-275` (`429` or maintenance `503` response omits `Retry-After` header).
