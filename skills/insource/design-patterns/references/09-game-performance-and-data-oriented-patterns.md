# Reference 09: Game, Real-Time & Data-Oriented Performance Patterns

Distilled from Robert Nystrom's *Game Programming Patterns* and modern Data-Oriented Design (DOD). Essential whenever frame budgets (16.6 ms @ 60 FPS), simulation throughput, CPU cache locality, or zero-GC latency matter—far beyond games (CAD, trading engines, browsers, robotics, audio DSP, analytics).

## Table of Contents
1. [Entity–Component–System (ECS) & Data Locality (`SoA` vs. `AoS`)](#1-entitycomponentsystem-ecs--data-locality-soa-vs-aos)
2. [Game Loop (Fixed Timestep + Variable Render Interpolation)](#2-game-loop-fixed-timestep--variable-render-interpolation)
3. [Double Buffer Pattern](#3-double-buffer-pattern)
4. [Dirty Flag Pattern](#4-dirty-flag-pattern)
5. [Event Queue Pattern (Decoupling Time & Event Coalescing)](#5-event-queue-pattern-decoupling-time--event-coalescing)
6. [Spatial Partition Pattern (Quadtree, Spatial Hash Grid, BVH)](#6-spatial-partition-pattern-quadtree-spatial-hash-grid-bvh)
7. [Bytecode Pattern (Safe, Fast Data-Driven Behavior)](#7-bytecode-pattern-safe-fast-data-driven-behavior)
8. [Subclass Sandbox & Memory Arenas (Bump / Slab Allocators)](#8-subclass-sandbox--memory-arenas-bump--slab-allocators)

---

## 1. Entity–Component–System (ECS) & Data Locality (`SoA` vs. `AoS`)

### 1.1 Why Deep OOP Hierarchies Collapse in Simulations
Deep inheritance (`Entity -> MovableEntity -> FlyingEnemy -> BossDragon`) creates diamond traps, rigid behavior sharing, and **pointer-chasing CPU cache misses** (a single L3 RAM cache miss costs ~200–300 CPU cycles!).

### 1.2 ECS + Structure of Arrays (`SoA`)
* **Entity:** Just a lightweight integer ID (usually with a generation index to detect stale IDs safely!).
* **Component:** Plain, behavior-free data structs (`Position`, `Velocity`, `Health`) packed contiguously in flat arrays (`SoA`: `positions[]`, `velocities[]`) rather than scattered heap objects (`AoS`).
* **System:** Tight loops iterating linearly over contiguous component arrays (`for i in 0..n: pos[i] += vel[i] * dt`)—maximizing hardware CPU prefetcher hits and SIMD vectorization!
* **Used in:** Unity DOTS, Bevy (Rust), EnTT (C++), Flecs, Apache Arrow / Polars columnar engines.

---

## 2. Game Loop (Fixed Timestep + Variable Render Interpolation)

**Problem:** Tying physics/simulation directly to frame rate makes fast PCs run at 2x speed and slow PCs tunnel through walls.
**Fix (Glenn Fiedler's Canonical Loop):**
1. Accumulate elapsed real wall-clock time (`lag += elapsed`, clamped to prevent "spiral of death").
2. Step simulation/physics in **deterministic fixed steps** (`while lag >= MS_PER_UPDATE: update(MS_PER_UPDATE); lag -= MS_PER_UPDATE`).
3. Render once per display refresh using normalized remainder (`render(lag / MS_PER_UPDATE)`) to interpolate smoothly between the previous and current physics states.

---

## 3. Double Buffer Pattern

**Problem:** A consumer (display hardware, AI tick, UI reader) reads a buffer *while* a producer is halfway through updating it—causing visual screen tearing or inconsistent half-stepped simulation states (e.g., Actor A sees Actor B's *new* frame state while Actor C sees Actor B's *old* frame state!).
**Fix:** Maintain **two** buffers: `currentBuffer` (read-only by consumers) and `nextBuffer` (written exclusively by producers). Once the full update finishes, **swap the two buffer pointers atomically** in $O(1)$.
* *Applications:* Framebuffers (VSync), deterministic cellular automata / physics ticks, lock-free RCU config reloads.

---

## 4. Dirty Flag Pattern

**Problem:** Expensive derived values (world-space 3D transform matrices in a scene graph, CSS layout boxes, spreadsheet cell formulas, composite totals) get recalculated eagerly on every minor tweak—even when mutated 50 times before anyone reads the result!
**Fix:**
1. Store a cached derived value alongside a boolean `isDirty` flag.
2. Mutations mark the node (and affected descendants/ancestors) `isDirty = true` in $O(1)$ without recomputing.
3. Recompute lazily **only when read** and `isDirty == true`, then clear `isDirty = false`.
* **Pitfall:** Forgetting to set `isDirty = true` on even *one* mutation path causes silent stale-data bugs—encapsulate all mutators cleanly.

---

## 5. Event Queue Pattern (Decoupling Time & Event Coalescing)

Unlike synchronous **Observer** (where the publisher blocks immediately while every subscriber executes on the publisher's call stack and thread), **Event Queue** decouples producer and consumer in **both time and thread**:
* Producers push lightweight event structs into a lock-free or bounded ring buffer and return immediately.
* Consumers drain and process events on their own budget/thread.
* **Event Coalescing (Deduplication):** If 15 identical `"play_explosion_sfx"` or `"window_resized"` events land in the same frame, coalesce them into 1 event with merged volume/final dimensions before processing!

---

## 6. Spatial Partition Pattern

**Problem:** Checking collisions or nearest neighbors among $N$ objects takes $O(N^2)$ pairwise comparisons ($10,000$ entities = $100,000,000$ checks per frame!).
**Fix:** Index objects by spatial coordinates so queries check only nearby buckets:
* **Uniform Spatial Hash Grid:** $O(1)$ insert/move/query—best when entities are similarly sized and evenly distributed.
* **Quadtree (2D) / Octree (3D):** Recursively subdivides dense regions—best for clustered sparse worlds.
* **BVH (Bounding Volume Hierarchy) / R-Tree:** Tight bounding boxes around arbitrary geometry—standard in physics engines, raytracing, and PostGIS spatial DB indexes.

---

## 7. Bytecode Pattern (Safe, Fast Data-Driven Behavior)

**Problem:** Hard-coding 200 spells/rules/pricing scripts in C++/Rust requires recompilation, while GoF **Interpreter** AST pointer-chasing is slow and memory-heavy, and embedding full Lua/Python can be oversized or hard to sandbox.
**Fix:** Compile high-level user scripts/rules into a compact byte array of virtual-machine instructions (`PUSH 10`, `GET_HEALTH`, `SUB`, `SET_HEALTH`) executed by a tiny stack-based VM loop with strict instruction-count fuel limits—fast, cache-friendly, serializable, and 100% sandboxed (used in eBPF, SQLite VDBE, game scripting, rule engines).

---

## 8. Subclass Sandbox & Memory Arenas

* **Subclass Sandbox:** When you have 50 subclasses (`FireSpell`, `IceSpell`, `HealSpell`) that all need audio, particles, and physics, never let all 50 import and couple to 6 engine subsystems directly. Expose a curated set of `protected` primitive helper methods (`playSound()`, `spawnParticles()`) on the base class so **only** the base class couples to engine subsystems. *(Keep base class thin by delegating helpers to injected service components.)*
* **Memory Arenas (Bump / Region & Slab Allocators):** Instead of thousands of scattered `malloc`/`free` calls per request or frame, pre-allocate one contiguous arena buffer, bump a pointer in $O(1)$ per allocation, and reset the entire arena in **one instruction** at end-of-frame or end-of-HTTP-request—zero fragmentation and near-zero allocation latency.

---

## 9. Polyglot Implementation Blueprints (SoA ECS Loop, Fixed Timestep & Dirty Flag)

### Rust — Structure of Arrays (`SoA`) Contiguous System Loop
```rust
struct PhysicsWorld {
    pos_x: Vec<f32>, pos_y: Vec<f32>,
    vel_x: Vec<f32>, vel_y: Vec<f32>,
}

impl PhysicsWorld {
    // Linear contiguous scan — zero pointer chasing, auto-vectorizable by LLVM SIMD!
    fn step(&mut self, dt: f32) {
        for i in 0..self.pos_x.len() {
            self.pos_x[i] += self.vel_x[i] * dt;
            self.pos_y[i] += self.vel_y[i] * dt;
        }
    }
}
```

### TypeScript — Dirty Flag Scene Graph Node
```ts
class TransformNode {
  private localX = 0;
  private worldX = 0;
  private dirty = true;
  private children: TransformNode[] = [];

  setLocalX(x: number): void {
    this.localX = x;
    this.markDirty();
  }
  private markDirty(): void {
    if (this.dirty) return;
    this.dirty = true;
    for (const c of this.children) c.markDirty();
  }
  getWorldX(parentWorldX: number): number {
    if (this.dirty) {
      this.worldX = parentWorldX + this.localX;
      this.dirty = false;
    }
    return this.worldX;
  }
}
```
