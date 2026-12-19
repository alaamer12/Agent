# Examples 03 — Backend Push Payloads (FCM v1 & APNs HTTP/2) & Logout Token Isolation

Before-and-after contrast pairs for `references/03-push-pipeline-tokens-and-foreground-routing.md` and `references/07-hard-limits-quotas-and-deprecation-reference.md`.

---

## Example 3.1 — Legacy FCM & Broken APNs Headers vs. Modern FCM HTTP v1 & APNs HTTP/2
**Gates:** `G1` (4 KB cap, dead Legacy FCM API, mandatory `apns-push-type`, `apns-priority: 5` for silent push, Android `notification` vs `data`-only trap)

### ❌ BEFORE (Avoid — Dead Legacy FCM, Broken APNs Priority, Zero TTL, No Collapse Key)
```json
// BUG 1: Sent to dead Legacy endpoint https://fcm.googleapis.com/fcm/send with static Server Key!
// BUG 2: Includes BOTH "notification" and "data" -> Android background bypasses onMessageReceived() -> shows raw encrypted text!
// BUG 3: No TTL -> stale 6-hour-old OTP/ride alert pops up after user turns off Airplane Mode!
// BUG 4 (APNs): Sends content-available: 1 with apns-priority: 10 and omits apns-push-type -> APNs rejects/throttles!
{
  "to": "<device_token>",
  "priority": "high",
  "notification": { "title": "Encrypted", "body": "aGVsbG8=" },
  "data": { "ciphertext": "aGVsbG8=" }
}
```

### ✅ AFTER (Preferred — FCM HTTP v1 `data`-Only + APNs HTTP/2 Compliant Headers, TTL & Collapse)
```json
// 1. Android Encrypted Chat Push (FCM HTTP v1: POST /v1/projects/<id>/messages:send)
// Data-only invokes onMessageReceived() in foreground AND background so app decrypts & groups cleanly!
{
  "message": {
    "token": "<fcm_token>",
    "android": {
      "priority": "HIGH",
      "ttl": "300s",
      "collapse_key": "thread_42"
    },
    "data": {
      "event_id": "evt_9f82a1",
      "type": "chat_message",
      "thread_id": "42",
      "ciphertext": "<base64_e2e_payload>"
    }
  }
}
```

```json
// 2. iOS Encrypted Chat Push (APNs HTTP/2 Headers + Body)
// Headers:
//   apns-topic:       com.example.app
//   apns-push-type:   alert
//   apns-priority:    10
//   apns-collapse-id: thread_42
//   apns-expiration:  1766086800
{
  "aps": {
    "alert": { "title": "New Message", "body": "Encrypted message" },
    "mutable-content": 1,
    "sound": "default",
    "badge": 3,
    "thread-id": "thread_42",
    "category": "CHAT_MSG",
    "interruption-level": "active"
  },
  "event_id": "evt_9f82a1",
  "thread_id": "42",
  "ciphertext": "<base64_e2e_payload>"
}

// 3. iOS Silent Background Sync / Cross-Device Dismiss Push
// Headers:
//   apns-push-type:   background
//   apns-priority:    5          <-- MANDATORY (NEVER 10 for background pushes!)
//   apns-expiration:  0
{
  "aps": { "content-available": 1, "badge": 0 },
  "action": "dismiss_thread",
  "thread_id": "42"
}
```

---

## Example 3.2 — Shared-Device Token Leak vs. Atomic Logout Purge & Backend Rebinding
**Gates:** `G1` / Security hygiene (`references/03-push-pipeline-tokens-and-foreground-routing.md`)

### ❌ BEFORE (Avoid — User B Receives User A's Private Notifications After Account Switch)
```kotlin
// BUG: Only clears local auth token; leaves push token bound to User A on server and notifications in shade!
fun logout() {
    prefs.edit().remove("auth_jwt").apply()
    navigateToLogin()
}
```

### ✅ AFTER (Preferred — Complete Client Purge + Backend Single-Owner Token Revocation)
```kotlin
suspend fun logoutSafely(ctx: Context, api: DeviceApi, localDb: AppDb) {
    val currentToken = localDb.getRegisteredPushToken()

    // 1. Immediately clear local visible surfaces so next user sees zero residual private data
    NotificationManagerCompat.from(ctx).cancelAll()
    ActiveForegroundServices.stopAll(ctx)
    ShortcutManagerCompat.removeAllDynamicShortcuts(ctx) // Clears User A's Direct Share & Bubble shortcuts!

    // 2. Revoke token on backend (queue in durable WorkManager outbox if currently offline)
    if (currentToken != null) {
        runCatching { api.unregisterPushToken(currentToken) }
            .onFailure { OutboxScheduler.enqueueTokenRevoke(ctx, currentToken) }
    }

    // 3. Clear local auth, dedup cache & session state
    localDb.clearUserSession()
}

// Backend SQL invariant on POST /devices/push-token (guarantees 1 active user per physical token):
// INSERT INTO device_push_tokens (token, user_id, platform, updated_at)
// VALUES ($1, $2, $3, NOW())
// ON CONFLICT (token) DO UPDATE SET user_id = EXCLUDED.user_id, updated_at = NOW();
// And prune immediately on FCM UNREGISTERED / APNs 410 Gone!
```
