# Examples 08: Dates/i18n, HTTP Concurrency, Contract Tests & Dependencies (`BEFORE` vs. `AFTER`)

---

## Contrast 1: Naive Timestamps, UTC-Overuse & Mixed Arabic/English Digits (Module 38)

### BEFORE (Birthday Shifted by Timezone, DST-Broken Meeting & Mixed Digits/Language in API)
```json
// 1. Civil date converted to UTC -> shifts birthDate to May 13 in UTC!
// 2. Future Cairo meeting saved as UTC only -> breaks when Egypt DST shifts!
// 3. Hardcoded English/Arabic mix + Eastern digits inside wire JSON!
{
  "birthDate": "2002-05-13T22:00:00Z",
  "meetingTime": "2027-07-01T07:00:00Z",
  "priceEgp": "١٥٠.٠٠",
  "error": "Invalid input: البريد غير صحيح"
}
```

### AFTER (4 Clean Temporal Types + Machine Codes + Presentation-Layer Digit Policy)
```json
// Wire payload: ALWAYS ASCII 0-9, distinct temporal types, language-neutral codes!
{
  "createdAt": "2026-12-19T20:23:00Z",
  "birthDate": "2002-05-14",
  "meeting": {
    "localDateTime": "2027-07-01T09:00:00",
    "timeZone": "Africa/Cairo"
  },
  "priceEgp": "150.00",
  "status": "pending_approval"
}
```

```typescript
// Centralized frontend/edge formatter enforcing ONE consistent digit script in Arabic UI:
export function formatCurrency(amount: string, locale: SupportedLocale, digits: "latn" | "arab" = "latn"): string {
  return new Intl.NumberFormat(`${locale}-u-nu-${digits}`, {
    style: "currency",
    currency: "EGP",
  }).format(Number(amount));
}
```

**Same presentation-layer contract — Python (Babel):**
```python
from decimal import Decimal
from babel.numbers import format_currency

# Wire stays an ASCII decimal string; digit script follows the locale at render time.
def format_egp(amount: str, locale: str = "ar") -> str:
    return format_currency(Decimal(amount), locale, currency="EGP")
```

**Same presentation-layer contract — Go (`x/text`):**
```go
import (
	"github.com/shopspring/decimal"
	"golang.org/x/text/language"
	"golang.org/x/text/message"
)

// Presentation edge only — the wire value remains an ASCII decimal string.
func formatEGP(amount string, locale language.Tag) (string, error) {
	d, err := decimal.NewFromString(amount) // exact fixed-point, never float64
	if err != nil {
		return "", err
	}
	f, _ := d.Float64() // display-only; exactness was already guaranteed upstream
	p := message.NewPrinter(locale) // e.g. language.Arabic -> Arabic-Indic digits
	return p.Sprintf("%.2f EGP", f), nil
}
```

---

## Contrast 2: Unprotected Concurrent Overwrite vs. `ETag` / `If-Match` + Private Caching (Module 39)

### BEFORE (Silent Lost Update + Cross-User CDN Leak)
```http
GET /accounts/a1 HTTP/1.1
-> 200 OK
Cache-Control: public, max-age=60    # CRITICAL LEAK: CDN serves User A's account to User B!

PATCH /accounts/a1 { "dailyLimitUsd": "1000.00" }  # Overwrites concurrent edit silently!
```

### AFTER (`ETag` + `If-Match` `412` Guard + Safe Private Cache Headers)
```http
GET /accounts/a1 HTTP/1.1
-> 200 OK
ETag: "rev-3A4B5C6D"
Cache-Control: private, no-store
Vary: Authorization, Accept-Language
X-Request-Id: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01

PATCH /accounts/a1 HTTP/1.1
If-Match: "rev-OLD-STALE"
{ "dailyLimitUsd": "1000.00" }
-> 412 Precondition Failed
Content-Type: application/problem+json
{ "type": "https://api.example.com/errors/etag-mismatch", "status": 412, "code": "ETAG_MISMATCH", "detail": "Resource was modified concurrently; re-fetch and retry." }
```

---

## Contrast 3: Happy-Path Untyped Test vs. Strict Schema-Verified Isolated Contract Test (Module 40)

### BEFORE (Happy Path Only, `any` Typing, No Schema Verification, Prod DB Risk)
```typescript
test("gets user", async () => {
  const res: any = await fetch("http://localhost:3000/api/v1/users/1"); // Untyped, shared DB!
  expect(res.status).toBe(200); // Never notices `passwordHash` leaked in body!
});
```

### AFTER (Isolated Test DB Guard, Strict DTO Schema Parity, Negative + Authz Coverage)
```typescript
beforeAll(() => {
  if (!process.env.DATABASE_URL?.includes("test")) {
    throw new Error("Refusing to run integration tests against non-test database!");
  }
});

test("GET /users/{id} enforces strict DTO schema and masks unauthorized existence", async () => {
  const { userA, tokenA, tokenB } = await seedTwoTenantUsersScenario();

  const ok = await apiClient.get(v1Url.user(userA.id), { token: tokenA });
  expect(ok.status).toBe(200);
  // Strict schema rejects any accidental extra DB column like `passwordHash`!
  const parsed = UserResponseDtoSchema.strict().parse(ok.body);
  expect(parsed.id).toBe(userA.id);

  // Cross-tenant unauthorized lookup -> uniform 404 (no existence leak!)
  const forbidden = await apiClient.get(v1Url.user(userA.id), { token: tokenB });
  expect(forbidden.status).toBe(404);
  ProblemDetailsSchema.parse(forbidden.body);
});
```

**Same test-DB guard — Python (pytest):**
```python
import os
import pytest

@pytest.fixture(scope="session", autouse=True)
def _guard_test_db():
    assert "test" in os.environ["DATABASE_URL"], \
        "Refusing to run integration tests against non-test database!"
```

**Same test-DB guard — Go (`TestMain`):**
```go
func TestMain(m *testing.M) {
	if !strings.Contains(os.Getenv("DATABASE_URL"), "test") {
		log.Fatal("Refusing to run integration tests against non-test database!")
	}
	os.Exit(m.Run())
}
```
