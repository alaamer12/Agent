# Domain Expansion: Authentication, Authorization & Security

Load this module when the user's request mentions auth, login, sign-in, tokens, sessions, SSO, OAuth, MFA, RBAC, permissions, or security.

## 1. Respect Existing Auth Foundations vs. Greenfield
- **Existing library/provider (e.g., Better Auth, Auth.js, Keycloak, Supabase Auth, Cognito):** Preserve it as the single authentication foundation. Inspect its actual configuration, plugins, session lifecycle, and security decisions before editing. Do not replace it or invent a parallel auth mechanism.
- **Greenfield / Enterprise Auth System:** Expand terse requests into the full production surface appropriate to scale:
  - **Authentication methods:** Email/password (modern hashing such as Argon2id/scrypt), OAuth 2.0 / OIDC social & enterprise SSO (SAML/OIDC where enterprise is requested), magic links or passkeys/WebAuthn if relevant.
  - **MFA / 2FA:** TOTP authenticator apps, backup/recovery codes, step-up verification for sensitive actions, safe enrollment & recovery flows.
  - **Account lifecycle:** Sign-up, email verification, sign-in, sign-out (current session & all sessions), password reset with single-use expiring tokens, account lockout/unlock, account suspension.

## 2. Session, Cookie & Token Lifecycle
- Enforce short-lived access tokens and secure refresh token rotation with reuse detection (when using token-based flows) or server-validated opaque sessions.
- Configure cookies strictly (`HttpOnly`, `Secure`, `SameSite` appropriately scoped) — never weaken cookie attributes just to simplify cross-subdomain navigation.
- Handle expiration, refresh races, revocation, and logout cleanly across web and native/mobile clients without breaking either surface.
- Validate cross-subdomain handoffs and multi-app sign-in navigation (e.g., marketing app redirecting to the primary app's sign-in without duplicating auth screens).

## 3. Authorization & Access Control
- Enforce authorization strictly on trusted server-side boundaries — never rely on hidden UI controls or client-side flags as proof of permission.
- Define explicit permission/role models (RBAC, ABAC, organization/tenant isolation) and verify resource ownership on every protected endpoint (prevent IDOR / BOLA).

## 4. Security Hardening & Threat Controls
- **Zero client secret leakage:** Never expose private keys, signing secrets, or privileged tokens to browser/client bundles.
- **Zero unsafe storage:** Never store sensitive session or refresh tokens in `localStorage` or `sessionStorage`.
- **CSRF & Origin protection:** Apply CSRF protection and strict origin/host validation on state-changing auth routes.
- **Redirect safety:** Strictly validate `returnUrl` / `redirectTo` targets against an allowlist or same-origin rules to prevent open redirects.
- **Abuse & brute-force defense:** Rate limiting, progressive backoff/lockout, constant-time secret comparisons, and non-enumerating responses where appropriate (e.g., password reset).
- **Audit & privacy hygiene:** Record security-critical audit events (sign-ins, MFA changes, role grants, failed bursts, revocations) while **never logging passwords, raw tokens, session IDs, or secrets**.

## 5. Edge Cases & Failure States
Handle and test: expired/revoked sessions mid-action, concurrent token refreshes, revoked OAuth grants, unverified accounts, disabled/locked users, invalid/reused reset tokens, interrupted redirects, offline/network errors during sign-in, and native deep-link callback failures.
