# 13: Association Resources (Chapter 14)

## 1. First-Principles Motivation (The "Why")

One-to-many relationships fit cleanly into a single foreign-key property (`database.projectId`). **Many-to-many relationships** (e.g., `User` <-> `Group`, `Student` <-> `Course`) cannot be safely inlined as unbounded arrays (`group.memberIds[]` explodes at 100k members and creates dual-source consistency bugs). Furthermore, real-world associations almost always carry **relationship metadata** (e.g., `role: "admin"`, `joinTime`, `expireTime`). Exposing the relational **join/link table** as a first-class **Association Resource** gives full CRUD flexibility, bidirectional symmetry, and rich metadata storage.

---

## 2. Formal Contract & API Surface

```typescript
abstract class GroupApi {
  // Core Association Resource CRUD (top-level collection, NO parent!)
  @post("/memberships")
  CreateMembership(req: CreateMembershipRequest): Membership;

  @get("/{id=memberships/*}")
  GetMembership(req: GetMembershipRequest): Membership;

  @patch("/{resource.id=memberships/*}")
  UpdateMembership(req: UpdateMembershipRequest): Membership;

  @delete("/{id=memberships/*}")
  DeleteMembership(req: DeleteMembershipRequest): void;

  @get("/memberships")
  ListMemberships(req: ListMembershipsRequest): ListMembershipsResponse;

  // Optional convenience Association Alias Methods (implied required filter)
  @get("/{groupId=groups/*}/users")
  ListGroupUsers(req: ListGroupUsersRequest): ListGroupUsersResponse;

  @get("/{userId=users/*}/groups")
  ListUserGroups(req: ListUserGroupsRequest): ListUserGroupsResponse;
}

interface Membership {
  id: string;
  groupId: string;     // Reference ID only (output-only / immutable after creation!)
  userId: string;      // Reference ID only (output-only / immutable after creation!)
  role: string;        // Relationship metadata (mutable via PATCH)
  expireTime: Date;    // Relationship metadata (mutable via PATCH)
}
```

### Naming the Association Resource
1. Prefer natural domain nouns first (`CourseEnrollment`, `CourseRegistration`, `Subscription`).
2. When no natural noun exists (e.g., teachers/TAs/lab assistants on a course), use `<Resource>Membership` or `<Resource>Association` (or plain `Membership` when unambiguous in context).

### Standard Methods Required
| Method | Purpose | Required? |
|---|---|---|
| `Create` | Joins the two resources (`user` joins `group`) | **Yes** |
| `Delete` | Removes the association (`user` leaves `group`) | **Yes** |
| `List` | Queries associations (with `filter: "groupId: 2"`) | **Yes** |
| `Get` | Inspects metadata of one relationship | Only if relationship carries metadata |
| `Update` | Modifies relationship metadata (`role`, `expireTime`) | Only if relationship carries metadata |

---

## 3. Deep Edge-Case Dissection & Exercise Traps (Ch 14.5)

### 3.1 Composite Uniqueness Constraint (`409 Conflict`)
Normally `409 Conflict` fires only on duplicate primary `id`. For an association resource, **the pair `(userId, groupId)` itself is a uniqueness key**: calling `CreateMembership({ userId: "Jimmy", groupId: "2" })` a second time MUST fail with **`409 Conflict`**, even though server-generated `id` values would differ!

### 3.2 Immutable Read-Only Reference Fields (`userId`, `groupId`)
You MUST NOT mutate an existing `Membership` to re-point it from Jimmy to Sally (or from Group 2 to Group 3). To change who is linked, delete the old `Membership` and create a new one.
- **Book Behavior on `UpdateMembership`:** Treat `userId` and `groupId` as **output-only / immutable** -- if a caller passes `UpdateMembership({ id, userId: "Sally", role: "user" })`, silently ignore `userId` and update only `role` for Jimmy! *(Note: document clearly as immutable/output-only so SDKs omit them from update inputs.)*

