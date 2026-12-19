# 29: Request Authentication & Digital Signatures (Chapter 30)

## 1. First-Principles Motivation (The "Why")

Standard bearer tokens, API keys, and symmetric HMAC shared secrets prove *some* security properties, but break down in high-trust, multi-party, regulated, or auditable environments (financial transfers, medical records, third-party signed mandates). True end-to-end request authentication rests on **three distinct security requirements**:

1. **Origin (Identity):** Cryptographic proof that the request came from the registered party holding the identity's credential (in Web APIs, *possession of the key IS identity*).
2. **Integrity:** Cryptographic proof that **not a single byte** of the HTTP method, path, host, date, or body was corrupted or tampered with in transit (even independent of TLS termination proxies!).
3. **Nonrepudiation:** Proof verifiable by a **disinterested third party** (e.g., an auditor or court) that the sender unmistakably originated the request -- so the sender CANNOT later claim *"the API server forged that request using our shared secret!"*

### Why Symmetric Shared Secrets (HMAC) Fail Nonrepudiation (Exercise 1 & 2)
With HMAC, **both the client AND the API server hold the exact same secret key**. The server can prove origin to *itself*, **but cannot prove origin to a third party**, because the server itself had everything required to forge an identical valid HMAC signature! Nonrepudiation strictly demands **asymmetric public-private key cryptography**.

---

## 2. End-to-End Asymmetric Signing Architecture

### Stage 1: Client-Only Keypair Generation (`T1` Nonrepudiation Rule!)
- **NEVER generate the private key on the API server and send it to the user!** If the server ever touched the private key, nonrepudiation is broken (the user can plausibly claim the server kept a copy, or the key leaked in transit).
- The **client** generates an asymmetric keypair (e.g., RSA >= 2048-bit or Ed25519/ECDSA P-256) locally; the private key **never leaves the client**.

### Stage 2: Registration & Public-Key Exchange
- Client calls `POST /users { publicKey: pemPublicKey }` -> Server stores `publicKey` and returns unique `userId` (`"1234"`), which serves as `keyId` for future requests.

### Stage 3: Canonical Request Fingerprinting (Why Naive Body Signing Fails!)
Signing only the raw JSON body fails catastrophically:
- JSON key order (`{"a":1,"b":2}` vs. `{"b":2,"a":1}`) and whitespace change byte representations even when semantically identical.
- `DELETE /chatRooms/1` has an **empty body** -- signing only the body lets an attacker replay the signature against `DELETE /chatRooms/999` or swap `GET` to `DELETE`!
- Omitting `Date` opens **replay attacks** (an attacker captures a valid signed request and replays it hours later!).

**Canonical Fingerprint Components (All 5 Required):**
1. `(request-target)`: lowercase HTTP method + space + path (`patch /chatRooms/1`)
2. `host`: destination host (`example.org`)
3. `date`: request timestamp (`Tue, 27 Oct 2020 20:51:35 GMT`) -- **server MUST enforce a tight freshness window (e.g., +/- 5 minutes) + optional nonce/requestId to defeat replay attacks (Exercise 4)!**
4. `digest`: Base64-encoded SHA-256 hash of the **exact raw body bytes sent on the wire** (`SHA-256=HV9PltG0QPRNsl1FB7ebQA8XPasvPyRg6hhU0QF2l4M=`) -- avoids signing multi-MB payloads directly while guaranteeing body integrity!

### Wire Request & Server Verification Sequence

```http
PATCH /chatRooms/1 HTTP/1.1
Host: example.org
Date: Tue, 27 Oct 2020 20:51:35 GMT
Digest: SHA-256=HV9PltG0QPRNsl1FB7ebQA8XPasvPyRg6hhU0QF2l4M=
Signature: keyId="1234",algorithm="rsa-sha256",headers="(request-target) host date digest",signature="mgBAQEsEsoBCgIOBiNfum37y..."

{"title":"New title"}
```

