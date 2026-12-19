# Examples 06: Retrial, `RFC 9421` Auth & Golden Audit Finding (`BEFORE` vs. `AFTER`)

---

## Contrast 1: Stampeding Herd + Clock Skew vs. Jittered Backoff + `Retry-After` Seconds (Ch 29)

### BEFORE (Unbounded, Unjittered, Retries `403`, Date-Based `Retry-After`)
```http
HTTP/1.1 429 Too Many Requests
Retry-After: Sat, 19 Dec 2026 21:15:00 GMT   # Client clock 10m fast -> retries in 0ms!
```

```ts
// Retries forever, retries 403, no jitter -> synchronized stampeding herd!
while (true) {
  try { return await api.post("/orders", body); } // Retries non-idempotent POST on 504!
  catch { await sleep(delay); delay *= 2; }
}
```

### AFTER (Integer Seconds `Retry-After` + 3-Tier Eligibility + Bounded Non-Additive Jitter)
```http
HTTP/1.1 429 Too Many Requests
Content-Type: application/problem+json
Retry-After: 60

{
  "type": "https://api.example.com/errors/rate-limited",
  "title": "Rate limit exceeded",
  "status": 429,
  "code": "RATE_LIMITED",
  "detail": "Quota exceeded; retry after 60 seconds."
}
```

```ts
const ALWAYS_RETRY = new Set([408, 421, 425, 429, 503]);
const CONDITIONAL_RETRY = new Set([500, 502, 504]);

function canRetry(status: number, hasIdempotencyKey: boolean, isIdempotentMethod: boolean): boolean {
  if (ALWAYS_RETRY.has(status)) return true;
  if (CONDITIONAL_RETRY.has(status)) return isIdempotentMethod || hasIdempotencyKey;
  return false; // NEVER retry 400, 401, 403, 404, 405, 412, 501!
}
```

**Same eligibility contract — Python:**
```python
ALWAYS_RETRY = {408, 421, 425, 429, 503}
CONDITIONAL_RETRY = {500, 502, 504}

def can_retry(status: int, has_idempotency_key: bool, is_idempotent_method: bool) -> bool:
    if status in ALWAYS_RETRY:
        return True
    if status in CONDITIONAL_RETRY:
        return is_idempotent_method or has_idempotency_key
    return False  # NEVER retry 400, 401, 403, 404, 405, 412, 501!
```

**Same eligibility contract — Go:**
```go
var alwaysRetry = map[int]bool{408: true, 421: true, 425: true, 429: true, 503: true}
var conditionalRetry = map[int]bool{500: true, 502: true, 504: true}

func canRetry(status int, hasIdempotencyKey, isIdempotentMethod bool) bool {
	if alwaysRetry[status] {
		return true
	}
	if conditionalRetry[status] {
		return isIdempotentMethod || hasIdempotencyKey
	}
	return false // NEVER retry 400, 401, 403, 404, 405, 412, 501!
}
```

---

## Contrast 2: Unsigned Target + Shared Secret vs. `RFC 9421` + `RFC 9530` Asymmetric Signatures (Ch 30)

### BEFORE (Shared HMAC Secret + Body-Only Hash)
```http
DELETE /accounts/a1 HTTP/1.1
X-Signature: hmac-sha256(shared_secret, "")
# Vulnerability 1: Empty body -> valid signature replays against DELETE /accounts/a999!
# Vulnerability 2: Shared secret -> server could forge it -> ZERO nonrepudiation!
```

### AFTER (`RFC 9421` Asymmetric Signature + `RFC 9530 Content-Digest` + Replay Guard)
```http
PATCH /accounts/a1 HTTP/1.1
Host: api.example.com
Content-Type: application/json
Content-Digest: sha-256=:HV9PltG0QPRNsl1FB7ebQA8XPasvPyRg6hhU0QF2l4M=:
Signature-Input: sig1=("@method" "@path" "@authority" "content-digest");created=1797707400;keyid="users/u1/publicKeys/k2";alg="ed25519";nonce="9f2c7e1a"
Signature: sig1=:bWdCQVFFc0Vzb0JDZ0lPQmlOZnVtMzd5...:

{"dailyLimitUsd":"5000.00"}
```

**Automated Test Assertion:**
```ts
test("rejects 1-byte body tamper, path swap, and stale signature replay", async () => {
  const signed = signRfc9421("PATCH", "/accounts/a1", '{"dailyLimitUsd":"5000.00"}', clientPrivKey);
  expect((await sendRaw({ ...signed, body: '{"dailyLimitUsd":"9000.00"}' })).status).toBe(401);
  expect((await sendRaw({ ...signed, path: "/accounts/a2" })).status).toBe(401);
  const stale = signRfc9421("PATCH", "/accounts/a1", '{"dailyLimitUsd":"5000.00"}', clientPrivKey, { created: nowSec() - 600 });
  expect((await sendRaw(stale)).status).toBe(401);
});
```

---

## Contrast 3: Golden 7-Field `/api-design-patterns` Audit Finding

### BEFORE (Weak Generic Review Comment)
> "Your pagination and delete endpoints could be improved. Consider using cursor pagination instead of offset/limit, and be careful with bulk deletes."

### AFTER (Grounded, Actionable 7-Field Principal-Engineer Finding)
### [API-170] Criteria-Based Purge Executes Destructive Mass Delete by Default Without `force` Gate
- **Severity & Tier:** `P0` | `Tier 1 (T1)`
- **Epistemic Status:** `Confirmed Defect`
- **Location:** `openapi.yaml:418-446` and `src/routes/messages.ts:112-135` (`POST /chatRooms/{id}/messages:purge`)
- **Evidence:** `PurgeMessagesRequest` defines `{ filter?: string }` with no `force` boolean; line 121 runs `await db.messages.deleteMany({ where: parseFilter(req.body.filter ?? "") })` immediately, where an omitted/misspelled `filter` field parses to `{}` (match all rows).
- **Impact:** A single client typo (`{ fliter: "archived = true" }`) or omitted parameter immediately and irreversibly deletes every message in the chat room with zero preview or confirmation gate.
- **Remediation:** Add `force?: boolean` defaulting strictly to `false`. When `force !== true`, execute zero deletes and return `{ purgeCount, purgeSample }` (with realistic non-underestimated count and up to 100 matching IDs). Reject empty `filter` strings with `400 Bad Request` (`EMPTY_PURGE_FILTER`) unless an explicit match-all sentinel is supplied. Note per Ch 24: changing default execution semantics is a breaking change for existing automated callers -- ship behind a new major version or announce a strict opt-in migration window.
- **Verification:** Add Hostile Suite `H5` integration test sending `POST /chatRooms/r1/messages:purge { "filter": "archived = true" }` without `force`, asserting HTTP `200`, `purgeSample.length > 0`, and DB message count delta === `0`; then resend with `force: true` and assert exact `purgeCount` deletion.
