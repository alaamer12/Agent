# Polyglot Walkthrough — Feature Capability Orchestration (`fc`)

Generic multi-provider commerce scenario: **Provider Alpha** exposes itemized tax breakdown and labels sellers `"Merchants"`; **Provider Beta** omits itemized tax breakdown entirely and labels sellers `"Vendors"`. Notice how shared code evaluates an arbitrary-depth capability tree without naming either provider.

---

## 1. Python (3.10+)

### Before (Hardcoded branching + fake zero)
```python
def get_seller_section_label(sources: list[str]) -> str:
    return "Merchants" if sources == ["alpha"] else "Vendors"

def can_show_tax_breakdown(sources: list[str]) -> bool:
    return "beta" not in sources  # breaks silently when Provider Gamma launches!
```

### After (Declarative arbitrary-depth manifest + evaluator)
```python
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum

class Availability(StrEnum):
    SUPPORTED = "supported"
    PARTIAL = "partial"
    UNSUPPORTED = "unsupported"

class Coverage(StrEnum):
    FULL = "full"
    PARTIAL = "partial"
    UNAVAILABLE = "unavailable"

@dataclass(frozen=True)
class CapabilityId:
    segments: tuple[str, ...]

    @classmethod
    def parse(cls, raw: str) -> "CapabilityId":
        parts = tuple(p.strip().lower() for p in raw.split(".") if p.strip())
        if not parts:
            raise ValueError(f"Invalid capability path: {raw!r}")
        return cls(parts)

    def parent(self) -> "CapabilityId | None":
        return CapabilityId(self.segments[:-1]) if len(self.segments) > 1 else None

@dataclass(frozen=True)
class CapabilityDecl:
    availability: Availability
    reason: str = ""
    bindings: tuple[str, ...] = ()

@dataclass(frozen=True)
class ProviderManifest:
    provider_id: str
    declarations: Mapping[CapabilityId, CapabilityDecl] = field(default_factory=dict)

    def resolve(self, path: CapabilityId) -> CapabilityDecl:
        cursor: CapabilityId | None = path
        while cursor is not None:
            if cursor in self.declarations:
                return self.declarations[cursor]
            cursor = cursor.parent()
        return CapabilityDecl(Availability.UNSUPPORTED, "Not declared by provider")

def evaluate_coverage(manifests: Sequence[ProviderManifest], path: CapabilityId) -> Coverage:
    if not manifests:
        return Coverage.UNAVAILABLE
    results = [m.resolve(path).availability for m in manifests]
    if all(r == Availability.SUPPORTED for r in results):
        return Coverage.FULL
    if all(r == Availability.UNSUPPORTED for r in results):
        return Coverage.UNAVAILABLE
    return Coverage.PARTIAL
```

---

## 2. TypeScript (Strict Mode)

### Before (Leaky switch + hardcoded terminology)
```ts
export function getTabTitle(sourceId: string): string {
  if (sourceId === "alpha") return "Merchants";
  if (sourceId === "beta") return "Vendors";
  return "Merchants";
}
```

### After (Adaptive lexicon + coverage verdict)
```ts
export type Coverage = "full" | "partial" | "unavailable";

export interface TermForm {
  readonly singular: string;
  readonly plural: string;
}

export interface ProviderLexicon {
  readonly terms: ReadonlyMap<string, ReadonlyMap<string, TermForm>>;
}

export class LexiconResolver {
  constructor(private readonly neutralTerms: ReadonlyMap<string, ReadonlyMap<string, TermForm>>) {}

  resolve(
    selectedProviders: readonly ProviderLexicon[],
    termKey: string,
    locale: string,
    plural: boolean,
  ): string {
    const sourceMap =
      selectedProviders.length === 1
        ? selectedProviders[0].terms.get(termKey)
        : this.neutralTerms.get(termKey);

    const form = sourceMap?.get(locale) ?? sourceMap?.get("en");
    if (!form) return termKey;
    return plural ? form.plural : form.singular;
  }
}
```

---

## 3. Go (`context`-ready / Immutable Descriptors)

### Before
```go
func IsHourlySupported(provider string) bool {
    return provider == "alpha" // forces edits to shared packages for every vendor
}
```

### After
```go
package capability

import "strings"

type Availability uint8

const (
	Unsupported Availability = iota
	Partial
	Supported
)

type Declaration struct {
	Availability Availability
	Reason       string
	Artifacts    []string
}

type Manifest struct {
	ProviderID string
	Nodes      map[string]Declaration
}

func (m Manifest) Evaluate(path string) Declaration {
	current := strings.TrimSpace(strings.ToLower(path))
	for current != "" {
		if decl, ok := m.Nodes[current]; ok {
			return decl
		}
		lastDot := strings.LastIndexByte(current, '.')
		if lastDot < 0 {
			break
		}
		current = current[:lastDot]
	}
	return Declaration{Availability: Unsupported, Reason: "Undeclared capability"}
}
```

---

## 4. C# (.NET Modern Records)

### Before
```csharp
public string GetSellerHeading(string source) =>
    source == "alpha" ? "Merchants" : "Vendors";
```

### After
```csharp
public enum CapabilityAvailability { Supported, Partial, Unsupported }
public enum CoverageStatus { Full, Partial, Unavailable }

public sealed record CapabilityDeclaration(
    string Path,
    CapabilityAvailability Availability,
    string? Reason = null,
    IReadOnlyList<string>? BoundColumns = null);

public sealed record CoverageVerdict(
    string Path,
    CoverageStatus Coverage,
    IReadOnlyList<string> DegradedReasons)
{
    public bool ShouldSuppress => Coverage == CoverageStatus.Unavailable;
}
```
