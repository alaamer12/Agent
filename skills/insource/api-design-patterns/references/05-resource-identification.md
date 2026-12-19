# 05: Resource Identification (Chapter 6)

## 1. First-Principles Motivation (The "Why")

Every addressable resource requires a unique identifier for lookups (`GET`), references, logs, and URLs. Defaulting to database `AUTO_INCREMENT` integers (`1, 2, 3...`) fails catastrophically on public Web APIs: attackers enumerate every resource sequentially to exploit any misconfigured ACL, business volume leaks publicly, IDs collide across shards, and humans cannot tell whether a `404` came from a deleted resource or a one-character typo.

---

## 2. The 7 Attributes of a Good Identifier

1. **Easy to Use:** URL-safe without escaping (avoid `/` or reserved URI characters inside the local ID segment).
2. **Unique (Scoped Explicitly):** Define whether uniqueness is per-parent (`books/1/pages/2` vs. `books/9/pages/2`), per-resource-type (`60-bit`), or globally unique (`120-bit`+).
3. **Permanent & Single-Use Forever:** Once assigned, an ID NEVER changes and is NEVER reused even after deletion. Otherwise `User.favoriteBook = "books/1234"` silently mutates meaning over time.
4. **Fast & Easy to Generate:** Predictable `O(1)` generation time (avoiding retry loops over small namespaces that slow down as the space fills).
5. **Unpredictable:** Cryptographically random (`CSPRNG`) over a large key space so attackers probing random IDs cannot discover valid or misconfigured resources.
6. **Readable, Shareable & Verifiable:** Survives phone calls, chats, and paper without visual lookalike confusion (`1`, `l`, `I`, `|`, `0`, `O`), AND carries a **checksum** so the server distinguishes **"valid ID that does not exist (`404`)"** from **"corrupted/mistyped ID that could never exist (`400`)"** (like ISBN check digits).
7. **Informationally Dense:** Pack maximum entropy per ASCII character without sacrificing readability (integers = ~3.3 bits/char; Hex/UUID = 4 bits/char; **Crockford Base32 = 5 bits/char**; Base64 = 6 bits/char but fails readability due to `I/l/1/+/=`).

---

## 3. Canonical Format: Crockford's Base32 + Base37 Mod-37 Checksum

### Why ASCII + Crockford's Base32?
- **String Data Type:** Best interoperability across JSON/HTTP/URLs.
- **ASCII Only:** Completely sidesteps Unicode NFC normalization ambiguities (Ch 5).
- **Crockford's Base32 Alphabet (32 chars):** `0123456789ABCDEFGHJKMNPQRSTVWXYZ`
  - Excludes **`I`**, **`L`**, **`O`** (visual confusion with `1` and `0`). Even though uppercase `L` is distinct, lowercase `l` looks like `1`.
  - Excludes **`U`** to reduce accidental English profanity in generated IDs.
  - **Forgiving Decoder:** Canonical output is uppercase, but decoding is **case-insensitive**, maps `i`/`I`/`l`/`L` -> `1`, maps `o`/`O` -> `0`, and ignores optional readability hyphens (`ahm6-a83h-enmp~` == `AHM6A83HENMP~`).
  - **Sort-Order Preserving:** Crockford Base32 preserves lexicographical sort order matching raw byte order!

### Fixed Sizing Math
Convert between 8-bit bytes and 5-bit Base32 chars via `base32Length = Math.ceil(bytes * 8 / 5)`:

- **Per-Resource-Type Uniqueness (~64-bit equivalent):** 12 Base32 chars (**60 bits**) + 1 checksum char = **13 chars** (e.g., `books/AHM6A83HENMP~`).
- **Global Uniqueness (UUID-equivalent, 122 bits):** 24 Base32 chars (**120 bits**) + 1 checksum char = **25 chars** (e.g., `books/64s36d-1n6rv-kge9g-c5h66~`).
- **Alias Disambiguation:** If your API supports named aliases alongside IDs, reserve a leading `"0"` prefix for generated IDs (+1 char) so aliases and IDs can never collide.

### Base37 Modulo-37 Checksum Algorithm
37 is the smallest prime > 32. Append 5 extra checksum characters (`*`, `~`, `$`, `=`, `U` -- case-insensitive `u`) to the Base32 alphabet:

```typescript
const CHECKSUM_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ*~$=U";

function calculateChecksum(bytes: Buffer): number {
  const intValue = BigInt(`0x${bytes.toString("hex")}`);
  return Number(intValue % 37n);
}

function generateIdWithChecksum(sizeBytes: number): string {
  const bytes = crypto.randomBytes(sizeBytes);
  const checksumChar = CHECKSUM_ALPHABET[calculateChecksum(bytes)];
  return base32Encode(bytes, "Crockford") + checksumChar;
}

function verifyId(identifier: string): boolean {
  const value = identifier.slice(0, -1);
  const checksumChar = identifier.slice(-1).toUpperCase();
  const buffer = Buffer.from(base32Decode(value, "Crockford"));
  return CHECKSUM_ALPHABET[calculateChecksum(buffer)] === checksumChar;
}
```

### Resource Type Prefix & Hierarchical Scope
- **Self-Describing Collection Prefix:** Prefix every ID with its plural collection name and `/` (e.g., `books/AHM6A83HENMP~`) so the ID itself reveals its resource type and maps directly to HTTP paths (`GET /books/AHM6A83HENMP~`).
- **Ownership-Only Hierarchy:** Include parent IDs ONLY for permanent ownership (`books/1/pages/2`). Never encode mutable location/association (`shelves/1/books/1`) because moving a book would violate ID permanence.
- **Scoped Uniqueness:** `books/1/pages/2` and `books/9/pages/2` are completely distinct full identifiers.

