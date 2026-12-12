# 02 - The Web Is a Detail (Ch. 31): Surviving the Endless Pendulum

## 1. The Endless Pendulum (1960s -> 2026)

"The Web" is not an architecture; it is an oscillation in a 60-year pendulum swinging compute between servers and clients:
`Mainframes -> Client-Server -> Web 1.0 -> Applets -> Dynamic Server -> Web 2.0/SPAs -> Next.js RSC & Server Actions -> Astro Islands / Local-First / AI Agent MCP & CLI Surfaces`.

**Core Law (Ch. 31):** The GUI is a detail. The Web is a GUI. Therefore **the Web is a detail** - an I/O delivery mechanism that must sit behind a boundary so the next pendulum swing never forces rewriting business rules.

## 2. Uncle Bob's Crucial Nuance: The "Chatty GUI Dance" (Ch. 31 p. 290)

Uncle Bob explicitly warns against over-abstracting fine-grained browser/UI interaction (drag-and-drop, focus, optimistic states, animations) like a UNIX pipe:
- **Let the UI framework own the chatty GUI dance natively** (React, Vue, SwiftUI, Astro).
- **Draw the device-independent boundary at the Use Case Input/Output Data Structure seam:** Once the UI finishes gathering a complete intent, it packs plain values into an Input Command, calls Circle 2, and feeds the plain Output Result back into its UI dance.

## 3. Preventing "Web Firmware" in Full-Stack Frameworks

- **Slop:** Putting `prisma`, `stripe`, `cookies()`, `revalidatePath()`, and discount `if` logic inside a Next.js Server Action or Server Component.
- **Clean:** Keep every Server Action / FastAPI route / CLI command / MCP tool as a 10-15 line **Humble Delivery Shell** (parse input -> resolve `Actor` -> call Circle 2 Use Case -> map Result & `revalidatePath`).
- **Multi-Surface Litmus Test:** Can the exact same `CancelOrder` Use Case be delivered over HTTP, Next.js Server Action, CLI, and an MCP tool by adding only a 15-line thin adapter per surface with ZERO duplicated business rules?
