# Reference 10: Functional, Type-Driven & Production AI Agent Patterns

Modern languages combine algebraic types, pure functional cores, and stochastic LLM workflows. This reference covers both **Functional/Type-Driven Design Patterns** and **Production AI Agentic Patterns**.

## Table of Contents
1. [Algebraic Data Types (ADTs) & Exhaustive Pattern Matching](#1-algebraic-data-types-adts--exhaustive-pattern-matching)
2. [Result / Either / Option (Railway-Oriented Programming)](#2-result--either--option-railway-oriented-programming)
3. [Parse, Don't Validate & Functional Core / Imperative Shell](#3-parse-dont-validate--functional-core--imperative-shell)
4. [Functor, Applicative, Monad (Demystified), Typeclasses, Optics/Lenses & Persistent Structures](#4-functor-applicative-monad-optics--persistent-structures)
5. [Transducers & Trampolining (Stack-Safe Recursion)](#5-transducers--trampolining)
6. [10 Production AI Agent & LLM Workflow Patterns](#6-10-production-ai-agent--llm-workflow-patterns)
7. [AI Agent Failure Modes & Architectural Guardrails](#7-ai-agent-failure-modes--architectural-guardrails)

---

## 1. Algebraic Data Types (ADTs) & Exhaustive Pattern Matching

Combine **Product Types** (`struct`/`record`/`@dataclass`: A **AND** B) with **Sum Types** (`enum` with payloads / `sealed class` / discriminated union `A | B`: A **OR** B).
* **Replaces:** Classic GoF Visitor, Null Object, and State hierarchies with compiler-checked exhaustiveness—adding a new case (`Refunded`) causes the compiler to flag every unhandled `match`/`switch` site immediately.

---

## 2. Result / Either / Option (Railway-Oriented Programming)

* **`Option<T>` / `Maybe<T>`** (`Some(v) | None`): Eliminates hidden `null` dereferences.
* **`Result<T, E>` / `Either<E, T>`** (`Ok(v) | Err(e)`): Makes expected domain failures explicit in function signatures and composes happy-path transformations (`map`, `and_then`/`flatMap`, Rust `?`) while automatically bypassing remaining steps on the error track.
* **Boundary rule:** Use `Result` for **expected domain failures** (invalid input, insufficient balance); reserve panics/exceptions for **bugs and unrecoverable infrastructure crashes**.

---

## 3. Parse, Don't Validate & Functional Core / Imperative Shell

* **Parse, Don't Validate (Alexis King):** Validation (`is_valid(x) -> bool`) discards proof; parsing (`parse_email(x) -> Result<EmailAddress, Err>`) transforms untrusted primitives once at the boundary into narrow immutable types whose invariants hold everywhere downstream.
* **Functional Core, Imperative Shell (Dependency Rejection — Gary Bernhardt):** Push all I/O (DB reads, HTTP, clocks, random, email) into a thin outer **Imperative Shell**; keep the **Functional Core 100% pure** (`decide(state, inputs, now) -> list[DomainAction]`). Eliminates 90% of mocks and DI boilerplate in unit tests!

---

## 4. Functor, Applicative, Monad (Demystified), Optics & Persistent Structures

Skip category-theory jargon—these are just three universal **composition interfaces**:
* **Functor (`map`):** Apply a plain function `A -> B` *inside* a wrapper (`Option<A>`, `Result<A, E>`, `List<A>`, `Future<A>`).
* **Applicative (`apply` / `zip`):** Combine **independent** wrapped values—essential for **accumulating ALL form validation errors** at once instead of failing fast on the first error!
* **Monad (`flatMap` / `and_then` / `bind`):** Chain **dependent** steps where each step returns a wrapped value (`A -> Result<B, E>`), flattening nested `Result<Result<B, E>, E>` automatically.
* **Typeclasses / Traits / Protocols:** Ad-hoc polymorphism attaching new capabilities to third-party types without inheritance or Adapter wrappers (`impl Hash for ExternalType`).
* **Optics / Lenses & Prisms:** Composable getter/setter pairs for updating deeply nested immutable records (`company.ceo.address.city`) cleanly without 6 layers of `{ ...a, b: { ...a.b, c: ... } }` spread boilerplate.
* **Persistent Immutable Data Structures (HAMT / RRB-Trees):** Structural sharing allows O(log32 n) "mutations" on immutable maps/vectors (Clojure, Scala, Immer) without copying entire collections—making Undo/Redo, Memento, and lock-free concurrency trivial.

---

## 5. Transducers & Trampolining

* **Transducers:** Decouple data-transformation pipelines (`map`, `filter`, `take`) from both the input source and output container so multi-stage transformations execute in a **single pass** with zero intermediate array allocations.
* **Trampolining (Tail-Call Elimination Emulation):** In languages without Guaranteed Tail-Call Optimization (Python, Java, JS/TS), deep recursive tree/AST traversals blow the call stack (`RecursionError`). Return a thunk `Done(val) | More(() => nextStep)` driven by a flat `while` loop—giving $O(1)$ stack space for arbitrarily deep recursion.

---

## 6. 10 Production AI Agent & LLM Workflow Patterns

**Golden Rule of Agentic Architecture:** Always prefer the **simplest deterministic workflow** when steps are known upfront. Every unconstrained autonomous loop step compounds latency, cost, and hallucination failure rates!

### 6.1 Deterministic / Structured Workflows (Default Choice)
1. **Prompt Chaining:** Fixed sequential LLM steps (`Outline -> Programmatic Gate -> Draft -> Polish`) with schema validation between stages.
2. **Routing (Classifier Dispatch):** Fast/cheap classifier or semantic router dispatches queries to specialized prompts, models, or deterministic non-LLM code paths.
3. **Parallelization (Sectioning & Voting):** Run independent subtasks concurrently (*Sectioning*: draft + safety check in parallel) or run redundant calls and majority-vote (*Voting*) for high-stakes classifications.
4. **Evaluator–Optimizer (Reflection Loop):** Generator produces artifact -> deterministic verifier (compiler, linter, test suite) or separate Evaluator LLM critiques against rubric -> Generator iterates up to `max_iterations`.

### 6.2 Dynamic & Autonomous Agent Patterns
5. **ReAct / Tool-Use Loop:** Bounded loop (`steps < max_steps`) alternating reasoning + declarative **Tool Registry** calls (converting tool exceptions into structured error observations rather than crashing) until emitting a final structured response.
6. **Plan-and-Execute:** High-capability Planner generates a step DAG upfront; cheaper Executors run tasks; Re-planner updates the plan only when tool observations invalidate assumptions (lower drift & cost than open-ended ReAct).
7. **Orchestrator–Workers:** Central Orchestrator dynamically decomposes an open-ended goal (e.g., multi-file code audit) into narrow subtasks delegated to isolated Workers with least-privilege tool scopes, then synthesizes their typed outputs.
8. **Guardrail Pipeline (Input / Tool / Output Interceptors):** Composable middleware validating prompt injection, PII redaction, tool-argument allowlists, schema conformance, and output policy before returning to users or executing external actions.
9. **Human-in-the-Loop (HITL) Interrupt Gate:** Persist agent checkpoint state and pause before irreversible/high-impact tools (payments, emails, destructive SQL), resuming only upon explicit human approval.
10. **Hierarchical Memory & Context Compression:** Partition state into **Working Memory** (bounded sliding turn window), **Episodic Memory** (summarized past sessions), **Semantic Memory** (hybrid lexical + vector RAG), and **Procedural Memory** (reusable verified playbooks/skills).

---

## 7. AI Agent Failure Modes & Architectural Guardrails

| Failure Mode | Cause | Architectural Defense |
| :--- | :--- | :--- |
| **Infinite tool-retry loop / runaway cost** | Model repeatedly calls failing tool with same bad args | Hard `max_steps`, `max_cost_usd`, wall-clock `timeout`, and repeated-call circuit breaker |
| **Prompt injection -> unauthorized tool call** | Untrusted web/doc content overrides system prompt | Privilege separation (read-only vs write tools), deterministic Tool Argument Guardrails, HITL approval gate |
| **Context window rot / lost-in-the-middle** | Dumping raw 50KB tool outputs into message history | Truncate/summarize tool outputs at tool boundary; use hierarchical memory & Claim-Check artifacts |
| **Provider lock-in / unparseable prose** | Calling vendor SDK directly & regex-parsing markdown | Isolate vendor behind narrow `LLMClient` Adapter + enforce native **Structured Outputs** (JSON Schema / Pydantic) |

---

## 8. Polyglot Implementation Blueprints (Railway Result, Functional Core & Bounded ReAct Agent)

### Rust & TypeScript — Railway-Oriented `Result` Chaining
```rust
// Rust native `?` operator short-circuits Err automatically without exceptions
fn register_account(raw_email: &str) -> Result<AccountId, DomainError> {
    let email = EmailAddress::parse(raw_email)?;   // Parse, Don't Validate
    let user  = build_user(email)?;
    Ok(user.id)
}
```
```ts
type Result<T, E> = { ok: true; value: T } | { ok: false; error: E };
const andThen = <T, U, E>(r: Result<T, E>, fn: (v: T) => Result<U, E>): Result<U, E> =>
  r.ok ? fn(r.value) : r;
```

### Python — Bounded ReAct Agent with Tool Registry & Guardrail Pipeline
```python
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Protocol

class LLMClient(Protocol):
    def complete(self, messages: list[dict[str, str]]) -> dict[str, object]: ...

type OutputGuardrail = Callable[[str], str]

class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Callable[..., str]] = {}
    def register(self, name: str):
        def deco(fn: Callable[..., str]) -> Callable[..., str]:
            self._tools[name] = fn
            return fn
        return deco
    def execute(self, name: str, **kwargs: object) -> str:
        fn = self._tools.get(name)
        if fn is None:
            return f"Error: unknown tool {name!r}"
        try:
            return fn(**kwargs)
        except Exception as exc:
            return f"ToolError({type(exc).__name__}): {exc}"

@dataclass
class AgentState:
    messages: list[dict[str, str]] = field(default_factory=list)
    steps: int = 0
    max_steps: int = 6

def run_agent(
    llm: LLMClient, tools: ToolRegistry, state: AgentState, *, guardrails: Sequence[OutputGuardrail] = ()
) -> str:
    while state.steps < state.max_steps:
        state.steps += 1
        reply = llm.complete(state.messages)
        if reply.get("type") == "final":
            out = str(reply.get("content", ""))
            for guard in guardrails:
                out = guard(out)
            return out
        args = reply.get("args", {})
        if not isinstance(args, dict):
            raise TypeError("Tool args must be a dict")
        obs = tools.execute(str(reply["tool_name"]), **args)
        state.messages.append({"role": "tool", "content": obs})
    raise RuntimeError(f"Agent exceeded max_steps={state.max_steps}")
```
