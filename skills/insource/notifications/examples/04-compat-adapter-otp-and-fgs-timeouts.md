# Examples 04 — Version-Compat Adapters, OTP Pipelines & Android 15 FGS Timeouts

Before-and-after contrast pairs for `references/05-privileges-oems-battery-and-sideloading.md`, `references/06-otp-security-and-version-compatibility.md`, and `references/07-hard-limits-quotas-and-deprecation-reference.md`.

---

## Example 4.1 — Tangled `SDK_INT` Spaghetti vs. Unified Adapter/Strategy Pattern (Overlays vs. `Bubbles API`)
**Gates:** `G1` (Android 10 vs. Android 11+ `Bubbles API` engine split)

### ❌ BEFORE (Avoid — Scattered Version Branches Inside ViewModels & Activities)
```kotlin
// BUG: Every screen duplicates Build.VERSION.SDK_INT checks and leaks WindowManager logic into UI!
if (Build.VERSION.SDK_INT >= 30) { /* build BubbleMetadata + ShortcutInfo */ }
else { /* check Settings.canDrawOverlays + attach WindowManager view */ }
```

### ✅ AFTER (Preferred — Single Interface + Factory Isolating Legacy & Modern Engines)
```kotlin
interface FloatingChatSurface {
    fun presentConversation(threadId: String, sender: String, text: String)
}

class LegacyOverlayChatSurface(private val ctx: Context) : FloatingChatSurface {
    override fun presentConversation(threadId: String, sender: String, text: String) {
        if (Settings.canDrawOverlays(ctx)) OverlayBubbleManager.show(ctx, threadId, sender, text)
        else StandardNotificationFallback.post(ctx, threadId, sender, text)
    }
}

@RequiresApi(Build.VERSION_CODES.R)
class ModernBubblesChatSurface(private val ctx: Context) : FloatingChatSurface {
    override fun presentConversation(threadId: String, sender: String, text: String) {
        val shortcut = ShortcutInfoCompat.Builder(ctx, "chat_$threadId")
            .setShortLabel(sender)
            .setLongLived(true) // Prerequisite for Bubbles API + Direct Share
            .setIntent(ChatActivity.bubbleIntent(ctx, threadId))
            .build()
        ShortcutManagerCompat.pushDynamicShortcut(ctx, shortcut)
        BubbleNotificationPoster.post(ctx, shortcut.id, threadId, sender, text)
    }
}

fun createFloatingChatSurface(ctx: Context): FloatingChatSurface =
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) ModernBubblesChatSurface(ctx)
    else LegacyOverlayChatSurface(ctx)
```

---

## Example 4.2 — Banned `READ_SMS` / Listener OTP Scraping vs. `SMS Retriever` & iOS Domain-Bound OTP
**Gates:** `G2` (Play `READ_SMS` ban), `G1` (Android 15 OTP notification redaction & Android 17 3h SMS delay)

### ❌ BEFORE (Avoid — Rejected on Play Store & Redacted on Android 15+)
```xml
<!-- BUG 1 (G2): Google Play rejects READ_SMS for non-default SMS apps! -->
<uses-permission android:name="android.permission.READ_SMS" />
<!-- BUG 2 (G1): Android 15 automatically redacts OTP notifications from untrusted NotificationListenerService! -->
```

### ✅ AFTER (Preferred — Zero-Permission `SMS Retriever API` + iOS `@domain #code`)
```text
# SMS Format for Android SMS Retriever API (zero permissions, 100% automatic via Play Services):
<#> Your ExampleApp verification code is: 482910
FA+9qCX9VSu

# SMS Format for iOS + Web Domain-Bound OTP (verified against Associated Domains AASA):
Your ExampleApp code is 482910.

@app.example.com #482910
```

```kotlin
// Android: Zero-permission SMS Retriever (falls back to SMS User Consent if legacy gateway omits hash)
fun startOtpListener(ctx: Context) {
    SmsRetriever.getClient(ctx).startSmsRetriever()
        .addOnSuccessListener { /* BroadcastReceiver receives SmsRetriever.SMS_RETRIEVED_ACTION for THIS SMS only */ }
}
```

```swift
// iOS: Mark text field .oneTimeCode so QuickType suggests code strictly for verified @app.example.com
TextField("6-digit code", text: $otpCode)
    .textContentType(.oneTimeCode)
    .keyboardType(.numberPad)
```

---

## Example 4.3 — Android 15 `dataSync` 6-Hour ANR Crash vs. Compliant `onTimeout()` & Off-Device Push
**Gates:** `G1` (Android 15 6h/24h `dataSync` & `mediaProcessing` cap; 3m `shortService` cap) + `G2` (Play Store FGS review)

### ❌ BEFORE (Avoid — Crashes with ANR After 6 Hours on Android 15 & Killed by Xiaomi/Realme)
```kotlin
// BUG 1 (G1): Runs infinite polling loop inside dataSync FGS -> hits Android 15 6h/24h ceiling -> ANR!
// BUG 2 (G1): Never overrides onTimeout(startId, fgsType) -> OS terminates with RemoteServiceException!
// BUG 3 (G2): Rejected on Google Play for continuous background polling!
class PollingSyncService : Service() {
    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        startForeground(1, buildNotification())
        startInfinite1MinutePollingLoop()
        return START_STICKY
    }
}
```

### ✅ AFTER (Preferred — Finite Bounded Work with `onTimeout()` + Off-Device Server Push)
```kotlin
// Architectural rule: Move continuous 1-minute watching to a backend worker sending visible FCM/APNs push!
// Use typed FGS ONLY for bounded user-initiated transfers, ALWAYS handling onTimeout() cleanly:
class BoundedSyncService : Service() {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        ServiceCompat.startForeground(
            this,
            SYNC_NOTIFICATION_ID,
            buildProgressNotification(),
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC else 0,
        )
        scope.launch {
            try { runFiniteCheckpointSync() } finally { stopSelf(startId) }
        }
        return START_NOT_STICKY
    }

    // MANDATORY on Android 14/15+ (G1): Flush checkpoint & stop immediately before OS triggers ANR!
    override fun onTimeout(startId: Int, fgsType: Int) {
        scope.cancel()
        WorkManager.getInstance(applicationContext).enqueue(ResumeSyncWorker.buildRequest())
        stopSelf(startId)
    }
}
```
