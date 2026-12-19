# 22: Importing and Exporting (Chapter 23)

## 1. First-Principles Motivation (The "Why")

Standard methods (`List`, `Create`) and `Batch` operations route all bytes **through an intermediate client/application server** (`Storage -> App Server -> API` or `API -> App Server -> Storage`). At gigabytes or terabytes, forcing a remote application server to act as a middleman wastes huge bandwidth, compute, and custom ETL code -- like driving to the grocery store for every glass of milk instead of keeping a carton in the fridge. **Import and Export** custom methods let the **API service transfer bytes directly with an external storage system** (S3, GCS, Azure Blob, Samba).

---

## 2. Formal Contract: Orthogonal Config Separation

The core architectural insight of Ch 23 is **strictly decoupling TWO orthogonal responsibilities** so storage backends and serialization formats evolve independently:

1. **Transport (`DataSource` / `DataDestination`):** Polymorphic interfaces (Ch 16) describing *how to connect and locate bytes* in external storage. (Separate read vs. write interfaces because reads use **globs** like `folder/messages.*.csv` while writes use **prefixes** like `exports/2026/`!)
2. **Transformation (`<Resource>InputConfig` / `<Resource>OutputConfig`):** Per-resource interfaces describing *how to convert between raw bytes and API resources* (`contentType`, `compressionFormat`, `encryptionConfig`, `filenameTemplate`, `maxFileSizeMb`).

```typescript
abstract class ChatRoomApi {
  // Always return LROs (Ch 10) -- bulk transfers are never guaranteed instantaneous!
  @post("/{parent=chatRooms/*}/messages:export")
  ExportMessages(req: ExportMessagesRequest):
    Operation<ExportMessagesResponse, ExportMessagesMetadata>;

  @post("/{parent=chatRooms/*}/messages:import")
  ImportMessages(req: ImportMessagesRequest):
    Operation<ImportMessagesResponse, ImportMessagesMetadata>;

  // Variant: importing non-addressable training data into a single resource
  @post("/{id=virtualAssistants/*}:importTrainingData")
  ImportTrainingData(req: ImportTrainingDataRequest):
    Operation<ImportTrainingDataResponse, ImportTrainingDataMetadata>;
}

interface ExportMessagesRequest {
  parent: string;
  outputConfig: MessageOutputConfig;
  dataDestination: DataDestination;
  filter?: string; // Sits NEXT TO outputConfig (selection != byte serialization!)
}

interface ImportMessagesRequest {
  parent: string;
  inputConfig: MessageInputConfig;
  dataSource: DataSource;
  // NO `filter` field on Import!
}

interface DataSource { type: string; }
interface S3Source extends DataSource {
  type: "s3";
  bucketId: string;
  mask: string | string[]; // Glob pattern(s)
}

interface DataDestination { type: string; }
interface S3Destination extends DataDestination {
  type: "s3";
  bucketId: string;
  objectPrefix?: string;   // Output directory prefix
}
```

*Never dump all storage credentials/options into one giant flat config object* (that leads to reusing one `password` field for both S3 secret keys and Samba passwords!).

---

## 3. CRITICAL DISTINCTION: Import/Export != Backup/Restore (`T1`)

Confusing Import/Export with Backup/Restore causes severe production incidents. Every behavioral rule in Ch 23 flows directly from this distinction:

| Dimension | Import / Export (Ch 23) | Backup / Restore |
|---|---|---|
| **Goal** | Simple, stateless data mover cutting out the client middleman (equivalent to `List` -> storage or storage -> `BatchCreate`). | Atomic point-in-time state preservation and exact disaster recovery. |
| **Consistency** | May produce a **time smear** (e.g., exporting `{A, B, D}` when `A` and `D` never coexisted!) unless underlying storage natively supports snapshots. | MUST be a strict point-in-time consistent snapshot. |
| **Identifiers (`id`)** | **Export** may include `id` for provenance. **Import MUST IGNORE `id`** (when server-generated IDs are enforced, Ch 6) and mint brand-new IDs! | Preserves exact IDs and performs full collection replacement. |
| **Related / Child Resources** | **Single resource type ONLY** (typically leaf resources like `Message`, NOT `ChatRoom` + child `Message`s). | Captures entire parent-child graph and cross-references atomically. |

---

## 4. Deep Edge-Case Dissection & Failure Recovery

