# 14: Add and Remove Custom Methods (Chapter 15)

## 1. First-Principles Motivation (The "Why")

Association resources (Ch 14) maximize flexibility, but add up to 7 methods and an extra top-level resource concept. When a many-to-many relationship carries **zero metadata** (you only care whether resource A and resource B are linked or not) AND one resource naturally acts as the **managing container** (e.g., adding `Users` to a `Group`, or adding `Ingredients` to a `Recipe`), hiding the join table behind custom `:add` and `:remove` shortcut methods makes the API markedly simpler and more intuitive.

---

## 2. Formal Contract & API Surface

```typescript
abstract class GroupApi {
  @get("/{id=users/*}")
  GetUser(req: GetUserRequest): User;

  @get("/{id=groups/*}")
  GetGroup(req: GetGroupRequest): Group;

  // Custom :add and :remove attached to the Managing Resource's implicit subcollection
  @post("/{parent=groups/*}/users:add")
  AddGroupUser(req: AddGroupUserRequest): void;

  @post("/{parent=groups/*}/users:remove")
  RemoveGroupUser(req: RemoveGroupUserRequest): void;

  // Bidirectional listing via implicit subcollections (with full Pagination + Filtering!)
  @get("/{parent=groups/*}/users")
  ListGroupUsers(req: ListGroupUsersRequest): ListGroupUsersResponse;

  @get("/{parent=users/*}/groups")
  ListUserGroups(req: ListUserGroupsRequest): ListUserGroupsResponse;
}

interface AddGroupUserRequest {
  parent: string;   // Managing resource: "groups/1"
  userId: string;   // ID ONLY -- never accept a full User object!
}

interface RemoveGroupUserRequest {
  parent: string;   // Managing resource: "groups/1"
  userId: string;   // ID ONLY
}
```

### Mandatory Naming & Structural Rules
1. **Pick One Managing Resource:** Decide explicitly whether `Group` manages `Users` (`group.addUser(userId)`) or `User` manages `Groups` (`user.addGroup(groupId)`). Never expose duplicate conflicting add/remove pairs on both sides.
2. **Method Naming:** `Add<ManagingResource><AssociatedResource>` and `Remove<ManagingResource><AssociatedResource>` (`AddGroupUser`, `RemoveGroupUser`; for recipes/ingredients: `AddRecipeIngredient`, `ListRecipeIngredients`).
3. **Pass Identifier ONLY (`T1`):** `AddGroupUserRequest` takes `userId: string`, NEVER `user: User`. Passing a full resource misleads consumers into believing `:add` can simultaneously create or update the `User` while associating it!
4. **Return `void`:** Both `:add` and `:remove` return empty/void on success.
5. **Bidirectional Listing:** Even though mutations live on the managing resource only, expose **both** read directions (`GET /groups/*/users` and `GET /users/*/groups`) with full `maxPageSize`, `pageToken`, `nextPageToken`, and `filter` support. Never inline `users[]` onto `Group`.

---

## 3. Deep Edge-Case Dissection: Imperative Error Semantics (`409` vs. `412`)

Just like `Create` and `Delete` (Ch 7), `:add` and `:remove` are **imperative**, not declarative:

| Scenario | Required Status Code | Why |
|---|---|---|
| Adding `users/1` to `groups/1` when **already a member** | **`409 Conflict`** | Distinguishes "this call added the user" (`200`/`204`) from "user was already in the group" (`409`). Callers who only want declarative assurance ("ensure Jimmy is in group 2") can cleanly catch and treat `409` as desired end-state. |
| Removing `users/1` from `groups/1` when **NOT a member** | **`412 Precondition Failed`** | Signals the precondition (user is a member) failed. (Notice `412` here rather than `404` because both `groups/1` and `users/1` *do* exist -- only the link is absent!) |
| Adding/removing with a nonexistent `groups/999` or `users/999` | **`404 Not Found`** | Distinguishes a missing resource from a missing link. |

---

## 4. Trade-Offs & Anti-Use Cases

1. **Nonreciprocal Asymmetry:** Forces choosing one resource as "manager" and the other as "managed." For symmetric peer relationships (e.g., `User` <-> `Friend`, `Document` <-> `RelatedDocument`), neither side feels like the manager -- use **Association Resources** (Ch 14).
2. **Zero Relationship Metadata (Irreversible Trap):** You cannot store `joinTime`, `role`, `quantity` (e.g., "2 cups of flour" in a Recipe!), or `invitedBy`.
   - *Subtle Warning on Ch 15 Exercise 2 (`Recipe` <-> `Ingredient`):* `Recipe` is clearly the managing resource over `Ingredient`, so `AddRecipeIngredient` / `ListRecipeIngredients` fits *only* if recipes merely list ingredient names. The moment you need **quantity/unit metadata** ("200g flour"), Ch 15 breaks down and you MUST upgrade to a Ch 14 Association Resource (`RecipeIngredient`)!

---

## 5. Cross-Chapter Contracts

- **Ch 15 -> Ch 9 (Custom Methods):** Uses `POST` + `:` separator on the implicit subcollection (`/groups/*/users:add`).
- **Ch 15 -> Ch 14 (Association Resources):** Decision rule -- need metadata OR symmetric peer ownership -> Ch 14; zero metadata AND clear managing container -> Ch 15.
- **Ch 15 -> Ch 21/22 (Pagination & Filtering):** `ListGroupUsers` and `ListUserGroups` obey full pagination and string filtering rules.

---

## 6. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** `POST /{parent=managing/*}/associated:add` and `:remove` taking ID only and returning `void`; `409` on duplicate add; `412` on removing non-member; bidirectional `List` methods.
- **2026 Bridge:** If clients commonly attach 20 tags/members in one step, pair with atomic `:batchAdd` / `:batchRemove` following Ch 18 rules, and protect `:add`/`:remove` with `requestId` deduplication (Ch 26) for retry safety.
- **Audit Codes:** `API-130` (`:add` custom method accepts full resource object instead of ID string), `API-131` (Duplicate `:add` returns `200` silently instead of `409 Conflict`), `API-132` (`:remove` of non-member returns `200` or ambiguous `404` instead of `412 Precondition Failed`), `API-133` (Add/Remove pattern used when relationship carries metadata like role/quantity/timestamp), `API-134` (Duplicate `:add`/`:remove` endpoints exposed symmetrically on both resources).
