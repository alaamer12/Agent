# Reference 08: Concurrency, Parallelism, Precision & Performance Engineering

## Table of Contents
1. [Concurrency vs. Parallelism, The GIL & Python 3.14 Evolution](#1-concurrency-vs-parallelism-the-gil--python-314-evolution)
2. [Child Processes (`subprocess`) & Parallel UNIX Pipelines](#2-child-processes-subprocess--parallel-unix-pipelines)
3. [Threads (`ThreadPoolExecutor`, `Lock` & Bounded `Queue`)](#3-threads-threadpoolexecutor-lock--bounded-queue)
4. [Structured `asyncio` (`TaskGroup`, `except*`, `to_thread`, Semaphores)](#4-structured-asyncio-taskgroup-except-to_thread-semaphores)
5. [True CPU Parallelism (`ProcessPoolExecutor` & `InterpreterPoolExecutor`)](#5-true-cpu-parallelism-processpoolexecutor--interpreterpoolexecutor)
6. [Exact Monetary Math (`Decimal`) & Timezone-Aware `datetime` (UTC)](#6-exact-monetary-math-decimal--timezone-aware-datetime-utc)
7. [Profiling (`cProfile`, `timeit`, `dis`) & Memory Diagnostics (`tracemalloc`, `weakref`)](#7-profiling-cprofile-timeit-dis--memory-diagnostics-tracemalloc-weakref)

---

## 1. Concurrency vs. Parallelism, The GIL & Python 3.14 Evolution

* **Concurrency** interleaves multiple lines of execution (overlapping I/O wait times); **Parallelism** runs instructions simultaneously across CPU cores to achieve true wall-clock speedup.
* **Standard CPython (GIL-enabled):** Only one thread executes Python bytecode at a time. **Never use threads to parallelize pure-Python CPU work.** Threads *do* accelerate blocking I/O (network sockets, disk, DB drivers, C extensions like NumPy) because CPython releases the GIL during syscalls.
* **Python 3.14+ Evolution:**
  * **PEP 734 (Subinterpreters):** `concurrent.interpreters` + `concurrent.futures.InterpreterPoolExecutor` run isolated interpreters with per-interpreter GILs inside a single OS process—providing multi-core parallelism with lower startup/memory overhead than spawning full OS processes.
  * **PEP 779 (Officially Supported Free-Threaded Python — `python3.14t`):** An opt-in no-GIL CPython build enabling true multi-core threading—requires strict thread-safety discipline (`Lock`, immutable data) because the GIL no longer masks races.

---

## 2. Child Processes (`subprocess`) & Parallel UNIX Pipelines

* Always pass command arguments as a **`list[str]`** (`shell=False`, the default) to prevent shell injection, check exit status (`check=True`), and set a **`timeout=`**:
  ```python
  import subprocess

  result = subprocess.run(
      ["git", "rev-parse", "--short", "HEAD"],
      capture_output=True,
      text=True,
      encoding="utf-8",
      check=True,
      timeout=10,
  )
  commit_sha = result.stdout.strip()
  ```
* Use `subprocess.Popen` to fan out parallel child processes or chain UNIX pipelines (`stdin`/`stdout`), always closing upstream `stdout` in the parent after connecting downstream `stdin` (so `SIGPIPE` propagates cleanly) and calling `.communicate(timeout=...)` with `.terminate()` + `.wait()` on `TimeoutExpired`.

---

## 3. Threads (`ThreadPoolExecutor`, `Lock` & Bounded `Queue`)

* **Never spawn unbounded `threading.Thread` objects for on-demand fan-out:** Use **`concurrent.futures.ThreadPoolExecutor(max_workers=...)`** inside a `with` block—it reuses threads, bounds memory, and automatically propagates exceptions via `future.result()`.
* **The GIL does NOT prevent data races!** Even `counter += 1` compiles to multiple bytecode steps (`LOAD`, `BINARY_OP`, `STORE`) that can interleave between threads. Always protect shared mutable state with `with lock:` (`threading.Lock`).
* **Producer-Consumer Pipelines (`queue.Queue`):** Use a bounded `Queue(maxsize=...)` to apply backpressure so fast producers never OOM the process. Signal shutdown cleanly with a sentinel object (or `queue.ShutDown` in Python 3.13+) and wait with `queue.join()` + `task_done()`.

---

## 4. Structured `asyncio` (`TaskGroup`, `except*`, `to_thread`, Semaphores)

For high-fanout network I/O (hundreds to tens of thousands of concurrent requests), `asyncio` coroutines use kilobytes per task instead of megabytes per OS thread:

* **Prefer `asyncio.TaskGroup` (Python 3.11+)** over raw `asyncio.create_task()`: if any child task raises an error, the group cancels all sibling tasks automatically and raises an `ExceptionGroup` handled cleanly with `except*`.
* **Never block the event loop:** Calling `time.sleep()`, `requests.get()`, or heavy sync disk I/O inside `async def` freezes *every* coroutine on that loop! Offload unavoidable sync calls via **`await asyncio.to_thread(sync_fn, *args)`**.
* **Bound concurrency & enforce timeouts:** Combine `asyncio.Semaphore(max_concurrency)` with `async with asyncio.timeout(seconds):` (Python 3.11+).
* **Detect slow/blocking coroutines in dev:** Run with `asyncio.run(main(), debug=True)` to log warnings whenever a coroutine blocks the event loop >100 ms.

```python
import asyncio
from collections.abc import Awaitable, Callable

async def fetch_bounded(
    urls: list[str],
    fetcher: Callable[[str], Awaitable[str]],
    *,
    max_concurrency: int = 20,
    timeout_s: float = 10.0,
) -> list[str]:
    sem = asyncio.Semaphore(max_concurrency)

    async def _one(url: str) -> str:
        async with sem:
            async with asyncio.timeout(timeout_s):
                return await fetcher(url)

    try:
        async with asyncio.TaskGroup() as tg:
            tasks = [tg.create_task(_one(url)) for url in urls]
    except* TimeoutError as eg:
        raise RuntimeError(f"{len(eg.exceptions)} requests timed out") from eg
    return [t.result() for t in tasks]
```

---

## 5. True CPU Parallelism (`ProcessPoolExecutor` & `InterpreterPoolExecutor`)

Use `concurrent.futures.ProcessPoolExecutor` for CPU-bound pure-Python workloads where **each task does substantial computation relative to the small data sent/returned**:
* Data crossing process boundaries is serialized with `pickle`. Sending huge DataFrames or running microsecond tasks per call makes `ProcessPoolExecutor` *slower* than single-threaded code due to IPC/serialization overhead.
* Always guard process spawning inside `if __name__ == "__main__":` (mandatory on Windows and macOS `spawn` start method).
* On Python 3.14+, evaluate `concurrent.futures.InterpreterPoolExecutor` for lighter-weight multi-core isolation without OS process fork/spawn overhead.

---

## 6. Exact Monetary Math (`Decimal`) & Timezone-Aware `datetime` (UTC)

### 6.1 Never Use Binary `float` for Money
Binary IEEE-754 floats cannot represent base-10 decimals like `0.1` exactly (`0.1 + 0.2 == 0.30000000000000004`). For financial calculations, choose either:
1. **Exact integer minor units** (`amount_cents: int`), or
2. **`decimal.Decimal` constructed from `str`** (never `Decimal(1.45)` from a float!) with explicit `.quantize(...)`:

```python
from decimal import Decimal, ROUND_HALF_UP

unit_price = Decimal("19.99")
tax_rate = Decimal("0.14")
total = (unit_price * (Decimal("1") + tax_rate)).quantize(
    Decimal("0.01"),
    rounding=ROUND_HALF_UP,
)
assert total == Decimal("22.79")
```

### 6.2 Timezone Discipline: Always UTC Internally (`datetime` + `zoneinfo`)
* Never use `time.localtime()` / `time.mktime()` for timezone conversions—they depend on host OS C library rules and break across DST boundaries.
* Never use deprecated naive `datetime.utcnow()`. Always create timezone-aware UTC timestamps (`datetime.now(timezone.utc)`), store and perform all arithmetic in **UTC**, and convert to user local timezones **only at the UI/output edge** using stdlib `zoneinfo.ZoneInfo`:

```python
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

now_utc = datetime.now(timezone.utc)
cairo_time = now_utc.astimezone(ZoneInfo("Africa/Cairo"))
```

---

## 7. Profiling (`cProfile`, `timeit`, `dis`) & Memory Diagnostics (`tracemalloc`, `weakref`)

* **Profile before optimizing:** Developer intuition about Python bottlenecks is wrong far more often than right. Measure with **`cProfile`** (prefer over pure-Python `profile`) and inspect `pstats.Stats(...).sort_stats("cumulative").print_stats(20)` + `.print_callers()`.
* **Micro-benchmarking & Bytecode:** Use `timeit` for small snippet comparisons, and `dis.dis(fn)` when understanding CPython bytecode overhead (e.g., why tuple constants compile to a single `LOAD_CONST` or why f-strings emit `BUILD_STRING`).
* **Pinpointing memory leaks (`tracemalloc`):** `gc.get_objects()` shows *what* exists, not *where* it was allocated. Use `tracemalloc` snapshots to get exact file + line diffs:
  ```python
  import tracemalloc

  tracemalloc.start(10)
  snap1 = tracemalloc.take_snapshot()
  # ... run suspected leaky workload ...
  snap2 = tracemalloc.take_snapshot()
  for stat in snap2.compare_to(snap1, "lineno")[:5]:
      print(stat)
  ```
* **Avoiding reference cycles in caches/observers:** Use `weakref.WeakKeyDictionary`, `weakref.WeakValueDictionary`, or `weakref.WeakSet` when holding cache entries or event listeners that should not keep objects alive past their natural lifetime.

### 2.1 Parallel Subprocess Fan-Out & Safe Timeout Handling
```python
import subprocess

def run_parallel_commands(commands: list[list[str]], *, timeout_s: float = 10.0) -> list[str]:
    procs = [
        subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
        for cmd in commands
    ]
    outputs: list[str] = []
    for proc in procs:
        try:
            stdout, stderr = proc.communicate(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            proc.terminate()
            proc.wait()
            raise TimeoutError(f"Subprocess timed out: {proc.args!r}") from None
        if proc.returncode != 0:
            raise RuntimeError(f"Subprocess failed ({proc.returncode}): {stderr.strip()}")
        outputs.append(stdout)
    return outputs
```

### 3.1 Safe `ThreadPoolExecutor`, `Lock` & Bounded Producer-Consumer `Queue`
```python
from concurrent.futures import ThreadPoolExecutor, as_completed
from queue import Queue
import threading

class ThreadSafeCounter:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._count = 0

    def increment(self, delta: int = 1) -> int:
        with self._lock:
            self._count += delta
            return self._count

def fetch_all_threaded(urls: list[str], fetch_fn, *, max_workers: int = 8) -> dict[str, str]:
    results: dict[str, str] = {}
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        future_to_url = {pool.submit(fetch_fn, u): u for u in urls}
        for future in as_completed(future_to_url):
            url = future_to_url[future]
            results[url] = future.result()  # Re-raises worker exceptions cleanly
    return results

_STOP = object()

def run_bounded_pipeline(items: list[str], process_fn, *, buffer_size: int = 32) -> list[str]:
    """Bounded Queue enforces backpressure so producers never outrun consumers."""
    work_q: Queue[object] = Queue(maxsize=buffer_size)
    output: list[str] = []

    def worker() -> None:
        while True:
            item = work_q.get()
            try:
                if item is _STOP:
                    return
                output.append(process_fn(item))
            finally:
                work_q.task_done()

    t = threading.Thread(target=worker, daemon=True)
    t.start()
    for item in items:
        work_q.put(item)
    work_q.put(_STOP)
    work_q.join()
    t.join()
    return output
```

### 5.1 True CPU Parallelism with `ProcessPoolExecutor`
```python
from concurrent.futures import ProcessPoolExecutor

def count_primes_in_range(bounds: tuple[int, int]) -> int:
    start, end = bounds
    total = 0
    for n in range(max(2, start), end):
        if all(n % d != 0 for d in range(2, int(n**0.5) + 1)):
            total += 1
    return total

def parallel_prime_count(ranges: list[tuple[int, int]]) -> int:
    # Always invoke inside `if __name__ == "__main__":` in executable scripts!
    with ProcessPoolExecutor() as pool:
        return sum(pool.map(count_primes_in_range, ranges))
```

### 7.1 Profiling Snippet (`cProfile` + `pstats`)
```python
from cProfile import Profile
from pstats import Stats

def profile_callable(fn, *args, top_n: int = 15, **kwargs):
    profiler = Profile()
    result = profiler.runcall(fn, *args, **kwargs)
    stats = Stats(profiler)
    stats.strip_dirs().sort_stats("cumulative").print_stats(top_n)
    return result
```
