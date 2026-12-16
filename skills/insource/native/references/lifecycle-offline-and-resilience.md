# Offline Behavior, Mobile Lifecycle, Biometrics, and Resilience Engineering

Mobile devices move through elevators, subways, flaky Wi-Fi handoffs, airplane mode, low-RAM background kills, and expiring auth tokens every day. A native app treats imperfect connectivity and abrupt OS termination as **normal operating states**, not fatal exceptions.

---

## 1. Optimistic vs. Server-Confirmed Operations (Safety Boundary)

| Category | Examples | Optimistic Allowed? | Required Architecture | Failure / Rollback Contract |
|---|---|---|---|---|
| **Safe Optimistic (Reversible, User-Scoped)** | Like, bookmark, favorite, mark read/unread, archive, reorder personal list, save draft note, toggle user preference | **Yes (Frame 0)** | Mutate local DB/UI immediately on frame 0; push operation with `idempotencyKey` onto durable SQLite Outbox queue; sync silently in background. | On permanent 4xx rejection, revert smoothly, preserve draft, show non-blocking Snackbar with clear reason & Retry. |
| **Conditional Optimistic (Pending-State Visible)** | Send chat message, post comment, create personal task, attach photo | **Yes (with explicit `Sending / Queued` badge)** | Insert immediately into local list with `clientTempId` and subtle pending indicator; reconcile server ID on ACK. | Never pretend a queued message was delivered. Display inline `"Failed to send — Tap to retry"` directly on the item. |
| **Server-Confirmed ONLY (Financial, Scarcity, Irreversible, Security)** | Payment/checkout charge, seat/inventory lock, money transfer, password/MFA/role change, account deletion, legal consent | **NEVER** | Disable submit immediately (prevent double-tap!), show inline button progress, send `Idempotency-Key`, lock accidental sheet/Back dismissal during flight. | If connection drops mid-flight, **NEVER blindly auto-retry a charge!** Query authoritative server status by `idempotencyKey`/`paymentIntentId` on reconnect before offering retry. |

---

## 2. Screen State Machine & Error Preservation

Every data-driven screen must explicitly model all seven states rather than binary `loading / loaded`:

```
[COLD_EMPTY] --(local DB hit <400ms)--> [CACHED_REVALIDATING] --(200 delta)--> [POPULATED]
      |                                          |                                  |
  (no cache)                           (pull-to-refresh fails)              (0 items after filter)
      v                                          v                                  v
[INITIAL_SKELETON]                     [POPULATED + INLINE_ERROR]          [EMPTY (Filtered)]
      |                                 (NEVER wipe existing list!)
  (network fails)
      v
[FULL_ERROR + RETRY]  <--(auto-recovers on NWPathMonitor / ConnectivityManager online)--+
```

**Human-Grade Error Copy Rule:** Never expose raw `HTTP 500`, `NSURLErrorDomain -1009`, `JSON parse error`, or stack traces to users. State (1) what happened in plain language, (2) whether their data is safe (`"Your draft is saved"`), and (3) one concrete next action (`"Retry"` / `"Work Offline"`).

---

## 3. Cached Reads, Durable Outbox, Retry Backoff & Conflict Resolution

- **Frame-0 Cached Reads:** Hydrate from SQLite / Room / CoreData / SwiftData / MMKV / IndexedDB in < 400-600 ms and merge background deltas without jumping the scroll anchor. Show a calm freshness timestamp (`"Updated 14m ago · Offline"`) for time-sensitive domains (prices, flight gates, stock).
- **Non-Blocking Offline Signal & Captive Portals:** Show a calm inline banner (`"Offline — changes will sync automatically"`), never a blocking modal popup. Combine OS reachability (`NWPathMonitor` / `ConnectivityManager.NetworkCallback`) with real request health detection because hotel/airport Wi-Fi captive portals report "connected" with zero internet.
- **Persistent Outbox Schema:** Store `{ opId, idempotencyKey, entityType, entityId, mutationType, payloadJson, baseVersion, attemptCount, nextRetryAt, status }` in durable local DB so pending writes survive OS process death.
- **Retry Backoff:** Exponential backoff with jitter (`2s -> 4s -> 8s -> 16s -> 60s`), pausing while offline and draining immediately upon stable reconnect (1-2s debounce). Stop retrying permanent 4xx errors (`400`, `403`, `404`, `422`) and surface inline recovery.
- **Conflict Resolution:** Send field-level `PATCH` + `baseVersion`/ETag (never blind full-object overwrites). For preferences/flags use Last-Write-Wins; for high-value user edits (documents, forms, notes) detect `409 Conflict` and preserve the user's local draft alongside server state (`"Keep Mine / Use Latest / Compare"`).

