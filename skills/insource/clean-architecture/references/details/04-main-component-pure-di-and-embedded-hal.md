# 04 - The Main Component (Ch. 26) & Clean Embedded Architecture (Ch. 29)

## 1. The Main Component: Pure DI & Multiple Main Plugins (Ch. 26)

- **Outermost Ultimate Detail:** `Main` sits in Circle 4. Nothing in the application may EVER import `Main` (`no-main-imported-by-app`).
- **Single Composition Point:** Read `process.env` / `os.environ` and instantiate concrete clients (`new PrismaClient()`, `new Stripe()`, `new OpenAI()`, `create_engine()`) **ONCE** inside `Main` and inject them inward.
- **Pure DI Over Reflection DI Containers (Ch. 26, Ch. 32 & 2026 Agentic Clarity):** Prefer plain explicit constructor/factory wiring in `Main` over `@Injectable` / `@Autowired` / `container.resolve()`. Pure DI makes the entire dependency graph 100% statically visible to both compilers and AI coding agents. If a DI framework is used, confine it strictly to `Main`.
- **Multiple `Main` Plugins:** Swap `MainProd`, `MainDev`, `MainTest`, `MainCli`, or per-region configs via distinct `Main` plugins instead of scattering `if (process.env.NODE_ENV === ...)` checks across business files.

## 2. James Grenning's Clean Embedded Architecture (Ch. 29)

### Firmware Redefined (Applies to Web, Cloud & Embedded Alike!)

> **It is not firmware because it lives in ROM; it is firmware because of what it depends on and how hard it is to change as hardware or platforms evolve.**

AI coding agents default to passing Grenning's **App-titude Test** (Kent Beck Step 1: *"just make it work"*), skipping Step 2 (*"make it right"*). This tangles hardware registers, ISRs, RTOS calls, or cloud runtimes straight into business logic, creating the **Target-Hardware / Target-Cloud Bottleneck** where code cannot be tested off-target.

### The Three Hardware/Platform Seams (HAL, PAL, OSAL)

```text
  SOFTWARE (Pure Domain & Application Logic - Long Life, Off-Target Testable!)
  =========================== OSAL (OS / RTOS Abstraction) ====================
  OS / RTOS / Edge Runtime (FreeRTOS, Linux, Cloudflare Workers, AWS Lambda)
  =========================== HAL (Hardware Abstraction) ======================
  FIRMWARE / BSP (Drivers, Flash, UART, GPIO, Sensors)
  =========================== PAL (Processor Abstraction) =====================
  SILICON / COMPILER EXTENSIONS (Registers, ISRs, Custom C Keywords, acmetypes)
```

1. **HAL in Software Vocabulary:** Expose `Indicate_LowBattery()` and `ConfigStore_Save(key, val)`, NEVER `Led_TurnOn(5)` or `Flash_WriteBytes(0x4000, ...)`.
2. **PAL for Silicon & Compiler Portability:** Wrap non-standard compiler extensions (`SBUF0`, `IE = 0b...`, `<acmetypes.h>`) in tiny PAL files and expose standard `<stdint.h>` types so upper software compiles cleanly on any laptop for off-target tests.
3. **OSAL for OS/RTOS Independence:** Wrap threads, mutexes, timers, and queues (`xTaskCreate`, `pthread_create`) behind an OSAL so software runs off-OS and survives RTOS vendor changes.
4. **DRY Conditional Compilation:** Never scatter `#ifdef BOARD_V2` (or `if (process.env.CLOUD === 'aws')`) across dozens of business files! Hide target variations beneath a HAL/Port and bind **ONCE** at link time or in `Main`.
