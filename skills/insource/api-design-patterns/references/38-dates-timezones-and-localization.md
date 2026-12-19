# 38: Dates, Timezones, Localization & Formatting Discipline

## 1. First-Principles Motivation (The "Why")

Time and human language are the two most common sources of subtle cross-border API bugs. Converting every date into a UTC timestamp shifts a user's birthday or invoice due date to yesterday in Cairo or Tokyo; storing a scheduled future meeting as a naive timestamp (or a fixed UTC offset like `+02:00` instead of an IANA Time Zone) breaks whenever Egypt or Europe shifts Daylight Saving Time (DST); and hardcoding English prose or mixed Arabic/Latin digits (`123` vs `١٢٣`) directly inside backend API services destroys localization consistency across web, mobile, and admin clients.

---

## 2. The Temporal Decision Gate (`T3` Conditional -> `T1` Once Classified!)

**Mandatory Design Gate:** Never let an agent choose a timestamp type before explicitly answering: *"Are we representing an **Absolute Instant**, a **Civil Calendar Date**, a **Local Wall-Clock Schedule**, a **Legal/Commercial Cutoff**, or a **Duration/Recurrence**?"*

| Temporal Type | What It Represents | Canonical Wire Format | Database Storage | Example |
|---|---|---|---|---|
| **1. Absolute Instant (Past/Exact Moment)** | Exact point on the universal timeline (`createdAt`, `paidAt`, `expireTime`, `revisionCreateTime`). | **RFC 3339 / ISO 8601 UTC** (`"2026-12-19T20:23:00Z"` or explicit offset). | `TIMESTAMPTZ` (timezone-aware UTC). | Audit logs, token expiry, message timestamps. |
| **2. Local / Civil Date (No Time, No TZ)** | Calendar day without time-of-day (`birthDate`, `invoiceDueDate`, `holidayDate`). | **ISO 8601 Date Only** (`"1999-05-14"`). **NEVER convert to UTC timestamp!** | SQL `DATE` (never `TIMESTAMPTZ`!). | Birthdays, hotel check-in dates, accounting periods. |
| **3. Scheduled Future Wall-Clock Event (Local DateTime + IANA TZ)** | Future human appointment (`"2027-07-01 09:00"` in `"Africa/Cairo"`). | **Local ISO DateTime + explicit IANA TZ ID** (`{ localDateTime: "2027-07-01T09:00:00", timeZone: "Africa/Cairo" }`) or RFC 9557 (`"2027-07-01T09:00:00[Africa/Cairo]"`). | Separate `TIMESTAMP` (local wall time) + `TEXT` (`Africa/Cairo`) + optional materialized UTC index refreshed on `tzdata` updates! | Alarms, recurring meetings, clinic bookings, cron jobs. |
| **4. Legal / Commercial Cutoff** | Regulatory filing, tax day, or contract deadline governed by jurisdictional time rules. | Explicit jurisdiction/IANA rule + local date/time per legal spec (never guessed via server clock!). | Domain-explicit legal cutoff fields + audit instant. | Tax filing deadlines, billing cycle cutoffs, SLAs. |
| **5. Duration / Recurrence** | Elapsed length (`300s`) or calendar rule (`every 1 month`). | **ISO 8601 Duration** (`"PT5M"`, `"P1M"`) or unit-suffixed primitive (`timeoutSeconds: 300`) / structured `RecurrenceRule`. | `BIGINT` seconds/ms OR structured rule JSON/columns. | Retry delays, retention TTLs, monthly subscriptions. |

### The Three Fatal Temporal Anti-Patterns
1. **Missing Timezone Awareness (Naive Timestamps):** Storing `"2026-12-19 14:00:00"` with no offset or timezone makes the event's meaning silently depend on the server's OS clock!
2. **Conflating a Fixed UTC Offset (`+02:00`) With an IANA Time Zone (`Africa/Cairo`):** A numeric offset captures a single historical moment ONLY; it does NOT know future DST transitions or government timezone law changes. Always use canonical **IANA Time Zone IDs** (`Africa/Cairo`, `America/New_York`) — NEVER fixed offsets or ambiguous abbreviations (`"EST"`, `"EET"`).
3. **Overusing UTC Conversion (The "UTC Everything" Trap):**
   - Converting a **Civil Date** (`birthDate: "2002-05-14"`) into `"2002-05-13T22:00:00Z"` causes clients in UTC+0 to display May 13!
   - Converting a **future scheduled meeting** (`09:00 Africa/Cairo` next July) purely into UTC freezes an assumed offset — when DST rules change before July, the meeting fires an hour early or late!

