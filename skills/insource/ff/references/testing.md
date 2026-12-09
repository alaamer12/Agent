# Testing flagged features

A toggle is only as safe as both of its states. Treat ON and OFF as two products, each proven on its own. Testing only ON creates brittle rollouts; testing only OFF hides regressions until the ramp.

## Contents
- The minimum bar
- OFF tests: prove absence, not just invisibility
- ON tests
- Failure tests: provider down, key missing, wrong type
- Handling combinations without exploding
- Multiple platforms
- Test seams and overrides
- Hard-off: tombstone tests and parked originals
- CI matrix and release evidence
- Observability checks
- Retiring tests with the flag

## The minimum bar

1. **OFF**: every inventory entry point is unreachable, no work runs, nothing leaks.
2. **ON**: the feature works end to end.
3. **Failure**: provider outage / unknown key / wrong type resolves to the documented safe default.
4. **Regression**: the existing suite passes in the *current production flag configuration* (the state that actually ships).
5. **Invariant**: at least one test named for the contract (`test_<key>_unreachable_when_off`) that survives refactors.

## OFF tests: prove absence, not just invisibility

A hidden button is not an OFF test. Test through the real interface at every entry point from the inventory:

```python
@pytest.mark.parametrize("method,path", [
    ("POST", "/v1/exports"), ("GET", "/v1/exports"), ("GET", "/v1/exports/123"),
])
def test_exports_unreachable_when_off(client, flags, method, path):
    flags.set("billing.bulk-export", False)
    resp = client.request(method, path, headers=auth_headers(role="admin"))  # even a fully privileged caller
    assert resp.status_code == 404
    assert resp.json() == client.get("/v1/this-never-existed").json()       # indistinguishable from nonexistent

def test_export_job_not_scheduled_when_off(flags, scheduler):
    flags.set("billing.bulk-export", False)
    assert "export_build" not in scheduler.registered_consumers()
```

```ts
test("exports route absent when off", async () => {
  flags.set("billing.bulk-export", false);
  const res = await request(app).post("/v1/exports").set(adminAuth);
  expect(res.status).toBe(404);
  expect(res.body).toEqual((await request(app).post("/v1/nope").set(adminAuth)).body);
});
```

Also assert, where applicable:
- No job runs and no events/emails/webhooks are produced.
- The client-facing flag payload does not contain the off flag or its name.
- Production build output does not contain the feature's code or strings (`grep` the built bundle in CI for the feature's identifiers).
- Schema/OpenAPI output does not list the endpoints.
- Direct service-to-service paths and deep links also refuse.
- Test as an **admin** and as **unauthenticated**: privileged callers are the ones tempted to bypass.

## ON tests

End-to-end through the real path with the flag ON. Keep them at the level where the feature's value is visible (API/integration/e2e); unit tests of the new code itself usually don't need the flag at all, because the new code is a separate unit.

## Failure tests

```python
def test_flag_provider_failure_uses_safe_default(monkeypatch):
    monkeypatch.setattr(provider, "get_bool", raise_timeout)
    assert is_enabled("billing.bulk-export", ctx) is False        # release flag: safe default off

def test_unregistered_flag_key_fails_loudly():
    with pytest.raises(KeyError):
        is_enabled("billing.bulk-exprot", ctx)                      # typo must not silently default
```

For kill switches the safe default is *on*; test that too. Also test startup with the provider unreachable.

## Handling combinations without exploding

Two flags are four states; ten flags are over a thousand. You do not need all combinations. Choose a defined set:

1. **Everything as in current production.**
2. **Everything as planned for the next release.**
3. **All flags OFF** and **all flags ON** (cheap smoke tests; catches most accidental coupling).
4. **Each flag alone** ON with the rest at production values.
5. **Pairs of flags that touch the same code or data** (pairwise/all-pairs for interacting groups).
6. **Documented partial states** (e.g. read-only mode) each as its own scenario.

Reduce the problem structurally too: keep flags independent, avoid nesting one flag's meaning inside another, and retire flags promptly so the matrix shrinks.

## Multiple platforms

- Run OFF and ON for **each platform that has client code** (web, iOS, Android, desktop OSes) and the server OFF checks once; a flag can be correct on the server and wrong in one client.
- **Old-client contract tests:** simulate previous app builds (version/capability headers) against the *current* server, with the flag ON, OFF and the feature closed; assert graceful behavior and no crashes on 404/410.
- **Mobile/desktop client states:** first launch offline (compiled-in default), cached value within TTL, cached value past TTL with no network, provider failure.
- **Platform guards are not flag states:** test capability checks (e.g. an OS without an API) on their own.
- **Kill-switch drill:** flip the flag and measure how long a connected device takes to obey; record the number in the dossier.
- A platform with its rule at 0% still needs its OFF test: it proves the dark code is inert.

## Test seams and overrides

- Give tests a way to set flags without a network: an in-memory provider, a test data source, or an injected decision object (inversion of decision makes this trivial).
- Prefer a per-test override (fixture/annotation) that is reset automatically, so tests don't leak flag state into each other.
- Keep the code for each branch in separate functions/classes so the branches can be unit-tested without mocking the flag at all.

## Hard-off: tombstone tests and parked originals

When a feature is closed by code changes:

- **Tombstone test** asserts absence (404 on every old entry point, consumer not registered, no scope in defaults). It is the executable form of "this is closed".
- **Park the original tests** rather than deleting them — a skip marker (`@pytest.mark.ff_<key>`, `describe.skip`), or a `_dormant/` folder excluded from collection. They show exactly how the feature behaved and are the fastest way to prove a reopen worked.
- List both in the dossier's Verification section and in the inventory (state `added` for the tombstone).
- On reopen: delete the tombstone, un-park the originals, run them, then fix whatever drifted.

## CI matrix and release evidence

- Run the suite in the **OFF** configuration and the **production** configuration at least; add ON for flags in active rollout.
- A flag that reaches production needs: an owner, a review date, automated tests for both states, a tested safe default, and an exercised rollback path. A one-line sign-off in the PR is enough:

> Flag `<key>`: tested ON and OFF, safe default tested, owner `<team>`, review by `<date>`, rollback = set flag to off (exercised in CI), dossier at `docs/feature-flags/<key>/`.

- For `ff_check.py`: standard tier runs it on PRs; scale uses `--strict` so overdue reviews and missing tickets fail the build. Run `--drift` on a schedule (weekly/monthly) so drift is caught while it's small. Lite projects can skip CI entirely.

## Observability checks

For soft-gate rollouts, tag metrics (latency, errors, conversion) with the flag variant so old and new paths can be compared side by side, and watch them at each ramp step. Define abort conditions before ramping (e.g. error rate +X% vs control) and verify the rollback actually returns metrics to baseline.

## Retiring tests with the flag

When the flag is retired: keep the tests of the winning behavior, delete the tests of the losing branch and of the flag mechanics, and remove the tombstone/invariant test if the feature is gone for good. Unclear which tests are branch-specific vs behavior-specific? Read what each asserts: if it asserts the losing behavior, it goes.