**Mandatory Server Verification Steps (Exact Order):**
1. Verify `Date` is present and within the allowed replay window (e.g., +/- 5 min).
2. Recompute `SHA-256` over raw request body bytes and verify constant-time match with `Digest` header (`401` on mismatch).
3. Parse `Signature` header (`keyId`, `algorithm`, ordered `headers`, `signature`).
4. **Critical Security Check:** Verify the server's **mandatory minimum signed-header set** (`(request-target)`, `host`, `date`, `digest`) is actually present in `headers`, and verify `algorithm` against a strict **server allowlist** (NEVER blindly trust whatever weak `algorithm` the client claims!).
5. Reconstruct canonical fingerprint in the exact header order specified.
6. Look up `publicKey` for `keyId` and cryptographically verify `signature` over the fingerprint.

---

## 3. Trade-Offs: Choosing the Right Auth Tier (Avoid Overkill!)

| Auth Mechanism | Origin | Integrity | Nonrepudiation | CPU Cost | Best Fit |
|---|---|---|---|---|---|
| **OAuth 2.0 Bearer Tokens + TLS** | Yes (short-lived) | Transport-only (TLS) | No | Very Low | Most SaaS, web/mobile apps, social feeds (Facebook/Twitter). |
| **HMAC Shared Secret + Digest** | Yes | Full HTTP request | **No** (shared secret) | Low | High-throughput B2B webhooks / server-to-server without 3rd-party legal disputes. |
| **Asymmetric Digital Signatures (`RFC 9421`)** | Yes | Full HTTP request | **Yes (3rd-party verifiable)** | Higher (asymmetric crypto per req) | Financial ledgers, payments, healthcare, Open Banking (FAPI), signed third-party mandates, audit logs. |

---

## 4. Canonical Book Rule vs. Modern 2026 Bridge (`RFC 9421` + `RFC 9530`)

*Important Historical Update:* The book (published 2021) illustrates the `draft-cavage-http-signatures` format (`Digest:` + `Signature: keyId=...,headers=...,signature=...`). In **February 2024**, the IETF finalized the official replacement standards that close subtle canonicalization and algorithm-downgrade vulnerabilities:

1. **RFC 9421 (HTTP Message Signatures):** Splits signing metadata from raw signature bytes using Structured Fields (`RFC 8941`):
   - `Signature-Input: sig1=("@method" "@target-uri" "@authority" "content-digest");created=1734635400;keyid="1234";alg="ed25519";nonce="rand..."`
   - `Signature: sig1=:<base64-signature>:`
   - **Key Security Upgrade:** The signature base ALWAYS signs **`@signature-params`** itself (preventing algorithm-downgrade and parameter-stripping attacks!) and replaces `(request-target)` with derived components (`@method`, `@path`, `@authority`, `@query`).
2. **RFC 9530 (Digest Fields):** Replaces legacy `Digest: SHA-256=...` with **`Content-Digest: sha-256=:<base64>:`** (note lowercase `sha-256` and colons for Structured Field byte sequences).
3. **Key Algorithms & Rotation:** Prefer **Ed25519** (fast, tiny signatures, immune to RSA padding bugs) or **ECDSA P-256 (`ecdsa-p256-sha256`)** over legacy RSA-PKCS#1v1.5, and support **multiple active keys per user** (`users/*/publicKeys/*`) to allow zero-downtime key rotation and immediate revocation!

### Audit Codes
- `API-280` (Server generates or stores user's private signing key, destroying nonrepudiation)
- `API-281` (Request signature covers only body and omits HTTP method, path, host, or timestamp)
- `API-282` (Signed request authentication lacks `Date`/`created` freshness window or nonce check, permitting replay attacks)
- `API-283` (Server blindly trusts client-supplied `algorithm` header without strict allowlist or signs without `@signature-params`)
- `API-284` (Server recomputes digest over re-serialized JSON object instead of exact raw wire body bytes)
- `API-285` (Symmetric HMAC / bearer token used where legal/third-party nonrepudiation is required)
- `API-286` (Single hardcoded `publicKey` string on `User` with no zero-downtime key-rotation path in production)
