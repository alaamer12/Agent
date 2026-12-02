# Case — Duplicate rows after a retry

Domain: correctness (state identity).

## Situation

Users report duplicated order rows, always shortly after a flaky network period. Retrying the failed submission appears to fix it, but sometimes the duplicate remains.

## Evidence

- Duplicate rows share every business field except the row id and creation timestamp.
- Creation timestamps differ by 1–3 seconds.
- The client retries any failure whose response was not received, including 5xx after the write committed.
- The write endpoint has no idempotency key.

## Competing hypotheses

1. **Blind retry after a committed write.** The response was lost, the client retried, and the server created a second row. *Falsifier: every duplicate has a matching failed-response log entry.*
2. **Duplicate submission event.** The UI wires one click to two handlers. *Falsifier: duplicates appear only around network errors, not on every submission.*
3. **Replication lag reading a stale state.** *Falsifier: both rows exist in the primary with distinct ids.*

The evidence supports (1): duplicates cluster around error periods, differ in time, and carry distinct primary ids. (3) is excluded directly.

## Experiment

Make the create operation idempotent for the retry window, without changing the success contract.

- Accept a client-generated request key.
- Persist the key with the created row under a unique constraint.
- On a duplicate key, return the original row and status instead of creating a new one.
- Keep the key optional for existing callers, or version the contract explicitly.

## Verification

- Submit the same key twice and assert one row and equal responses.
- Submit two different keys with identical payloads and assert two rows.
- Simulate a lost response after commit and assert the retry returns the original row.
- Assert unauthorized callers cannot read another principal's row by guessing a key.

## Result

- Duplicate rows for retried submissions: reproducible → zero.
- Response body and status for the first submission unchanged.
- Duplicate creation with *different* keys still possible, and recorded as an explicit non-claim.

## General lesson

A retry is not a new intent. Correcting duplication requires an identity for the intent, not a guard in the client and not a uniqueness rule inferred from business fields.