---

## 3. Localization, Translation & Formatting Separation

### 3.1 Keep Translations Out of Business Logic (`T1` / `T2`)
- **Anti-Pattern:** Backend service functions directly returning hardcoded English or Arabic UI strings (`throw new Error("البريد الإلكتروني غير صحيح")` or `return { statusLabel: "Pending Approval" }`).
- **Rule:**
  - **API Business Logic** deals strictly in **language-neutral machine identifiers** (`code: "INVALID_EMAIL"`, `status: "pending_approval"`, `currency: "EGP"`, `amount: "150.00"`).
  - **Translation / Presentation Layer** (frontend i18n or dedicated edge localization formatter) maps machine codes + structured parameters (`{ min: 18 }`) into the user's locale (`en`, `ar-EG`, `fr`).
  - If the API *must* return localized user-facing content (e.g., CMS product descriptions or localized error `detail`), negotiate via standard `Accept-Language` header (or explicit `locale` parameter) backed by **one centralized locale resolution & fallback policy**.

### 3.2 Centralized Locale Configuration (Zero Scattered `locale = "en"`)
- Never scatter `const DEFAULT_LOCALE = "en"` across API routes, email templates, and frontend stores.
- Define **one canonical locale config** (code/env fallback or DB-driven tenant default) with a strict BCP-47 fallback chain (e.g., `ar-EG` -> `ar` -> `defaultLocale`).

### 3.3 Mixed-Language Content Policy (e.g., Arabic UI With English Leaks)
- **Anti-Pattern:** Arabic screens or API payloads randomly leaking untranslated English status labels, validation messages, or button strings (`"Pending"`, `"Invalid input"`, `"Total"`) because backend strings bypassed the localization catalog.
- **Rule:** Maintain an explicit **Localization Policy**:
  1. **100% of user-facing labels, messages, and enum display text** MUST resolve through the active locale catalog (zero untranslated fallbacks silently shipping unless explicitly allowlisted as technical proper nouns like `"API"`, `"OAuth 2.0"`, `"JSON"`, `"UUID"`).
  2. Enforce **missing-translation CI checks** comparing `en.json` and `ar.json` key sets so adding an error code without its Arabic translation fails the build!

### 3.4 Consistent Digit & Number Formatting (`123` vs. `١٢٣`)
- **Anti-Pattern:** Arabic interfaces randomly rendering Western Arabic numerals (`123`, from raw JS numbers) next to Eastern Arabic-Indic numerals (`١٢٣`, from browser `Intl.NumberFormat("ar-EG")` defaults) on the exact same page or PDF!
- **Wire Rule:** On the **API wire**, numbers, string-encoded decimals, dates, and IDs MUST ALWAYS use **ASCII Western digits `0-9`** (never emit `"١٥٠.٠٠"` in JSON numeric/decimal fields!).
- **Display Rule:** Formatting into Western (`latn`: `123`) vs. Eastern (`arab`: `١٢٣`) digits happens **exclusively at the presentation layer** via ONE centralized formatter controlled by an explicit product policy or user preference (`Intl.NumberFormat("ar-EG-u-nu-latn")` or `ar-EG-u-nu-arab` consistently everywhere).

---

## 4. Audit Codes Covered by This Module

- `API-350` (Naive timestamp without timezone/offset stored or emitted for absolute instants)
- `API-351` (Civil calendar date like `birthDate` or `dueDate` converted to UTC timestamp causing off-by-one-day shifts)
- `API-352` (Future scheduled wall-clock event stored only as UTC or fixed offset without IANA timezone ID, breaking across DST rule changes)
- `API-353` (Hardcoded `locale = "en"` duplicated across modules instead of centralized locale & fallback config)
- `API-354` (Translated display strings embedded directly inside business logic instead of stable machine codes + catalog)
- `API-355` (Mixed untranslated language leaks or inconsistent digit scripts `123` vs `١٢٣` lacking centralized formatting policy)
- `API-356` (Non-ASCII localized digits like `١٢٣` emitted inside machine JSON wire fields instead of ASCII `0-9`)
