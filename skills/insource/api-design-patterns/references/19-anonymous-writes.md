# 19: Anonymous Writes (Chapter 20)

## 1. First-Principles Motivation (The "Why")

Resource-oriented APIs assume every piece of written data is an individually addressable resource with a permanent unique ID, `Get`, `Update`, and `Delete`. That model breaks down for **high-volume analytical, telemetry, log, and time-series ingestion** (e.g., BigQuery, InfluxDB, clickstream counters). Assigning a unique ID to every metric data point is like **"individually wrapping and labeling each grain of rice instead of buying a 5-pound bag."** Consumers never call `GetDataPoint(id)` -- they query **aggregates** (counts, averages, percentiles over time windows).

---

## 2. Formal Contract

```typescript
abstract class ChatRoomApi {
  // Single anonymous entry write (targets the collection, returns void / 202 Accepted)
  @post("/{parent=chatRooms/*}/statEntries:write")
  WriteChatRoomStatEntry(req: WriteChatRoomStatEntryRequest): void;

  // Bulk anonymous entry ingestion (batch version, also returns void / 202 Accepted)
  @post("/{parent=chatRooms/*}/statEntries:batchWrite")
  BatchWriteChatRoomStatEntry(req: BatchWriteChatRoomStatEntryRequest): void;
}

interface ChatRoomStatEntry {
  // NO `id` field! Entries are unaddressable.
  name: string;
  value: number | string | boolean | null;
}

interface WriteChatRoomStatEntryRequest {
  parent: string;
  entry: ChatRoomStatEntry; // Named `entry`, NOT `resource`!
  requestId?: string;       // Optional deduplication (Ch 26)
}

interface BatchWriteChatRoomStatEntryRequest {
  parent: string;
  requests: WriteChatRoomStatEntryRequest[];
}
```

### Mandatory Naming & Structural Rules
1. **Terminology Shift (`entry`, NOT `resource`):** Rename the payload field from `resource` to `entry` and avoid naming the type as an addressable resource so consumers immediately understand entries have **no ID, no `Get`, no `Update`, and no `Delete`**.
2. **Collection-Targeted URL:** `POST /{parent=chatRooms/*}/statEntries:write` (NOT `/chatRooms/1:writeStatEntry`). Even though `statEntries` is not a CRUD resource collection, targeting the collection enables clean `:batchWrite` and `:purge` extensions.
3. **One-Way Street:** Data ingested via `:write` cannot be individually retrieved, modified, or deleted afterward -- only read via aggregate endpoints (e.g., `GetEntryCount`, dashboard query methods) or bulk-purged.
4. **Return `void` (Zero Body) + `200 OK` or `202 Accepted`:** There is no created resource to return. Use **`202 Accepted`** when communicating that the entry entered an asynchronous analytics pipeline and will not appear in aggregates immediately.

---

## 3. Deep Edge-Case Dissection: Consistency & The LRO Anti-Pattern (`T1`)

### Why `:write` Is Explicitly Eventually Consistent
- Standard `Create` demands strong `read-your-writes` consistency (Ch 7).
- Because anonymous entries are only read via shared aggregates (`count`, `avg`), a caller cannot even isolate their own individual point from concurrent writers anyway, and waiting for multi-stage streaming pipelines (Kafka -> Flink -> BigQuery) would destroy write latency. Returning immediately before pipeline materialization is completely valid and expected.

### Why `:write` MUST NEVER Return an LRO (`Operation`) (Ch 20.3.1 & Exercise 2)
Returning an `Operation` for each `:write` call fails for two fundamental reasons:
1. **Untrackable:** An entry has no unique ID, so tracking one anonymous point through an aggregating streaming pipeline to know when it is "done" is often technically impossible.
2. **Self-Defeating Resource Explosion:** The entire reason we avoided standard `Create` was to stop allocating/persisting a unique addressable record for every single metric point. Creating a persisted `Operation` resource for every `:write` simply shifts the exact storage/compute explosion into `/operations/*`!

### Preventing Duplicate Ingestion (Exercise 1)
When retrying dropped `:write` calls could double-count metrics or financial telemetry, attach **`requestId`** (Ch 26 Request Deduplication) rather than inventing fake resource IDs.

---

## 4. Trade-Offs & Anti-Use Cases

- **Narrow Domain Fit:** Use `:write` ONLY for genuine append-only telemetry, logs, events, and analytical time-series data.
- **Anti-Use Case:** Never use `:write` for transactional business records (`Order`, `Payment`, `AuditEvent` that must be queried or corrected individually) -- once you need `Get` or `Delete` on a single entry, you need a real resource with standard `Create`.

---

## 5. Cross-Chapter Contracts

- **Ch 20 -> Ch 7 (`Create`):** Clean escape hatch when a storage system is inherently eventually consistent and unaddressable.
- **Ch 20 -> Ch 10 (`LRO`):** Explicit ban on combining `:write` with LROs.
- **Ch 20 -> Ch 18 (`Batch`) & Ch 26 (`Dedup`):** Pair `:write` with `:batchWrite` for high throughput and `requestId` for exactly-once ingestion.

---

## 6. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** Custom `POST /{parent}/entries:write` and `:batchWrite` taking `entry` (no `id`), returning `void` with `202 Accepted` (eventual consistency), NEVER returning LROs.
- **2026 Bridge:** Aligns with OpenTelemetry/Cloud Monitoring `WriteTimeSeries` and ClickHouse/BigQuery streaming ingest endpoints. Always enforce hard batch payload size limits (e.g., max 1,000 entries or 1 MB per `:batchWrite`) and return `429 Too Many Requests` + `Retry-After` (Ch 29) under backpressure.
- **Audit Codes:** `API-180` (High-volume telemetry/log data forced into standard `Create` with unused resource IDs), `API-181` (Anonymous `:write` returns an LRO `Operation` creating storage explosion), `API-182` (`:write` payload field misleadingly named `resource` instead of `entry`), `API-183` (`:write` targets parent resource instead of entry collection), `API-184` (Transactional individually-mutable record misclassified as anonymous `:write`).