### 3.3 Association Alias Methods (Naming Rule!)
To spare callers from filtering `ListMemberships` and mapping IDs manually, optionally expose alias endpoints returning the **target resources** (`User[]` or `Group[]`):
- **Naming Pattern:** `List<SingularOwner><PluralTarget>()`
  - `ListGroupUsers({ groupId })` (`GET /groups/{id}/users`) -> returns `User[]` in that group.
  - `ListUserGroups({ userId })` (`GET /users/{id}/groups`) -> returns `Group[]` the user belongs to.

### 3.4 Referential Integrity Policy (Choosing Between the 4 Relational Options)
| Option | Behavior on Deleting `User` or `Group` | Verdict for Association Resources |
|---|---|---|
| **Cascade** | Auto-delete all pointing `Membership`s | **Avoid** (risk of deletion avalanche across billions of links). |
| **Set Null** | Set `userId = null` on pointing `Membership`s | **Avoid** (write stampede + meaningless half-null membership rows). |
| **Restrict** | Fail with **`412 Precondition Failed`** while associations exist | **Acceptable** (clean for strict domains where caller removes memberships first). |
| **Do Nothing** | Delete target; leave dangling pointer in `Membership` | **Acceptable** (matches Ch 13; scales infinitely without write storms). |

### 3.5 Exercise 2 Trap: Leave-and-Rejoin History Without Duplicate Active Presences
If a chat app must track historical joins/leaves *while* forbidding a user from holding two active memberships in the same room simultaneously:
- Enforce uniqueness ONLY over **active** memberships (e.g., partial unique index on `(userId, chatRoomId) WHERE leaveTime IS NULL` or `active = true`), OR use Soft Deletion / Resource Revisions (Ch 25/28) alongside active-state uniqueness!

---

## 4. Trade-Offs & Anti-Use Cases

- **Higher Surface Complexity:** Adds 1 extra resource + up to 7 methods (`Create/Get/Update/Delete/List` + 2 aliases), and feels slightly indirect ("Create a Membership" instead of "Join Group").
- **Separated Reads:** Group metadata (`GetGroup`) and group members (`ListGroupUsers`) live behind two separate API calls (intentional, because member lists can grow arbitrarily large).
- **When to Skip This Pattern:** If the relationship has **zero metadata** and one resource naturally "owns/manages" the other, use the simpler **Add/Remove Custom Methods** pattern (Ch 15).

---

## 5. Cross-Chapter Contracts

- **Ch 14 -> Ch 13 (Cross References):** `Membership` stores IDs (`userId`, `groupId`), never embedded `User`/`Group` copies, and never inlines `users[]` on `Group`.
- **Ch 14 -> Ch 15 (Add/Remove):** Direct heavyweight counterpart; upgrading from Ch 15 to Ch 14 later when metadata appears is a major design shift -- choose Ch 14 early if metadata is even mildly likely.
- **Ch 14 -> Ch 21/22 (Pagination & Filtering):** Both `ListMemberships` and the alias endpoints (`ListGroupUsers`, `ListUserGroups`) MUST paginate and filter identically to standard `List`.

---

## 6. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** Top-level association resource, composite uniqueness (`409`), immutable FK fields ignored on update, optional `List<Owner><Targets>` aliases, `Restrict (412)` or `Do Nothing` for referential integrity.
- **2026 Bridge:** If `Membership` is strictly owned by one side (e.g., organization IAM bindings that never outlive the org), nesting under the owning parent (`/groups/*/memberships/*`) is common in Google AIP / GitHub APIs, while top-level `/memberships` remains superior for symmetric peer-to-peer relationships.
- **Audit Codes:** `API-120` (Unbounded many-to-many array inlined on resource instead of association/add-remove), `API-121` (Duplicate association creation succeeds instead of returning `409 Conflict`), `API-122` (Updating an association resource allows re-pointing its `userId`/`groupId` foreign keys), `API-123` (Association deletion triggers unbounded `Cascade` or `Set Null` write storm), `API-124` (Inverted alias naming confusing owner vs. listed target).
