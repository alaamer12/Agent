# Reference 06: Modern Python Creational & Structural Design Patterns

## Table of Contents
1. [Type Object Pattern (Replacing Class Hierarchies)](#1-type-object-pattern-replacing-class-hierarchies)
2. [Facade Pattern (Architectural Boundary for Third-Party APIs)](#2-facade-pattern-architectural-boundary-for-third-party-apis)
3. [Composite Pattern (`Protocol` Trees Without Leaf Bloat)](#3-composite-pattern-protocol-trees-without-leaf-bloat)
4. [Parameter Object Pattern (Eliminating Data Clumps)](#4-parameter-object-pattern-eliminating-data-clumps)
5. [Builder Pattern (Multi-Step Construction & Cross-Field Validation)](#5-builder-pattern-multi-step-construction--cross-field-validation)
6. [Adapter Pattern (Object Composition vs. Function Adapter)](#6-adapter-pattern-object-composition-vs-function-adapter)
7. [Bridge Pattern ($M + N$ Composition Over $M \times N$ Inheritance)](#7-bridge-pattern-m--n-composition-over-m--n-inheritance)
8. [Factory Pattern: Separating Creation & Wiring From Business Use](#8-factory-pattern-separating-creation--wiring-from-business-use)

---

## 1. Type Object Pattern (Replacing Class Hierarchies)

### The Real Problem
Creating a subclass for every domain variant (`FreeSubscription`, `ProSubscription`, `EnterpriseSubscription`) or scattering `if/elif` checks on an `Enum` forces code deployments whenever product introduces a new tier or pricing rule.

### Modern Pythonic Solution
Turn the "type" itself into an immutable data object (`SubscriptionPlan`) composed with a behavioral `Protocol` (`PricingModel`). New plans become **configuration/data**, not new subclasses:

```python
from dataclasses import dataclass
from typing import Protocol

class PricingModel(Protocol):
    def monthly_cost(self, seats: int) -> float: ...

@dataclass(frozen=True, slots=True)
class FlatRatePricing:
    price: float
    def monthly_cost(self, seats: int) -> float:
        return self.price

@dataclass(frozen=True, slots=True)
class PerSeatPricing:
    price_per_seat: float
    def monthly_cost(self, seats: int) -> float:
        return self.price_per_seat * seats

@dataclass(frozen=True, slots=True)
class TieredPricing:
    base_price: float
    included_seats: int
    extra_seat_price: float

    def monthly_cost(self, seats: int) -> float:
        extra = max(0, seats - self.included_seats)
        return self.base_price + (extra * self.extra_seat_price)

@dataclass(frozen=True, slots=True)
class SubscriptionPlan:
    name: str
    max_projects: int
    priority_support: bool
    pricing: PricingModel

@dataclass
class Subscription:
    user_id: str
    plan: SubscriptionPlan
    seats: int = 1

    def total_monthly_cost(self) -> float:
        return self.plan.pricing.monthly_cost(self.seats)

    def upgrade_to(self, new_plan: SubscriptionPlan) -> None:
        self.plan = new_plan
```

**When NOT to use:** When variants genuinely have completely different data schemas and lifecycles (prefer distinct state/variant types in a union instead).

---

## 2. Facade Pattern (Architectural Boundary for Third-Party APIs)

### The Real Problem
Letting third-party SDK objects (`stripe.Charge`, `boto3` client dicts, `openai` responses) and vendor exceptions leak throughout business logic glues your entire application to one vendor and turns unit tests into mock nightmares.

### Modern Pythonic Solution
Treat the Facade as an **Anti-Corruption Architectural Boundary**: define domain value objects, domain exceptions, and a narrow `Protocol`—then confine all vendor SDK calls and error translations inside one concrete adapter class:

```python
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

class PaymentStatus(StrEnum):
    SUCCEEDED = "succeeded"
    REQUIRES_AUTH = "requires_auth"
    FAILED = "failed"

@dataclass(frozen=True, slots=True)
class ChargeRequest:
    order_id: str
    amount_cents: int
    currency: str

@dataclass(frozen=True, slots=True)
class PaymentResult:
    transaction_id: str
    status: PaymentStatus

class PaymentError(Exception):
    """Domain root error for payment failures."""

class PaymentDeclinedError(PaymentError):
    """Translated from any upstream provider's card-declined error."""

class PaymentGateway(Protocol):
    def charge(self, request: ChargeRequest, token: str) -> PaymentResult: ...

class StripePaymentFacade:
    """Sole module permitted to import the vendor SDK and translate its errors."""
    def __init__(self, sdk_client) -> None:
        self._client = sdk_client

    def charge(self, request: ChargeRequest, token: str) -> PaymentResult:
        try:
            raw = self._client.charges.create(
                amount=request.amount_cents,
                currency=request.currency.lower(),
                source=token,
                idempotency_key=request.order_id,
            )
        except Exception as exc:
            raise PaymentDeclinedError(f"Charge failed for {request.order_id}") from exc
        return PaymentResult(transaction_id=str(raw["id"]), status=PaymentStatus.SUCCEEDED)
```

---

## 3. Composite Pattern (`Protocol` Trees Without Leaf Bloat)

### The Real Problem
Classical GoF Composite forces leaf nodes (`Product`) to inherit dummy `add()` / `remove()` methods that raise `NotImplementedError`, violating Liskov Substitution.

### Modern Pythonic Solution
Define a minimal read-only `Protocol` (`PricedItem`) shared by both leaves and containers (`Box`), keeping mutation methods exclusively on `Box`:

```python
from dataclasses import dataclass, field
from typing import Protocol

class PricedItem(Protocol):
    @property
    def name(self) -> str: ...
    def get_price(self) -> float: ...

@dataclass(frozen=True, slots=True)
class Product:
    name: str
    price: float
    def get_price(self) -> float:
        return self.price

@dataclass
class Box:
    name: str
    items: list[PricedItem] = field(default_factory=list)
    packaging_fee: float = 0.0

    def add(self, item: PricedItem) -> None:
        self.items.append(item)

    def get_price(self) -> float:
        return self.packaging_fee + sum(item.get_price() for item in self.items)
```

---

## 4. Parameter Object Pattern (Eliminating Data Clumps)

### The Real Problem
Passing the same 5–8 parameters (`start_date`, `end_date`, `currency`, `min_amount`, `max_amount`, `limit`, `offset`) across multiple functions creates brittle signatures and positional ordering traps.

### Modern Pythonic Solution
Group cohesive parameters into an immutable, keyword-only, self-validating `@dataclass(frozen=True, kw_only=True, slots=True)`:

```python
from dataclasses import dataclass
from datetime import date

@dataclass(frozen=True, kw_only=True, slots=True)
class InvoiceQuery:
    start_date: date
    end_date: date
    currency: str = "USD"
    min_amount: float = 0.0
    max_amount: float | None = None
    limit: int = 50

    def __post_init__(self) -> None:
        if self.end_date < self.start_date:
            raise ValueError("end_date must be >= start_date")
        if self.max_amount is not None and self.max_amount < self.min_amount:
            raise ValueError("max_amount must be >= min_amount")
        if not (1 <= self.limit <= 500):
            raise ValueError("limit must be between 1 and 500")

def search_invoices(query: InvoiceQuery) -> list[dict[str, object]]:
    # Guaranteed valid invariants; adding filters never breaks existing call sites
    return []
```

**Trade-off / When NOT to use:** Avoid **Stamp Coupling**—do not pass a massive `AppContext` or `UserSession` object into a small helper that only needs `user_id: str`. Parameter Objects must represent a **cohesive domain concept** (`DateRange`, `Pagination`, `InvoiceQuery`).

---

## 5. Builder Pattern (Multi-Step Construction & Cross-Field Validation)

In Java, Builders exist mostly to simulate keyword arguments and defaults—which Python already has via `@dataclass(frozen=True, kw_only=True)`. Use a dedicated Builder in Python **only** when construction requires **multi-step accumulation**, **nested sub-object assembly**, and **cross-field invariant validation** before freezing the final immutable product:

```python
from dataclasses import dataclass
from typing import Self

@dataclass(frozen=True, slots=True)
class HttpRequest:
    method: str
    url: str
    headers: dict[str, str]
    body: bytes | None

class HttpRequestBuilder:
    def __init__(self, url: str) -> None:
        self._url = url
        self._method = "GET"
        self._headers: dict[str, str] = {}
        self._body: bytes | None = None

    def method(self, value: str) -> Self:
        self._method = value.upper()
        return self

    def header(self, key: str, value: str) -> Self:
        self._headers[key] = value
        return self

    def json_body(self, payload: bytes) -> Self:
        self._body = payload
        self._headers["Content-Type"] = "application/json"
        return self

    def build(self) -> HttpRequest:
        if self._method == "GET" and self._body is not None:
            raise ValueError("GET requests cannot include a body")
        return HttpRequest(self._method, self._url, dict(self._headers), self._body)
```

---

## 6. Adapter Pattern (Object Composition vs. Function Adapter)

* **Object Adapter (Composition):** Wrap an incompatible third-party object via composition—never multiple inheritance—so vendor internal methods never leak onto your adapter.
* **Function Adapter (`functools.partial` / tiny wrapper):** Whenever the expected domain interface is a single `Callable`, a 1-line `partial` eliminates the need for any adapter class:

```python
from collections.abc import Callable
from functools import partial

def vendor_sms_send(api_key: str, phone: str, text: str) -> None:
    print(f"[VendorSMS] {phone}: {text}")

type Notifier = Callable[[str, str], None]

sms_notifier: Notifier = partial(vendor_sms_send, "LIVE_KEY_99")
```

---

## 7. Bridge Pattern ($M + N$ Composition Over $M \times N$ Inheritance)

### The Real Problem
With $M$ Exchanges (`Binance`, `Coinbase`, `Kraken`) and $N$ Trading Strategies (`MeanReversion`, `Momentum`, `Breakout`), inheritance explodes into $M \times N = 9$ rigid subclasses (`BinanceMomentumBot`, ...). Adding one exchange requires writing $N$ new classes.

### Modern Pythonic Solution
Separate the two independent dimensions and bridge them via `Protocol` + `Callable` composition so total components stay $M + N = 6$:

```python
from collections.abc import Callable
from typing import Protocol

class Exchange(Protocol):
    def recent_prices(self, symbol: str) -> list[float]: ...
    def market_buy(self, symbol: str, qty: float) -> None: ...

type TradingStrategy = Callable[[list[float]], bool]

def mean_reversion(prices: list[float]) -> bool:
    return bool(prices) and prices[-1] < (sum(prices) / len(prices))

def execute_trade(exchange: Exchange, strategy: TradingStrategy, symbol: str) -> None:
    if strategy(exchange.recent_prices(symbol)):
        exchange.market_buy(symbol, 1.0)
```

---

## 8. Factory Pattern: Separating Creation & Wiring From Business Use

Classical GoF `AbstractFactory` hierarchies are obsolete in Python because **classes themselves are first-class callables** (`EXPORTERS[quality]()`). What remains essential is **separating creation/wiring from business execution** so core workflows never hardcode concrete classes or parse CLI/env input—making them trivially unit-testable with fakes:

```python
from dataclasses import dataclass
from typing import Protocol

class VideoExporter(Protocol):
    def export(self, data: bytes) -> None: ...

class AudioExporter(Protocol):
    def export(self, data: bytes) -> None: ...

class FastVideoExporter:
    def export(self, data: bytes) -> None:
        print(f"Exporting 720p video ({len(data)} bytes)")

class HighQualityVideoExporter:
    def export(self, data: bytes) -> None:
        print(f"Exporting 4K video ({len(data)} bytes)")

class AACAudioExporter:
    def export(self, data: bytes) -> None:
        print(f"Exporting AAC audio ({len(data)} bytes)")

class WAVAudioExporter:
    def export(self, data: bytes) -> None:
        print(f"Exporting lossless WAV audio ({len(data)} bytes)")

@dataclass(frozen=True, slots=True)
class ExporterBundle:
    video: VideoExporter
    audio: AudioExporter

EXPORTER_FACTORIES: dict[str, tuple[type[VideoExporter], type[AudioExporter]]] = {
    "low": (FastVideoExporter, AACAudioExporter),
    "high": (HighQualityVideoExporter, WAVAudioExporter),
}

def create_exporter_bundle(quality: str) -> ExporterBundle:
    """Sole responsibility: select and wire compatible implementations."""
    try:
        video_cls, audio_cls = EXPORTER_FACTORIES[quality]
    except KeyError as exc:
        raise ValueError(f"Unknown export quality: {quality!r}") from exc
    return ExporterBundle(video=video_cls(), audio=audio_cls())

def run_export(bundle: ExporterBundle, video_bytes: bytes, audio_bytes: bytes) -> None:
    """Sole responsibility: business execution—completely decoupled from construction."""
    bundle.video.export(video_bytes)
    bundle.audio.export(audio_bytes)
```
