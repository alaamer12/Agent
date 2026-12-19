# Polyglot Walkthrough — OCP Unification Pipeline (`de-pipeline`)

Scenario: Two providers feed budget/pricing strings plus periodic activity metrics into one shared analytics pipeline:
- **Provider A** updates daily (`Exact` USD integers or `"100 - 200"` ranges)
- **Provider B** updates every 2 days (locale-mixed rates, sometimes shifting at `T+1` to `"Negotiable"` or invalid text `"$100 EUR"`)

Notice how **none of the shared engine functions below hardcode `"provider_a"`, `"provider_b"`, or English/Arabic wordlists**.

---

## 1. Python (3.10+)

### Before (Hardcoded source + silent coercion + fake zero)
```python
def parse_budget(source: str, raw: str | None) -> float:
    if not raw or "negotiable" in raw.lower():
        return 0.0  # BUG: poisons average budget with 0 and masks T+1 breakage!
    if source == "provider_b":
        return float(raw.replace("€", "").strip()) * 1.1
    return float(raw.replace("$", "").strip())
```

### After (Polymorphic shape + field lineage + quarantine)
```python
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

class MoneyShape(StrEnum):
    EXACT = "exact"
    RANGE = "range"
    QUALITATIVE = "qualitative"
    UNSET = "unset"

class QualityStatus(StrEnum):
    VALID = "valid"
    ABSENT = "absent"
    INFERRED_DRIFT = "inferred_drift"
    UNRECOVERABLE = "unrecoverable"

@dataclass(frozen=True)
class CanonicalMoney:
    shape: MoneyShape
    min_amount: float | None
    max_amount: float | None
    currency_iso: str | None
    qualitative_label: str | None = None

@dataclass(frozen=True)
class FieldLineage:
    source_id: str
    field_key: str
    expected_shape: MoneyShape
    observed_shape: MoneyShape
    quality: QualityStatus
    failure_code: str | None = None

def safe_mean_midpoint(rows: Sequence[tuple[CanonicalMoney, FieldLineage]]) -> float | None:
    valid = [
        (val.min_amount + val.max_amount) / 2.0
        for val, lin in rows
        if lin.quality in (QualityStatus.VALID, QualityStatus.INFERRED_DRIFT)
        and val.min_amount is not None
        and val.max_amount is not None
    ]
    return (sum(valid) / len(valid)) if valid else None
```

---

## 2. TypeScript (Strict Mode — Cadence Alignment & Chart Readiness)

### Before (Overlays 24h vs 48h feeds blindly, fills missing days with `0`)
```ts
export function mergeDailySeries(a: Record<string, number>, b: Record<string, number | undefined>) {
  return Object.keys(a).map((day) => ({
    day,
    sourceA: a[day],
    sourceB: b[day] ?? 0, // BUG: paints sawtooth zero drops on un-polled days!
  }));
}
```

### After (Cadence awareness + explicit Readiness Verdict)
```ts
export type ReadinessVerdict = "renderable" | "renderable_with_caveat" | "not_comparable";

export interface SourceCadenceProfile {
  readonly cadenceHours: number;
}

export interface SeriesReadiness {
  readonly verdict: ReadinessVerdict;
  readonly alignedBucketHours: number;
  readonly reasons: readonly string[];
}

export function evaluateSeriesReadiness(
  profiles: readonly SourceCadenceProfile[],
  unrecoverableRate: number,
): SeriesReadiness {
  if (unrecoverableRate > 0.2) {
    return {
      verdict: "not_comparable",
      alignedBucketHours: 0,
      reasons: ["Unrecoverable rate exceeds 20% upstream stability threshold."],
    };
  }
  const maxCadence = Math.max(...profiles.map((p) => p.cadenceHours));
  const minCadence = Math.min(...profiles.map((p) => p.cadenceHours));
  if (maxCadence !== minCadence) {
    return {
      verdict: "renderable_with_caveat",
      alignedBucketHours: maxCadence,
      reasons: [`Aligned mixed source cadences (${minCadence}h vs ${maxCadence}h) to ${maxCadence}h buckets.`],
    };
  }
  return { verdict: "renderable", alignedBucketHours: maxCadence, reasons: [] };
}
```

---

## 3. Go (Bounded Non-Blocking Drift Sink — Zero Log Flooding)

### Before
```go
func LogDrift(err error, rawHTML string) {
    log.Printf("ERROR: parse failed (%v): %s", err, rawHTML) // floods crash logs & leaks HTML/PII
}
```

### After (Bounded drop-oldest channel + control-char sanitized snippet)
```go
package telemetry

import (
	"context"
	"strings"
	"sync/atomic"
)

type DriftEvent struct {
	SourceID      string
	FieldKey      string
	QualityStatus string
	Snippet       string
}

type BoundedDriftSink struct {
	ch         chan DriftEvent
	suppressed atomic.Int64
}

func NewBoundedDriftSink(capacity int) *BoundedDriftSink {
	return &BoundedDriftSink{ch: make(chan DriftEvent, capacity)}
}

func (s *BoundedDriftSink) Emit(ctx context.Context, ev DriftEvent) {
	if len(ev.Snippet) > 120 {
		ev.Snippet = ev.Snippet[:120]
	}
	ev.Snippet = strings.Map(func(r rune) rune {
		if r == '\r' || r == '\n' || r == '\t' {
			return ' '
		}
		return r
	}, ev.Snippet)

	select {
	case s.ch <- ev:
	default:
		s.suppressed.Add(1) // never blocks worker ingestion
	}
}
```

---

## 4. C# (OCP Language Pack Fallback Chain + Safe Unit Scale)

### Before
```csharp
public int ConvertToDays(string raw, decimal amount) =>
    raw.Contains("weeks") ? (int)(amount * 7) : raw.Contains("hours") ? (int)Math.Ceiling(amount / 24m) : (int)amount;
```

### After (BCP-47 pack lookup + exact divisor arithmetic)
```csharp
public readonly record struct DurationUnitScale(decimal Multiplier = 1m, decimal Divisor = 1m, bool RoundCeiling = false)
{
    public int ConvertToDays(decimal amount)
    {
        decimal scaled = Multiplier == 1m && Divisor > 1m ? amount / Divisor : (amount * Multiplier) / Divisor;
        int days = RoundCeiling ? (int)Math.Ceiling(scaled) : (int)Math.Round(scaled, MidpointRounding.AwayFromZero);
        return Math.Max(1, days);
    }
}

public interface ILocalePack
{
    string Tag { get; } // e.g. "de-DE", "de", "en", "root"
    IReadOnlyDictionary<string, DurationUnitScale> UnitScales { get; }
    IReadOnlyDictionary<string, string> CurrencyTokens { get; }
}
```
