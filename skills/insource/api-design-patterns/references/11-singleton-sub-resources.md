# 11: Singleton Sub-Resources (Chapter 12)

## 1. First-Principles Motivation (The "Why")

Some data clearly belongs to a single parent resource (1:1 cardinality), yet storing it as an inline property on that parent degrades performance, security, or concurrency. Three primary triggers justify splitting an attribute into a **Singleton Sub-Resource**:

1. **Size or Complexity:** The attribute dwarfs the parent resource (e.g., an ACL list with thousands of rules on a `Document`, or raw binary bytes on an S3-style `Object` separated from `ObjectMetadata`). Returning it on every `ListDocuments` wastes massive bandwidth and compute.
2. **Security Isolation:** The attribute has radically stricter access controls than the parent (e.g., `Employee.compensation` vs. `Employee.nickname`/`hometown`/`phone`). Splitting enables clean method/path-level IAM policies without field-level redaction gymnastics.
3. **Volatility (Write Contention):** The attribute mutates orders of magnitude faster than the rest of the parent (e.g., a ride-sharing `Driver`'s GPS `location` updates every second while `licensePlate` and `name` rarely change). Keeping them together causes constant write contention, lock conflicts, and ETag invalidations.

---

## 2. Formal Contract: Hybrid of Resource & Property

A Singleton Sub-Resource behaves like a **separate resource** for reading/writing, and like a **parent property** for creation/deletion:

| Standard / Custom Method | Behavior | Supported? | If Called When Unsupported |
|---|---|---|---|
| `Get<Singleton>` | `GET /{id=drivers/*/location}` | **Yes** (acts like Resource) | - |
| `Update<Singleton>` | `PATCH /{resource.id=drivers/*/location}` | **Yes** (acts like Resource, with `FieldMask`) | - |
| `Reset<Singleton>` | `POST /{id=drivers/*/location}:reset` | **Recommended** (restores creation defaults atomically) | - |
| `Create<Singleton>` | Implicitly created with parent | **No** (acts like Property) | `405 Method Not Allowed` |
| `Delete<Singleton>` | Cascade-deleted with parent | **No** (acts like Property) | `405 Method Not Allowed` |
| `List<Singletons>` | Always cardinality 1 | **No** | `405 Method Not Allowed` |

```typescript
abstract class RideSharingApi {
  @post("/drivers")
  CreateDriver(req: CreateDriverRequest): Driver;

  @delete("/{id=drivers/*}")
  DeleteDriver(req: DeleteDriverRequest): void;

  // Singleton sub-resource: addressed by its own unique ID `drivers/1/location` (NOT parent!)
  @get("/{id=drivers/*/location}")
  GetDriverLocation(req: GetDriverLocationRequest): DriverLocation;

  @patch("/{resource.id=drivers/*/location}")
  UpdateDriverLocation(req: UpdateDriverLocationRequest): DriverLocation;

  @post("/{id=drivers/*/location}:reset")
  ResetDriverLocation(req: ResetDriverLocationRequest): DriverLocation;
}

interface DriverLocation {
  id: string;         // Deterministic: "drivers/1/location"
  lat: number | null;
  long: number | null;
  updateTime: Date;
}
```

---

## 3. Deep Edge-Case Dissection & Exercise Traps (Ch 12.5)

1. **Zero Explicit Initialization & Sane Defaults:** Immediately after `POST /drivers` returns `drivers/1`, `GET /drivers/1/location` MUST succeed with sensible default values (`{ lat: null, long: null }`). Never require a separate `InitDriverLocation` call.
2. **No Atomic Parent + Singleton Initialization:** You CANNOT pass initial `DriverLocation` fields inside `CreateDriver`. Why? The entire goal of splitting is isolation (separate security boundary, storage shard, or write path). Setting it requires a separate `PATCH /drivers/1/location`.
3. **Why `:reset` Instead of Repurposing `DELETE` (Exercise 3)?** Calling `DELETE /drivers/1/location` implies the resource disappears and subsequent `GET` returns `404` -- which violates the singleton invariant ("always exists while parent exists"). `POST :reset` explicitly restores creation defaults while keeping the resource alive and returning the reset representation.
4. **Cascading Delete Behavior (Including LRO & Soft Delete):**
   - When `DELETE /drivers/1` completes, `GET /drivers/1/location` immediately returns `404 Not Found`.
   - **Warning:** If cascading deletion feels surprising to consumers, the concept is NOT a singleton sub-resource!
   - If parent deletion is an **LRO** (Ch 10), the singleton disappears only once the parent deletion LRO finishes.
   - If parent uses **Soft Deletion** (Ch 25), the singleton stays alive until the parent is expunged/expired.
5. **Hierarchy Restrictions (`T1`):**
   - **No Root-Level Singletons:** A singleton MUST have a parent resource (`/settings` at root is banned). A root singleton acts as a **global shared lock** concentrating all API write contention onto one record across all tenants.
   - **No Singleton Inside a Singleton (Exercise 4):** Never nest `/drivers/1/profile/location`. Make them **siblings** under the full parent (`/drivers/1/profile` and `/drivers/1/location`); nesting adds zero ownership value and deepens paths needlessly.
6. **Singular Path Segment + Resource ID:** Notice the URL uses the **singular** name (`/location`, not `/locations`) and `GetDriverLocationRequest` takes `id: string` (`"drivers/1/location"`), NOT `parent: string`.

---

## 4. Trade-Offs & Anti-Use Cases

- **Loss of Atomicity:** You can no longer atomically create or update both the parent and the singleton in one call. (This is by design; accept it intentionally.)
- **Cardinality Locked to Exactly 1:** If "1 location" might soon become "list of saved locations" or "history of locations", model a normal subcollection (`/drivers/*/locations`) instead.
- **When Size Alone Is the Only Issue:** If you only want to save bandwidth occasionally without security/volatility isolation, `FieldMask` partial retrieval (Ch 8) with an excluded-by-default field may be simpler than splitting a singleton.

---

## 5. Cross-Chapter Contracts

- **Ch 12 -> Ch 5 (Custom Data Types):** Group small static fields into an inline custom type (`SecurityConfig`); promote to Singleton Sub-Resource only when size, security, or volatility demands isolation.
- **Ch 12 -> Ch 7 (Standard Methods):** Canonical example where `405 Method Not Allowed` applies to omitted `Create`/`Delete`/`List`.
- **Ch 12 -> Ch 9 (Custom Methods):** Read-only `GET` custom methods should often be reconsidered as Singleton Sub-Resources.

---

## 6. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** Hybrid resource supporting `Get`, `Update`, and optional `:reset` only; parent required (full resource, never root or another singleton); implicit creation and cascading deletion tied to parent.
- **2026 Bridge:** Matches **Google AIP-156** (Singleton Resources). In multi-tenant SaaS APIs, attach tenant-wide settings under `/organizations/{orgId}/settings` or `/projects/{projectId}/config` rather than a root `/settings` singleton.
- **Audit Codes:** `API-100` (Singleton sub-resource implements `Create`, `Delete`, or `List`), `API-101` (Root-level global singleton without tenant/parent anchor), `API-102` (Singleton nested as child of another singleton), `API-103` (`DELETE` repurposed to reset singleton instead of `POST :reset`), `API-104` (Singleton uses plural collection segment or `parent` request field instead of singular `id`), `API-105` (High-volatility or high-security attribute left inline on parent causing contention/IAM leaks).
