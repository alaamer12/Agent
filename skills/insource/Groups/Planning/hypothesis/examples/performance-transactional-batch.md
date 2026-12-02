# Case — Batch related writes

Domain: performance (operation count) with a correctness guardrail.

## Situation

A mark-all operation loads unread row IDs and updates each row with a separate request.

## Evidence

- 100 unread rows.
- 100 serial update requests.
- Existing storage supports bounded transactional batches.
- Sets above the batch limit already complete partially.

## Competing hypotheses

1. **The write loop is the cost.** One request per row dominates the operation. *Falsifier: a single update already covers every row.*
2. **The read is the cost.** Loading the IDs is the expensive half. *Falsifier: read operation count is one and independent of row count.*
3. **Atomicity is assumed and violated.** The loop presents as one action but commits row by row. *Falsifier: a failed item rolls back every earlier row.*

The observations support (1). (3) is the guardrail: the current partial-completion behavior is a contract that the experiment must not silently change.

## Experiment

Related updates should use the storage transaction boundary in bounded chunks while preserving user scope, timestamp semantics, response count, and existing partial-completion behavior above the limit.

- Project only IDs.
- Use one shared timestamp.
- Queue each bounded chunk in one transaction.
- Keep chunks sequential when later chunks depend on earlier success.
- Preserve the existing error contract.

## Verification

- Test 0, 1, 100, and limit+1 rows.
- Assert one batch per chunk and no direct per-row update calls.
- Inject a failed item and prove rollback within the failed chunk.
- Prove earlier successful chunks remain committed when that matches prior semantics.
- Assert the returned count and failure message are unchanged.

## Result

- Update requests: 100 → ceil(100 / limit).
- Returned count, error contract, and partial-completion semantics unchanged.
- Rollback scope: per chunk, as before.

## General lesson

A batch is a unit of transport. A transaction is a unit of meaning. Choose the transaction boundary from the contract, then size the batch from the limit — never the other way around.