---

## 4. Implementation Details: Origin, Tombstoning & DB Storage

### Banning User-Chosen Identifiers (Default `T2`)
Letting API consumers choose IDs causes three major failures:
1. **Tombstone Confusion:** Users try to recreate a deleted resource with the same name and hit `409 Conflict` even though the resource "doesn't exist."
2. **PII Leakage:** Users put secrets or personal data into IDs (e.g., `harry-potter-8`, emails, SSNs). Internal systems treat IDs as opaque, non-secret telemetry logged in dashboards, traces, and metrics; purging PII from IDs later is nearly impossible.
3. **Predictability:** Humans choose sequential/guessable names, reintroducing enumeration attacks.

### Tombstoning (Guaranteeing Single-Use Forever)
- **Soft Deletion (Ch 25):** Keeps deleted records marked in DB; guarantees no reuse.
- **Hard Deletion + High Entropy:** With a 120-bit CSPRNG key space (~number of bacterial cells on Earth), random collisions are negligible; if strict tracking is still needed after legal data purge, retain a lightweight ID-only tombstone set or Bloom filter.

### Database Storage (Never Store the Checksum!)
- **Critical Rule:** **NEVER store the checksum character in the database.** Strip and validate it on ingress; recompute and append it on egress. If you ever upgrade the checksum algorithm, zero DB migration is required.
- **3 Storage Options (Best to Simplest):**
  1. **Integer (`INT64` / `BIGINT`):** Best indexing performance for <= 64-bit IDs (`byteBuffer.readBigInt64BE(0)`).
  2. **Raw Bytes (`BINARY(8)` / `BINARY(16)` / `BYTEA`):** Compact (no 8-bit-per-5-bit expansion), fast primary-key indexing for 120/128-bit IDs.
  3. **Canonical String (checksum stripped):** Simplest for key-value stores; preserves Crockford Base32 sort order.

---

## 5. UUIDs & Deep Exercise Insights

### Why Not Just Standard Hex UUIDv4?
1. **Overkill length** (36 chars with hyphens) when 60-bit per-type IDs suffice.
2. **Lower density** (Hex = 4 bits/char vs. Base32 = 5 bits/char).
3. **No built-in checksum** (cannot separate typo `400` from missing `404`).
- **Hybrid Best-of-Both:** Store standard 16-byte UUID natively in PostgreSQL/MySQL, but present **Crockford Base32-encoded UUID + Mod-37 checksum** on the wire!

### Exercise Insights (Ch 6.6)
- **Birthday Problem for 16-bit (2-byte, 65,536 space) IDs:** A 50% collision probability occurs after only ~`sqrt(2 * ln(2) * 65536) ≈ 301` IDs! Never undersize random ID spaces.
- **Distributed Collision-Free Small IDs:** Pre-allocate disjoint ranges/chunks to worker nodes (e.g., node A gets `0..999`, node B gets `1000..1999`) or use a distributed lease coordinator rather than a single hot counter.
- **Scaling Checksum Length:** For very long IDs where 1-in-37 false-accept rate is too loose, use a 2-character Base37 checksum (mod 1,369) or CRC-16/32 slice.

---

## 6. Cross-Chapter Contracts

- **Ch 6 -> Ch 7 (`Create`/`Replace`):** `Create` generates IDs server-side by default; `Replace (PUT)` creating new resources forces user-chosen IDs (one reason `Replace` never replaces `Create`).
- **Ch 6 -> Ch 17 (`Copy`/`Move`):** If user-chosen IDs are banned on `Create`, they MUST also be banned on `:copy` (otherwise `:copy` becomes a loophole!).
- **Ch 6 -> Ch 26 (`Request Dedup`):** Client-chosen `requestId` must still enforce Ch 6's format/entropy rules (`400` on `"1"` or `"abcd"`).
- **Ch 6 -> Ch 28 (`Resource Revisions`):** `revisionId` reuses Ch 6's 60-bit Crockford Base32 + checksum design (13 chars) instead of sequential numbers or timestamps.

---

## 7. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** String ASCII IDs with collection prefix, Crockford Base32 + Base37 Mod-37 checksum (computed on wire, never stored in DB), server-generated, permanent, never reused.
- **2026 Bridge:** **RFC 9562 UUIDv7** (time-ordered 48-bit Unix ms timestamp + 74 bits CSPRNG randomness) solves the B-tree page-splitting penalty of random UUIDv4 in PostgreSQL/MySQL while staying globally unique. You can store **UUIDv7** natively as `UUID`/`BINARY(16)` and optionally encode it as Crockford Base32 (similar to ULID/TypeID, e.g., `book_01h455vb4pex5vsknk084sn02q`) + checksum on the wire. Note: if creation-timestamp leakage is sensitive, stick to pure random IDs.
- **Audit Codes:** `API-040` (Sequential/predictable integer IDs exposed publicly), `API-041` (Reused identifier after deletion / no tombstoning), `API-042` (Mutable association encoded as hierarchical ID path), `API-043` (Checksum stored in database column), `API-044` (User-chosen IDs permitted without PII/predictability justification), `API-045` (IDs containing raw `/` or non-ASCII Unicode).
