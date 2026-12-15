# 03 - Frameworks & Vendor SDKs Are Details (Ch. 32): Date, Don't Marry & Anti-Slopsquatting

## 1. The Asymmetric Marriage & 2026 LLM SDK Proof

Framework relationships are **one-directional**: you commit your product's lifecycle; the framework author commits nothing.
- **2025-2026 Proof:** OpenAI shut down the Assistants API in August 2026; AutoGen entered maintenance mode in favor of Microsoft Agent Framework; LangChain fragmented into 10+ competing agent SDKs (OpenAI Agents SDK, Claude Agent SDK, Google ADK, LangGraph, Mastra, Pydantic AI). Codebases that buried vendor agent/LLM SDKs inside core business logic paid heavy rewrite taxes.

## 2. How to Date Frameworks & LLM SDKs Safely

1. **Proxy Pattern (Zero Inheritance in Core):** When an ORM, web framework, or agent SDK asks your Domain Entities to inherit its base class (`DeclarativeBase`, `models.Model`, `BaseAgent`) or wear its decorators (`@Entity`, `@Injectable`), keep Circle 1 plain and derive a thin Proxy privately in Circle 3.
2. **Quarantine Every LLM/Vendor SDK to ONE Adapter Folder:** Confine `openai`, `@anthropic-ai/sdk`, `langchain`, `@google/genai`, `stripe`, `@aws-sdk/*`, `boto3` inside ONE outer adapter folder (`adapters/llm/`, `adapters/payments/`) implementing a domain-named Circle 2 Port.
3. **Prefer Open Protocol Seams:** Use **OpenAPI**, **MCP (Model Context Protocol)**, and **A2A** for external tool/agent boundaries; store prompts and evals as plain framework-agnostic artifacts.

## 3. Deliberate Marriage Protocol ("I Now Pronounce You..." - Ch. 32 p. 295)

Some foundational tools warrant marriage (language stdlib/STL, or React inside a dedicated UI shell). **Make it an explicit One-Way Door decision**, never an accident:
1. Write a concise ADR using `assets/details/deliberate-marriage-adr.template.md` defining exact allowed paths and exit cost.
2. Whitelist it in `details-contract.json` (`deliberate_marriages`) so `details_harness.py marriage-audit` enforces the scope fence mechanically.

## 4. Anti-Slopsquatting & Library Hallucination Defense (2025-2026 Supply-Chain Reality)

Empirical security studies (USENIX Security 2025, Cloud Security Alliance May 2026, EMNLP 2026) established two alarming facts for AI-assisted development:
1. **Measurable Package Fabrication:** Coding LLMs hallucinate non-existent package names at **~5.2% (commercial models)** and **~21.7% (open-source models)**, and frequently fabricate nonexistent methods on niche/recent libraries (e.g., PocketBase, recent Cassandra/AI SDKs). Attackers register those hallucinated package names (**Slopsquatting**) to inject malware into build pipelines!
2. **Prompting Fails to Fix It:** EMNLP 2026 demonstrated that asking an LLM *"double check the library exists"* (or using Chain-of-Thought) does NOT reliably stop library hallucinations.

**Mandatory Zero-Trust Dependency Protocol:**
- Treat every AI-suggested package name and API call as **untrusted external input**.
- Before installing any new package: verify existence on the official registry (npm/PyPI/crates.io), check publish age, download history, and linked source repo, and verify real API methods in a **throwaway Spike** against installed docs/types rather than model memory.