---

## 4. Mobile Lifecycle, Process Death, Uploads & Session Recovery

### 4.1 OS Lifecycle Transition Matrix

| OS Lifecycle Event | iOS Hook | Android Hook | Mandatory App Behavior |
|---|---|---|---|
| **Resign Active / Inactive** | `sceneWillResignActive` / `.inactive` | `onPause()` | Apply **privacy snapshot blur/shield** on sensitive screens (finance, health, auth); flush debounce timers; pause foreground-only media. |
| **Enter Background** | `sceneDidEnterBackground` / `.background` | `onStop()` | Immediately persist nav route IDs, scroll anchor, form drafts, and pending continuations; stop all animations/timers/polling; hand large uploads to `URLSession.background` / `WorkManager`; trim non-essential caches. |
| **Memory Warning** | `didReceiveMemoryWarning` | `onTrimMemory(level)` | Evict decoded image/bitmap memory caches and off-screen view pools while preserving navigation and user drafts. |
| **OS Process Kill** | Silent jetsam kill while suspended | Silent LMK kill while backgrounded (after `onSaveInstanceState`) | Restore exact tab, back stack, scroll anchor, unsent drafts, and unexpired `PendingContinuation` on next launch. |
| **Enter Foreground / Resume** | `sceneWillEnterForeground` / `.active` | `onStart()` / `onResume()` | Remove privacy shield; re-check OS permissions (user may have changed them in Settings!); revalidate stale queries; drain outbox; check biometric lock grace timer. |

### 4.2 Process-Death Restoration & Android 1 MB Binder Discipline
- **Android Binder Cap (`[Official Platform]`):** `onSaveInstanceState`, `SavedStateHandle`, and Flutter `RestorationBucket` share Android's ~1 MB Binder transaction buffer (`TransactionTooLargeException` crash if exceeded). Store ONLY lightweight route IDs, tab ID, scroll item index/offset, and `draftKey` in instance state; store actual text drafts and media paths in SQLite/files!
- **Logout Hygiene:** Explicit Sign Out atomically purges all restoration bundles, local drafts, offline outbox queues, cached user DB tables, biometric keys, and push tokens.

### 4.3 Resumable Uploads, Biometrics Grace Period & In-App Review Etiquette
- **Chunked Resumable Uploads:** Persist `{ uploadId, fileUri, bytesUploaded, chunkSize }` in local DB and transfer via `URLSessionConfiguration.background` (iOS) / `WorkManager` (Android) with determinate byte progress and Pause/Cancel/Retry.
- **Single-Flight 401 Refresh Mutex:** Coalesce concurrent `401` responses behind ONE refresh-token lock, replay on success, and on refresh failure freeze outbox + preserve drafts + launch `AuthGateCoordinator` with account-mismatch guard.
- **Biometrics & App-Lock Grace Period (`[Pattern]`):** For finance/private apps with Face ID / `BiometricPrompt`, implement a configurable **background grace period (e.g., 30-60s)** so briefly switching to Messages to copy an OTP or opening the photo picker does NOT force an infuriating biometric prompt every 5 seconds! Always fall back cleanly to device passcode (`LAPolicy.deviceOwnerAuthentication` / `DEVICE_CREDENTIAL`) and store auth tokens in Keychain / Android Keystore (NEVER plaintext `AsyncStorage`/`SharedPreferences`).
- **In-App Review Timing (`SKStoreReviewController` / Play In-App Review API):** Prompt ONLY immediately after a genuine positive milestone (e.g., 3rd completed order/task), never on cold launch, never mid-task, never after an error, and never via custom fake star-rating gates that violate store policies.

---

## 5. Authoritative Sources

- Apple UIKit State Preservation: https://developer.apple.com/documentation/uikit/preserving-your-app-s-ui-across-launches
- Apple Background Execution (`BGTaskScheduler` / `URLSession`): https://developer.apple.com/documentation/backgroundtasks
- Android Saving UI States (`SavedStateHandle`, `onSaveInstanceState`): https://developer.android.com/topic/libraries/architecture/saving-states
- Android Offline-First Guide: https://developer.android.com/topic/architecture/data-layer/offline-first
- Android `WorkManager`: https://developer.android.com/develop/background-work/background-tasks/persistent
- Flutter Android State Restoration: https://docs.flutter.dev/platform-integration/android/restore-state-android
