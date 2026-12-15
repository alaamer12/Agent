# Reference 11: Testing Design Patterns & Security Design Patterns

Patterns that keep test suites fast, refactoring-resilient, and trustworthy—and build security invariants structurally into architecture rather than bolting them on afterward.

## Table of Contents
1. [Meszaros Test Double Taxonomy (Dummy, Stub, Spy, Mock, Fake)](#1-meszaros-test-double-taxonomy)
2. [Structural Testability & Test-Authoring Patterns](#2-structural-testability--test-authoring-patterns)
3. [Integration, UI & Verification Testing Patterns](#3-integration-ui--verification-testing-patterns)
4. [Architectural Security Design Patterns](#4-architectural-security-design-patterns)

---

## 1. Meszaros Test Double Taxonomy

Stop calling every test substitute a "Mock." Each Test Double serves a distinct purpose (Gerard Meszaros, *xUnit Test Patterns*):

| Test Double | What It Does | When to Use (Preferred -> Caution) |
| :--- | :--- | :--- |
| **Fake** | Working lightweight in-memory implementation (`InMemoryOrderRepo`, SQLite `:memory:`) | **Best default for boundaries!** Tests real behavior without coupling to internal method call counts |
| **Stub** | Returns canned hard-coded answers (`StubClock.now() -> 2026-01-01`) | Feeding deterministic inputs/errors to the unit under test |
| **Spy** | Records calls made to it (`sentEmails.append(...)`) for post-hoc state assertions | Verifying outbound side effects cleanly without brittle mock frameworks |
| **Dummy** | Placeholder passed only to satisfy a parameter list, never actually used | Filling irrelevant required arguments |
| **Mock** | Pre-programmed with strict interaction expectations (`expect(repo.save).calledOnceWith(...)`) | **Use sparingly!** Over-mocking couples tests to implementation details and breaks every refactor. Always enable `autospec=True` / strict typing! |

---

## 2. Structural Testability & Test-Authoring Patterns

* **Humble Object Pattern:** Separate hard-to-test platform/UI/hardware code (DOM, UIKit, Canvas, OS syscalls, sockets) into a razor-thin "humble" shell with zero branching logic, moving all testable behavior into a plain collaborator class/function.
* **Object Mother:** Factory helper providing standard named test domain entities (`OrderMother.unpaid()`, `OrderMother.vipBulk()`). Great for small suites; degrades when dozens of combinatorial overrides are needed.
* **Test Data Builder (Fluent Builder for Tests):** Evolves beyond Object Mother (`anOrder().withCustomer(vip).withTotal(500).paid().build()`), letting every test specify *only* the fields relevant to its assertion while supplying valid defaults for everything else—preventing brittle test suites when constructors gain new required fields.
* **Arrange – Act – Assert (AAA) / Given–When–Then:** Enforce strict visual separation of setup, single trigger action, and behavioral outcome assertion.

---

## 3. Integration, UI & Verification Testing Patterns

* **Golden Master / Characterization / Approval Testing:** Before refactoring undocumented legacy code with zero tests, capture deterministic outputs across representative inputs as an approved "golden" snapshot; any unintended behavioral drift fails the diff immediately.
* **Consumer-Driven Contract Testing (e.g., Pact):** Instead of slow, flaky full-stack end-to-end microservice environments, each Consumer publishes its minimal expected HTTP/event contract and the Provider verifies it independently in CI—catching breaking schema changes in seconds.
* **Page Object Model (POM) & Screenplay Pattern (E2E UI Tests):**
  * *Page Object:* Encapsulates fragile CSS/XPath selectors behind semantic page methods (`loginPage.submitCredentials(u, p)`).
  * *Screenplay:* Models E2E tests as `Actor`s performing composable `Task`s using `Ability`s—scales cleaner than bloated 1,000-line Page Objects.
* **Property-Based Testing (Hypothesis / QuickCheck / fast-check):** Assert universal **invariants** (`decode(encode(x)) == x`, `total >= 0`, idempotency) across hundreds of auto-generated adversarial inputs (unicode, empty lists, NaN, boundary ints) with automatic minimal counterexample shrinking.
* **Mutation Testing (mutmut / Stryker / PIT):** Automatically injects small bugs (`>` -> `>=`, removing lines) into production code to verify whether your tests actually *catch* regressions (exposing high-coverage tests with weak assertions).

---

## 4. Architectural Security Design Patterns

| Security Pattern | Problem Solved | Concrete Design Rule |
| :--- | :--- | :--- |
| **Zero Trust & Defense in Depth** | Trusting internal network perimeter lets one compromised pod pivot everywhere | Authenticate, authorize (mTLS / short-lived JWTs), and validate inputs at **every** service boundary—never rely on a single outer firewall |
| **Principle of Least Privilege & Capabilities** | Over-scoped DB users/API keys turn minor bugs into total breaches | Scope credentials, DB roles, and AI tool registries to the minimum actions & rows required (object-capability model) |
| **PDP / PEP (Policy Decision vs. Enforcement Point)** | Authorization `if user.role == ...` scattered inconsistently across 40 endpoints | Centralize authorization decisions in a dedicated **PDP** (OPA/Rego, Cedar, Zanzibar/OpenFGA ReBAC) enforced uniformly at **PEP** middleware/service gates |
| **BFF OAuth2 Token Handler** | Storing OAuth access/refresh tokens in browser `localStorage` exposes them to XSS | Keep OAuth tokens exclusively on the server-side **Backend-for-Frontend (BFF)**; issue only `HttpOnly`, `Secure`, `SameSite=Lax/Strict` session cookies to the browser |
| **Safe Parameterization & Structural Isolation** | SQL injection, shell injection, template injection, XXE, unsafe deserialization | Separate code from untrusted data structurally: parameterized SQL, `shell=False` arg lists, `string.Template`/`t-strings`, `json`/`yaml.safe_load`, `defusedxml`, never `pickle`/`eval` |
| **Cryptographic Hygiene & Constant-Time Checks** | Predictable PRNG tokens (`random`) & timing side-channel attacks (`==` on HMACs) | Always use CSPRNG (`secrets`/`crypto.randomBytes`) for tokens/OTPs and constant-time comparison (`hmac.compare_digest`) for signatures |
| **Secret Rotation & Tamper-Evident Audit Log** | Static leaked API keys & repudiation of sensitive actions | Inject ephemeral short-lived secrets via Vault/Sidecar with zero-downtime dual-key rotation; record actor/timestamp/resource in an append-only audit log |

---

## 5. Polyglot Implementation Blueprints (Test Data Builder, Humble Object & Constant-Time Webhook Verification)

### TypeScript — Test Data Builder (Resilient to Schema Changes)
```ts
class OrderTestBuilder {
  private id = "ord_test_1";
  private totalCents = 1000;
  private status: "draft" | "paid" = "draft";

  withTotal(cents: number) { this.totalCents = cents; return this; }
  paid()                   { this.status = "paid"; return this; }
  build()                  { return { id: this.id, totalCents: this.totalCents, status: this.status }; }
}
// Every test overrides ONLY the 1 field relevant to its assertion:
// const order = new OrderTestBuilder().withTotal(5000).paid().build();
```

### Python — Constant-Time Webhook Signature & Replay-Window Guard
```python
import hashlib
import hmac
import time

def verify_webhook(payload: bytes, signature_hex: str, timestamp_s: int, secret: bytes, *, max_skew_s: int = 300) -> bool:
    if abs(int(time.time()) - timestamp_s) > max_skew_s:
        return False  # Defends against replay attacks
    signed_blob = f"{timestamp_s}.".encode() + payload
    expected = hmac.new(secret, signed_blob, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_hex)  # Constant-time prevents timing leaks!
```
