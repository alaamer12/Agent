# Workflow Continuity, State Architecture, and Authentication Gates

A mobile application feels disconnected the moment an interruption erases what the user was doing. Workflow continuity is the architectural discipline that preserves user intent across authentication gates, permission prompts, payments, external browsers, pickers, connectivity drops, backgrounding, and OS process termination.

---

## 1. The Four-Layer Mobile State Taxonomy

Never dump every piece of state into one store or let component unmount destroy user work. Classify every piece of state into one of four explicit layers:

| State Category | Examples | Correct Owner | Persistence Medium | Survives Screen Push / Modal? | Survives OS Process Death? |
|---|---|---|---|---|---|
| **1. Transient UI State** | Press highlight, live drag offset `(x, y)`, spring velocity, active ripple, tooltip hover, skeleton shimmer | Compositor / View-local controller | In-memory only | No (resets cleanly to rest) | No |
| **2. Navigation State** | Active bottom tab, per-tab back-stack route IDs & params, open modal/sheet ID & detent, deep-link return target | `NavigationSpatialCoordinator` | OS restoration bundle (`SavedStateHandle` / `SceneStorage` / serialized route tree) | **Yes** | **Yes** (store route IDs, never heavy objects; stay well under Android's 1 MB Binder limit) |
| **3. Persistent Application State** | Cached entities, user profile, feed items, offline outbox queue, settings, saved drafts | Local database (SQLite / Room / SwiftData / MMKV / IndexedDB) | Durable disk storage | **Yes** | **Yes** |
| **4. Resumable Workflow State** | Active multi-step checkout progress, unsubmitted form drafts, selected filter/items, scroll anchor, **pending post-auth / post-permission continuation** | `WorkflowCoordinator` (backed by restoration store + local draft store) | Restoration bundle (small metadata) + local disk (draft payloads, with TTL) | **Yes** | **Yes** (subject to TTL & security validity checks) |

### What Must Always Survive Temporary Interruptions

- Current destination and full per-tab navigation stack.
- User-entered text, unsubmitted forms, and validation state.
- Selected items, active filters, search query, and sort order.
- Exact scroll offset (anchor item ID + pixel offset, not fragile raw pixel count alone).
- Expanded/collapsed accordion, sheet detent, and drawer states.
- Pending user intent (the action that triggered an auth gate, permission, or upgrade).

---

## 2. Mandatory Worked Architecture: Contextual Authentication -> Full-Screen Login -> Seamless Resume

### The Anti-Pattern to Eliminate

User is viewing a product, writing a review, or bookmarking an item while logged out -> taps "Post Review" -> app calls `navigation.replace("Login")` -> user logs in -> app redirects to Home. The user's item, scroll position, and draft are gone.

### The Five-Step Native Experience

```
[Step 1: Unauthenticated Action]
  User on ProductDetail (scrolled to reviews, half-written draft) taps "Post Review"
        |
        v
[Step 2: Contextual Auth Presentation (Sheet / Contextual Drawer)]
  - Original screen remains mounted & visible underneath (state frozen, NOT destroyed)
  - Contextual sheet explains *why*: "Sign in to publish your review — your draft is saved"
  - Shows fast contextual options (Passkey / Sign in with Apple / Google / Continue with Email)
  - User can dismiss sheet to return immediately to their draft with zero loss
        |  (User taps "Continue with Email" or needs full registration/MFA)
        v
[Step 3: Smooth Expansion to Full-Screen Authentication]
  - Transitions into full-screen modal Auth flow backed by the EXACT SAME AuthSessionEngine
  - Full-screen Auth ALSO works standalone when launched directly (e.g., from Settings or Deep Link)
  - Supports login, signup, forgot password, MFA/OTP, passkeys, and social SSO
        |
        v
[Step 4: Authenticate (Success / Failure / Cancel / Interruption)]
  - Handles network errors inline without clearing email/inputs
  - Handles user Cancel -> unwinds cleanly back to original screen WITHOUT executing pending action
  - Handles external OAuth browser / app switch / process death via persisted continuation ID
        |  (Auth succeeds -> new authenticated session active)
        v
[Step 5: Context Restoration & Safe One-Time Resumption]
  - Dismiss full-screen Auth modal AND temporary contextual Auth sheet in one clean unwind
  - Return directly to ProductDetail (NEVER redirect to Home!)
  - Verify original context + user permissions + action freshness + security tier
  - Restore exact scroll offset & draft
  - Execute the pending action ONCE (idempotent) OR ask renewed confirmation if security-sensitive
```

### 2.1 Non-Negotiable Architectural Rule: One Shared Authentication Core

NEVER build two disconnected login systems ("sheet login" vs. "full-screen login"). Separate **business logic** from **presentation shell**:

- **`AuthSessionEngine` (Shared Core):** Owns credential validation, passkeys/SSO, MFA/OTP, secure token storage (Keychain / Android Keystore), refresh mutex, error mapping, and auth state emissions.
- **`AuthGateCoordinator` (Orchestrator):** Intercepts gated actions, persists a zero-secret `PendingContinuation`, controls presentation (`contextualSheet` vs. `fullScreenModal`), monitors completion/cancellation, and runs guarded resumption.
- **Thin Presentation Shells:** `ContextualAuthSheet` (action-specific copy + quick Passkey/SSO + "Continue to Sign In") and `FullScreenAuthFlow` (complete multi-step login/register/MFA UI wired to the identical `AuthSessionEngine`).

### 2.2 Formal Auth Gate State Machine

| State | Event | Guard | Next State | Action / Invariant |
|---|---|---|---|---|
| `UNAUTHENTICATED` | `REQUIRE_AUTH(action)` | No active gate | `CONTEXTUAL_PROMPT` | Mint `continuationId` + `idempotencyKey`; save `PendingContinuation` (zero secrets); open contextual sheet |
| `CONTEXTUAL_PROMPT` | `USER_DISMISS` | - | `UNAUTHENTICATED` | Close sheet; mark continuation `CANCELLED`; origin screen stays untouched |
| `CONTEXTUAL_PROMPT` | `QUICK_SSO_SUCCESS` | Valid session | `RESUMING_CONTEXT` | Close sheet; verify continuation validity |
| `CONTEXTUAL_PROMPT` | `EXPAND_FULL_AUTH` | - | `FULLSCREEN_AUTH` | Present full-screen modal Auth sharing same `continuationId` (keep origin mounted underneath) |
| `FULLSCREEN_AUTH` | `USER_CANCEL` | - | `UNAUTHENTICATED` | Dismiss full-screen Auth AND contextual sheet; mark `CANCELLED`; return to origin |
| `FULLSCREEN_AUTH` | `AUTH_SUCCESS` | Valid session | `RESUMING_CONTEXT` | Dismiss full-screen Auth + contextual sheet in one unwind; return to origin route |
| `RESUMING_CONTEXT` | `VERIFY_CONTINUATION` | Valid, unexpired, user permitted, not executed, low-risk | `EXECUTING_ONCE` | Atomically flip `status = EXECUTING`; execute once with `Idempotency-Key`; confirm -> `CONSUMED` |
| `RESUMING_CONTEXT` | `VERIFY_CONTINUATION` | Security-sensitive (payment, delete, transfer) OR different account | `RENEWED_CONFIRMATION` | Restore filled screen; highlight action and require explicit final confirmation tap |
| `RESUMING_CONTEXT` | `VERIFY_CONTINUATION` | Expired TTL OR insufficient role OR target deleted | `DEGRADED_RETURN` | Restore screen (or valid parent) with calm explanatory banner |

### 2.3 Safe Resumable Action Schema (Security-Critical)

```ts
// STRICT SECURITY INVARIANT:
// NEVER store passwords, OTP codes, session tokens, payment CVVs, or raw PII secrets
// inside PendingContinuation. Store only opaque identifiers and draft store pointers.
export interface PendingContinuation {
  readonly continuationId: string;
  readonly idempotencyKey: string;
  readonly createdAtEpochMs: number;
  readonly expiresAtEpochMs: number;       // e.g., createdAt + 15 * 60 * 1000
  readonly expectedAccountId?: string;     // Set on 401 session-expiry to detect account switch!
  readonly originRoute: {
    tabId: string;
    routeName: string;
    params: Record<string, string | number>;
    scrollAnchorId?: string;
    draftKey?: string;
  };
  readonly intent: {
    actionType: "BOOKMARK" | "POST_REVIEW" | "ADD_TO_CART" | "CHECKOUT_PAY" | "DELETE_ITEM";
    targetId: string;
    requiresRenewedConfirmation: boolean;  // TRUE for money, irreversible delete, permission grants
  };
  status: "PENDING" | "EXECUTING" | "CONSUMED" | "CANCELLED" | "EXPIRED";
}
```

### 2.4 Handling All 9 Real-World Edge Cases

1. **Navigation Stack:** Keep origin mounted underneath (`[TabRoot -> ProductDetail] + Modal(AuthFlow)`). Never call `replace("Login")` or `reset(["Login"])`.
2. **One-Time Execution & Idempotency:** Atomically persist `PENDING -> EXECUTING -> CONSUMED` before calling the backend with `Idempotency-Key`.
3. **Security-Sensitive Renewed Confirmation:** When `requiresRenewedConfirmation == true` (payments, transfers, irreversible delete), NEVER auto-fire silently after login; restore context and require one explicit final confirmation tap.
4. **Account / Permission Mismatch:** If user signs into a different account (`expectedAccountId != currentUserId`) or a role lacking permission, abort execution, preserve or isolate local drafts safely, and explain why cleanly.
5. **Session Expiration (401):** Coalesce concurrent 401s behind one refresh-token mutex; replay silently on refresh success; on refresh failure, freeze outbox, preserve drafts, and launch `AuthGateCoordinator` with `"Your session expired — sign in to continue without losing your work"`.
6. **Deep-Link Continuation:** Synthesize valid parent stack (`[OrdersTab -> OrderList]`) beneath `OrderDetail(4821)` so Back after auth lands on `OrderList`.
7. **App Termination & Process Death:** Persist `PendingContinuation` (zero secrets) to durable storage BEFORE presenting Auth or external OAuth browser; on cold launch, detect unexpired `PENDING` continuation, restore origin stack, and resume.
8. **Network Failure During Resume:** Keep user on restored screen with draft intact; enqueue into offline outbox if safe-optimistic or display inline Retry banner if server-confirmed.
9. **User Cancellation:** Mark `CANCELLED`, unwind all auth overlays, and return to origin with scroll anchor and draft completely intact.

### 2.5 Concrete Polyglot Implementations (SwiftUI, Kotlin/Compose, React Native)

#### A. Swift / SwiftUI (`AuthGateCoordinator`)
```swift
@MainActor final class AuthGateCoordinator: ObservableObject {
    enum Presentation: Equatable { case contextualSheet(reason: String), fullScreen }
    @Published var presentation: Presentation?
    private var continuation: PendingContinuation?
    private let authEngine: AuthSessionEngine
    private let store: ContinuationStore // Local file/UserDefaults with 15-min TTL, ZERO secrets

    func requireAuth(intent: ActionIntent, origin: RouteSnapshot, execute: @escaping () async throws -> Void) {
        if authEngine.isAuthenticated { Task { try? await execute() }; return }
        let pending = PendingContinuation(origin: origin, intent: intent)
        continuation = pending
        store.save(pending)
        presentation = .contextualSheet(reason: intent.userFacingReason)
    }

    func expandToFullScreen() { presentation = .fullScreen }

    func onAuthSucceeded(executor: ActionExecutor) async {
        presentation = nil // Unwinds full-screen AND contextual sheet in one step
        guard var pending = continuation ?? store.loadValid(),
              pending.status == .pending, !pending.isExpired else { return }
        pending.status = .executing
        store.save(pending)

        let accountSwitched = pending.expectedAccountId != nil && pending.expectedAccountId != authEngine.currentUserId
        if pending.intent.requiresRenewedConfirmation || accountSwitched {
            store.markConsumed(pending.continuationId)
            executor.focusAndRequestConfirmation(for: pending, accountSwitched: accountSwitched)
            return
        }
        await executor.executeOnce(pending)
        store.markConsumed(pending.continuationId)
        continuation = nil
    }

    func onAuthCancelled() {
        if let id = continuation?.continuationId { store.markCancelled(id) }
        continuation = nil
        presentation = nil
    }
}
```

#### B. Kotlin / Jetpack Compose (`AuthGateViewModel` + `SavedStateHandle`)
```kotlin
class AuthGateViewModel(
    private val savedStateHandle: SavedStateHandle,
    private val authEngine: AuthSessionEngine,
    private val store: ContinuationStore
) : ViewModel() {
    sealed interface AuthUiPresentation {
        data object None : AuthUiPresentation
        data class ContextualSheet(val reason: String, val continuationId: String) : AuthUiPresentation
        data class FullScreen(val continuationId: String) : AuthUiPresentation
    }

    private val _presentation = MutableStateFlow<AuthUiPresentation>(AuthUiPresentation.None)
    val presentation: StateFlow<AuthUiPresentation> = _presentation.asStateFlow()

    var pendingId: String?
        get() = savedStateHandle["pending_continuation_id"]
        set(value) { savedStateHandle["pending_continuation_id"] = value }

    fun requireAuth(intent: ActionIntent, origin: RouteSnapshot, runImmediately: () -> Unit) {
        if (authEngine.isAuthenticated.value) { runImmediately(); return }
        val pending = store.createPending(intent, origin) // Persisted to SQLite/DataStore, ZERO secrets
        pendingId = pending.continuationId
        _presentation.value = AuthUiPresentation.ContextualSheet(intent.userFacingReason, pending.continuationId)
    }

    fun expandToFullScreen() {
        val id = pendingId ?: return
        _presentation.value = AuthUiPresentation.FullScreen(id)
    }

    fun onAuthSucceeded(executor: ActionExecutor) = viewModelScope.launch {
        _presentation.value = AuthUiPresentation.None // Closes sheet/full-screen; origin stays untouched on NavBackStack
        val id = pendingId ?: return@launch
        val pending = store.claimForExecution(id) ?: return@launch // Atomic PENDING -> EXECUTING + TTL check
        pendingId = null
        val switched = pending.expectedAccountId != null && pending.expectedAccountId != authEngine.currentUserId
        if (pending.intent.requiresRenewedConfirmation || switched) {
            store.markConsumed(id)
            executor.focusAndRequestConfirmation(pending, switched)
        } else {
            executor.executeOnce(pending)
            store.markConsumed(id)
        }
    }

    fun onAuthCancelled() {
        pendingId?.let { store.markCancelled(it) }
        pendingId = null
        _presentation.value = AuthUiPresentation.None
    }
}
```

#### C. React Native / TypeScript (Native Stack Modal + Zustand/MMKV Continuation)
```ts
// Origin screen stays mounted in NativeStack; AuthGate renders contextual BottomSheet
// and pushes FullScreenAuth modal route with presentation: "fullScreenModal".
export async function completeAuthAndResume(
  navigation: NativeStackNavigationProp<RootStackParamList>,
  currentUserId: string,
  executor: (c: PendingContinuation) => Promise<void>
) {
  const pending = continuationStore.claimPendingAtomically(); // Flips PENDING -> EXECUTING + checks TTL
  // Close full-screen auth modal without resetting or touching the underlying tab stack
  if (navigation.canGoBack()) navigation.goBack();
  authGateStore.closeContextualSheet();
  if (!pending) return;

  const accountSwitched = Boolean(pending.expectedAccountId && pending.expectedAccountId !== currentUserId);
  if (pending.intent.requiresRenewedConfirmation || accountSwitched) {
    continuationStore.markConsumed(pending.continuationId);
    uiBus.emit("REQUEST_RENEWED_CONFIRMATION", { pending, accountSwitched });
    return;
  }
  try {
    await executor(pending);
    continuationStore.markConsumed(pending.continuationId);
  } catch (err) {
    // Keep user on restored screen with draft intact; allow inline retry
    continuationStore.markRetryable(pending.continuationId);
    uiBus.emit("SHOW_INLINE_RETRY", { pending, error: err });
  }
}
```

---

## 3. Generalizing Continuity Across 12 Critical Mobile Workflows

| Workflow Interruption | What Breaks in Poor Apps | Native Continuity Contract |
|---|---|---|
| **1. Permission Requests** | Asking on cold launch or forgetting what user tapped after clicking "Allow" (or returning from Settings). | Prime contextually -> fire OS prompt -> on Grant, auto-continue exact action. On return from OS Settings (`onResume` / `scenePhase == .active`), re-check and resume cleanly. |
| **2. Payment Flows (3DS / Apple Pay / Google Pay)** | Losing cart/checkout when 3DS challenge returns, or double-charging on retry. | Persist checkout draft + `paymentIntentId` + `idempotencyKey` before launching wallet/3DS. On return, query authoritative server status before showing receipt or retry. |
| **3. Subscription Upgrades (Paywall Gate)** | Buying Pro inside an editor redirects to Home and loses the active edit. | Present contextual paywall sheet over live editor -> complete StoreKit 2 / Play Billing -> dismiss paywall -> immediately unlock and resume Pro feature in place. |
| **4. External Browser OAuth / Magic Links** | Switching to Safari/Chrome/Mail triggers process kill; returning opens Home. | Use `ASWebAuthenticationSession` / Chrome Custom Tabs; persist PKCE `code_verifier`, `state`, and `PendingContinuation` before handoff; callback URI restores exact origin stack. |
| **5. Camera & Media Selection** | Android kills app while external camera shoots photo; user returns to empty form. | Persist form draft + target attachment slot + temp output URI in `SavedStateHandle`/disk BEFORE launching camera/picker; re-bind captured photo on activity recreation. |
| **6. Multi-Step Forms & Wizards** | Answering step 3 of 5, switching apps, returning to empty step 1. | Auto-save each step locally on blur/next; persist `currentStepIndex` in restoration bundle; support moving back to edit step 2 without wiping step 3. |
| **7. File Uploads** | Backgrounding kills a 40 MB upload and restarts at 0%. | Use chunked resumable uploads (tus / multipart) on `URLSessionConfiguration.background` / Android `WorkManager`; show persistent resumable progress indicator. |
| **8. Checkout & Address/Promo Sub-Flows** | Opening "Add Address" or "Apply Coupon" resets selected payment method. | Keep parent Checkout state owner alive above child routes; sub-flows return typed results into parent draft without reloading sibling fields. |
| **9. Location Access** | Map resets zoom/filters when GPS resolves. | Preserve manual map center/filters; animate to user GPS only when explicitly requested ("Locate Me"), never yanking the map mid-pan. |
| **10. Inbound & Outbound Sharing** | Sharing a photo into your app loses payload if auth or folder pick is needed. | Stage shared payload into local inbox immediately -> run auth/folder picker -> pre-fill composer with staged asset. |
| **11. Interrupted Long Operations** | Cancelling or dropping signal mid-batch leaves inconsistent half-mutated UI. | Track explicit state (`IDLE`, `IN_FLIGHT`, `SUCCEEDED`, `FAILED_RETRYABLE`, `CANCELLED`), guard Back during atomic flight, reconcile with server on recovery. |
| **12. Network Recovery** | App remains stuck on stale "Offline" screen after Wi-Fi returns. | Observe OS reachability (`NWPathMonitor` / `ConnectivityManager`); debounce 1-2s, auto-revalidate failed reads and drain outbox, dismiss offline banner cleanly. |

---

## 4. Authoritative Sources

- Apple UIKit State Preservation: https://developer.apple.com/documentation/uikit/preserving-your-app-s-ui-across-launches
- Android `SavedStateHandle` & Saving UI States: https://developer.android.com/topic/libraries/architecture/saving-states
- Flutter Android State Restoration (1 MB Binder limit): https://docs.flutter.dev/platform-integration/android/restore-state-android