### 4.1 Export Failures (Safe to Retry, NEVER Delete Partial Files!)
- Retrying a failed `:export` is always safe (each run is independent; exports already accept a smear).
- **Counterintuitive Rule: Leave Partial Exported Files Alone!** Do NOT attempt to delete partially written objects in S3/GCS when an export fails mid-way:
  1. Following least-privilege security, the API service often should NOT even hold `delete` permissions on the customer's external bucket!
  2. The API cannot judge whether 99.9% of a 10 TB export is worthless or valuable to the user. Let the storage owner decide whether to inspect or clean up partial files (accepting the edge case of bucket space exhaustion).

### 4.2 Import Failures & Retry Deduplication (`importRequestId`)
- **Validation Failures:** Not transient; retrying won't fix bad rows. Report failing entries cleanly inside the LRO `OperationError` / result details.
- **Transient Mid-Flight Failures:** If the storage backend cannot wrap 10M imported rows in one atomic DB transaction, retrying `:import` after a crash will **create duplicate resources** (because resource `id`s are ignored on import!).
- **Canonical Fix (`importRequestId`):** Allow each serialized record in the input file to include a unique **`importRequestId`** (applying Ch 26 Request Deduplication per record!):
  `{ "importRequestId": "abc", "sender": "users/1", "content": "hi" }`
  The API caches seen `importRequestId`s and skips already-imported records on retry. Optionally offer an `OutputConfig` flag to inject `importRequestId` during export for safe round-tripping.

### 4.3 Filtering: YES on Export, NO on Import!
- **Export (`filter` Supported):** Exporting is equivalent to `List` routed to storage, so `filter` belongs right on `ExportMessagesRequest` -- placed **sibling to `outputConfig`** (not inside it) because selecting resources precedes serializing bytes.
- **Import (`filter` BANNED):** Filtering ingress data forces the API to download, decrypt, decompress, and deserialize discarded bytes, AND breaks completely on output-only server-computed fields (`createTime`, derived fields). Callers must filter/transform data *before* invoking `:import`.

---

## 5. Trade-Offs & Anti-Use Cases

- **No Multi-Resource ETL:** If moving data requires joining/transforming multiple resource types, an application/ETL pipeline is genuine business logic, NOT a dumb middleman -- do not force it into `:import`/`:export`.
- **Consistent Export Without Snapshots:** If your DB lacks snapshots AND a smear is strictly unacceptable, the only alternative is temporarily disabling writes during export (as Google Cloud Datastore historically advised).

---

## 6. Cross-Chapter Contracts

- **Ch 23 -> Ch 10 (LROs):** Both `:import` and `:export` MUST return `Operation<Response, Metadata>`.
- **Ch 23 -> Ch 16 (Polymorphism):** `DataSource` and `DataDestination` are canonical polymorphic interfaces using `type: string`.
- **Ch 23 -> Ch 22 (Filtering):** Export reuses Ch 22 `filter` syntax; Import forbids it.
- **Ch 23 -> Ch 26 (Dedup):** `importRequestId` prevents duplicate creation when retrying failed non-transactional imports.

---

## 7. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** `POST /{parent}/collection:import` and `:export` returning LROs; separate polymorphic `DataSource`/`DataDestination` from `InputConfig`/`OutputConfig`; single resource type; ignore `id` on import; use `importRequestId` for retry safety; never delete partial export artifacts; `filter` on export only.
- **2026 Bridge:** Never pass raw long-lived S3/GCS secret keys inline inside `DataSource`/`DataDestination` bodies (risk of logging/leakage); reference IAM roles, workload identity, or pre-registered `StorageCredential` / `Connection` resources instead, and support streaming NDJSON (`application/x-ndjson`) and Parquet as `contentType` values.
- **Audit Codes:** `API-210` (`:import`/`:export` runs synchronously instead of returning an LRO), `API-211` (Storage transport and byte-serialization options collapsed into one flat config interface), `API-212` (`:import` exposes a `filter` parameter), `API-213` (`:export` places `filter` inside `OutputConfig` instead of request root), `API-214` (`:import` fails to ignore source `id` when user-chosen IDs are banned, or lacks `importRequestId` dedup), `API-215` (`:export` attempts to delete partial external files on failure), `API-216` (Import/Export misrepresented as consistent point-in-time Backup/Restore).
