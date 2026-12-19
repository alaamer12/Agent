# Examples 04: Batch, Purge, Pagination & Filtering (`BEFORE` vs. `AFTER`)

---

## Contrast 1: Partial-Success Unordered Batch vs. Atomic Ordered Batch (Ch 18)

### BEFORE (Partial Commit Mess + Hoisted Override Surprise)
```http
POST /chatRooms/r1:batchCreateMessages
{ "requests": [ { "parent": "chatRooms/r2", "resource": { "text": "A" } }, { "parent": "chatRooms/r1", "resource": { "text": "" } } ] }
-> 207 Multi-Status { "succeeded": [{ "id": "m9" }], "failed": [{ "error": "empty text" }] }
# Bug 1: Silently overrode parent r1 with r2!
# Bug 2: Committed item 1 while failing item 2 -> broken transactional invariant!
```

### AFTER (Collection-Targeted, Atomic Rollback, Strict Conflict Rejection, Order Preserved)
```http
POST /chatRooms/r1/messages:batchCreate
{ "requests": [ { "parent": "chatRooms/r2", "resource": { "text": "A" } } ] }
-> 400 Bad Request { "code": "BATCH_PARENT_CONFLICT", "detail": "Item 0 parent 'chatRooms/r2' conflicts with URL parent 'chatRooms/r1'." }

# Valid cross-parent atomic batch using explicit `-` wildcard:
POST /chatRooms/-/messages:batchCreate
{
  "requests": [
    { "parent": "chatRooms/r1", "resource": { "text": "First" } },
    { "parent": "chatRooms/r2", "resource": { "text": "Second" } }
  ]
}
-> 200 OK { "resources": [ { "id": "chatRooms/r1/messages/m1", "text": "First" }, { "id": "chatRooms/r2/messages/m2", "text": "Second" } ] }
```

---

## Contrast 2: Catastrophic `Purge` vs. Safe `force: false` Preview (Ch 19)

### BEFORE (One Typo Wipes Entire Collection!)
```http
POST /chatRooms/r1/messages:purge { "fliter": "archived = true" }
-> 200 OK { "deleted": 148200 }   # `filter` was undefined -> MATCHED AND WIPED EVERYTHING!
```

### AFTER (Default Preview + Non-Underestimated Count + Sample IDs + Strict Filter)
```http
# Step 1: Preview (force omitted -> defaults to false!)
POST /chatRooms/r1/messages:purge { "filter": "archived = true" }
-> 200 OK
{
  "purgeCount": 100,
  "purgeSample": ["chatRooms/r1/messages/m10", "chatRooms/r1/messages/m11", "..."]
}

# Step 2: Explicit execution after verifying count & sample
POST /chatRooms/r1/messages:purge { "filter": "archived = true", "force": true }
-> 200 OK { "purgeCount": 100 }
```

---

## Contrast 3: `OFFSET`/`LIMIT` + Loose Filter vs. Encrypted Cursor + Strict Hermetic Filter (Ch 21 & Ch 22)

### BEFORE (SQL Leakage, Duplicate Rows & Silent Typo Bug)
```http
GET /chatRooms?offset=20&limit=10&filter={"ttile":"Eng"}
# 1. New row inserted at head -> row #20 returned AGAIN on page 3!
# 2. Typo `ttile` silently returns `{ "results": [] }` with 200 OK!
# 3. `OFFSET 10000000` scans 10M rows and crashes DB!
```

### AFTER (Encrypted Opaque Cursor + Empty-Page Safe Loop + Strict AST Filter)
```http
# Typo in filter -> immediate 400 with exact offset!
GET /chatRooms?filter=ttile%3D%22Eng%22
-> 400 Bad Request { "code": "INVALID_FILTER_FIELD", "detail": "Unknown field 'ttile' at offset 0." }

# Valid sparse-scan intermediate page (0 items returned, NON-EMPTY nextPageToken -> KEEP PAGING!)
GET /chatRooms?maxPageSize=20&filter=endsWith(title,%22(eng)%22)
-> 200 OK { "results": [], "nextPageToken": "v1_enc_9f3a8c..." }

# Final page (empty/null nextPageToken -> STOP!)
GET /chatRooms?maxPageSize=20&pageToken=v1_enc_9f3a8c...&filter=endsWith(title,%22(eng)%22)
-> 200 OK { "results": [ { "id": "chatRooms/r9", "title": "Core (eng)" } ], "nextPageToken": null }
```

**Automated Test Assertion:**
```ts
test("pagination continues past empty intermediate page and rejects tampered token", async () => {
  const tampered = await api.get("/chatRooms?pageToken=eyJvZmZzZXQiOjEwfQ==");
  expect(tampered.status).toBe(400);
  expect(tampered.body.code).toBe("INVALID_PAGE_TOKEN");

  const collected: any[] = [];
  let token: string | null = null;
  do {
    const res = await api.get("/chatRooms", { params: { maxPageSize: 20, pageToken: token } });
    collected.push(...res.body.results);
    token = res.body.nextPageToken;
  } while (token); // ONLY terminate when nextPageToken is null/empty!
  expect(collected.length).toBeGreaterThan(0);
});
```

**Same contract — Python:**
```python
def test_pagination_passes_empty_pages_and_rejects_tampered_token(client):
    tampered = client.get("/chatRooms", params={"pageToken": "eyJvZmZzZXQiOjEwfQ=="})
    assert tampered.status_code == 400
    assert tampered.json()["code"] == "INVALID_PAGE_TOKEN"

    collected, token = [], None
    while True:  # ONLY terminate on empty nextPageToken — never on an empty results page!
        res = client.get("/chatRooms", params={"maxPageSize": 20, "pageToken": token}).json()
        collected.extend(res["results"])
        token = res.get("nextPageToken") or None
        if token is None:
            break
    assert collected
```

**Same contract — Go:**
```go
func TestPaginationPassesEmptyPagesAndRejectsTamperedToken(t *testing.T) {
	tampered := do("GET", "/chatRooms?pageToken=eyJvZmZzZXQiOjEwfQ==", "")
	assertStatus(t, tampered, 400)
	assertCode(t, tampered, "INVALID_PAGE_TOKEN")

	var collected []any
	token := ""
	for { // ONLY terminate on empty nextPageToken — never on an empty results page!
		page := decodeBody(t, doJSON(t, "GET",
			"/chatRooms?maxPageSize=20&pageToken="+url.QueryEscape(token), ""))
		collected = append(collected, page["results"].([]any)...)
		token, _ = page["nextPageToken"].(string)
		if token == "" {
			break
		}
	}
	if len(collected) == 0 {
		t.Fatal("expected non-empty collection")
	}
}
```
