# 03: Resource Scope and Hierarchy (Chapter 4)

## 1. First-Principles Motivation (The "Why")

In a resource-oriented API, every resource you expose multiplies into ~5 standard methods plus lifecycle, IAM, and data-integrity obligations. Choosing **which concepts become first-class resources**, **which stay inline data types**, and **how resources connect** (the **Resource Layout** / API ERD) determines whether your API remains intuitive and fast at 100M records or collapses under cascading write storms and unwieldy 5-level URLs.

---

## 2. The Four Relationship Types & Their True Behavioral Cost

All relationships are conceptually **bidirectional** (even if stored as a unidirectional pointer, the reverse query still exists in users' minds).

| Relationship Type | Mechanism | Implied Semantics & Hidden Cost |
|---|---|---|
| **1. Reference (Foreign Key / Many-to-One)** | Field `authorId: string` on `Message` pointing to `User`. | Lightweight, decoupled. Requires a second lookup (or GraphQL/batch) to read target details. Referential integrity across millions of records is expensive (Ch 13). |
| **2. Many-to-Many** | `ChatRoom` <-> `User` (users join many rooms; rooms hold many users). | High fan-out risk. Modeled via Association Resource (Ch 14) or Add/Remove Custom Methods (Ch 15) rather than unbounded inline arrays. |
| **3. Self-Reference** | Resource points to another resource of the **same type** (`Employee.manager`, `Employee.assistant`, `User.following`). | Powers trees and social graphs. **Danger:** Celebrity accounts with millions of followers make cascading deletes/updates catastrophic if naive. |
| **4. Hierarchical (Parent -> Child Ownership)** | Upward ownership pointer encoded into child's ID/URL (`chatRooms/1/messages/2`). | **Not just a link!** Implies **(a) strict single parent**, **(b) cascading deletion**, **(c) cascading access control/IAM**, and **(d) non-movability** (children should not change parents). |

### Reading Crow's-Foot ERD Notation Correctly
Always read from Source -> follow the line -> skip the symbol touching Source -> read the connector symbol touching Target:
- Double bar (`||`): **Exactly one**.
- Crow's foot (`-<`): **Many (1 or more)**.
- Circle + Crow's foot (`O-<`): **Zero or many (optional)**.

---

## 3. Decision Framework: Choosing the Right Layout

Run these three gates in exact order for every proposed edge:

### Gate 1: Do You Need a Relationship At All?
Do NOT normalize an API out of habit or connect everything "just in case." Every relationship carries a permanent operational mortgage (cascade cost, fan-out latency, lifecycle coupling).
- **Rule:** Add a relationship ONLY when it is **fundamental to the API's primary purpose** (e.g., `User -> following` is the core of Instagram; a full social graph of potential contacts is unnecessary in a 1-on-1 direct messaging API).

### Gate 2: Reference Pointer vs. Inline Data?
- **Inline (`chatRoom.adminUser: User`):** Saves 1 network round-trip when the related data is almost always read together. **Costs:** Sends wasted bytes on every `Get`/`List` when ignored, triggers expensive backend JOINs, explodes recursively if the inlined object also inlines its relations, and causes **update-ambiguity / stale-copy bugs** (if you edit an author's name inside one `Book`, does it update all other books?).
- **Reference (`chatRoom.adminUserId: string`):** Always fresh, compact payloads, clean single source of truth. **Cost:** Extra lookup when needed.
- **Rule of Thumb:** Optimize for the common case without sabotaging the advanced case. Inline ONLY when the concept is **small, bounded, exclusively owned, and rarely shared/updated independently**.

### Gate 3: Hierarchy vs. Flat Reference?
Use a **Parent-Child Hierarchy** ONLY if ALL four hold:
1. A child has **strictly one parent** (never 0 parents, never 2 parents).
2. **Deleting the parent should cascade-delete the children** (e.g., deleting a `ChatRoom` deletes its `Messages`).
3. **Granting access to the parent logically grants access to the children** (cascading IAM).
4. **Children do not move between parents** over their lifetime (e.g., `Pages` do not move between `Books`, whereas `Books` DO move between `Shelves` -> `shelfId` must be a mutable reference, NOT `shelves/1/books/1`).

*Note:* A child resource in a hierarchy can still reference sibling/reusable resources under a common ancestor (e.g., `Company -> User`, `Company -> ChatRoom`, `Company -> RetentionPolicy`, where `ChatRoom` owns `Messages` hierarchically and *references* a reusable `RetentionPolicy` via `policyId`).

---

## 4. Deep Dissection of the 3 Resource Layout Anti-Patterns

### Anti-Pattern 1: "Resources for Everything"
- **Symptom:** Turning every data structure into an independent resource (`Image -> Annotation -> BoundingBox` and `Annotation -> Note`), inflating 2 resources (10 methods) into 4 resources (20 methods).
- **Why It Fails:** `BoundingBox` is 1:1 with `Annotation` and never manipulated independently; `Note[]` is tiny and bounded per annotation.
- **Test (2 Questions):**
  1. Do users need to interact with this concept *atomically/independently* outside its parent? If no -> keep it a **Data Type**.
  2. Even if edited occasionally, is it small and tightly bounded? If yes -> **inline** it.

### Anti-Pattern 2: "Deep Hierarchies"
- **Symptom:** 5-level chains like `University -> School -> Course -> Semester -> Document` (`/universities/1/schools/2/courses/3/semesters/4/documents/5`).
- **Why It Fails:** High cognitive load, callers must track and store 4 ancestor IDs just to fetch 1 document, and intermediate levels (`School`, `Semester`) rarely need cascading delete or cascading IAM.
- **Fix:** Collapse non-essential hierarchy levels into **references or scalar fields**: keep `University -> Course -> Document` and `University -> School`, placing `schoolId`, `year`, and `semester` as filterable fields on `Course`.

### Anti-Pattern 3: "In-Line Everything" (NoSQL Denormalization Leakage)
- **Symptom:** Copying NoSQL document-store habits directly onto the API surface, e.g., embedding full `Author[]` inside every `Book`.
- **Why It Fails:** Destroys single source of truth for **shared entities**. If an author changes their name, updating `Book` creates ambiguity: does it mutate `Author` globally across all books, or fork a stale copy on just one book?
- **Rule:** Never inline entities shared across multiple parent resources unless you explicitly want an immutable point-in-time snapshot (like `Execution.job` in Ch 11).

### Exercise Insight (Ch 4.4 - Bookmark & Folder Modeling)
Should `Bookmark` and `Folder` be two separate resources or one polymorphic `Entity`?
- Folders contain children and support listing/cascading delete; Bookmarks store a target URL and have no children. Their lifecycles and operations diverge (Ch 16 test: do you list them identically with shared methods, or do they behave differently?). Usually `Folder` and `Bookmark` are distinct resources unless a unified tree-browsing UI demands listing mixed items in one paginated call (in which case a polymorphic `Node` resource is justified).

---

## 5. Trade-Offs & Anti-Use Cases

- **Flattening Too Far:** Removing real ownership hierarchies forces callers to manually delete 10,000 child records and maintain duplicate ACLs on every child. Keep 2-3 meaningful levels when ownership is genuine.
- **Database Schema != API Layout:** Your relational or NoSQL schema is an internal implementation detail; do not expose join tables or denormalized caches blindly unless they serve the consumer's mental model.

---

## 6. Cross-Chapter Contracts

- **Ch 4 -> Ch 6 (Identification):** Hierarchy directly dictates hierarchical resource IDs (`books/1/pages/2`) and uniqueness scope.
- **Ch 4 -> Ch 12-16 (Relationships):** Expands the 4 relationship types into concrete patterns (Singleton, Cross-Ref, Association, Add/Remove, Polymorphism).
- **Ch 4 -> Ch 17 (Copy & Move):** Needing `:move` frequently is a diagnostic red flag that a hierarchical edge should have been a mutable reference.

---

## 7. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** Keep hierarchies shallow (typically <= 3 levels), encode only true immutable ownership in paths, model shared entities as references, and keep non-independent small structures as inline data types.
- **2026 Bridge:** If clients frequently suffer N+1 lookups from clean reference layouts, layer a **BFF / GraphQL federation gateway** or explicit BatchGet (Ch 18) rather than polluting core REST resources with deep inline copies.
- **Audit Codes:** `API-020` (Deep hierarchy > 3 resource levels without cascading ownership justification), `API-021` (Hierarchy used for mutable association like `shelves/*/books/*`), `API-022` (Resources-for-everything bloat on 1:1 non-independent value objects), `API-023` (Inlining shared mutable entities causing update ambiguity), `API-024` (Accidental high-fanout relationship without operational justification).
