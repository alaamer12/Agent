# Examples 01 — Android Channels, `POST_NOTIFICATIONS`, Trampolines, `setColorized` & `CallStyle`

Before-and-after contrast pairs for `references/02-anatomy-templates-actions-and-wake.md` and `references/03-push-pipeline-tokens-and-foreground-routing.md`.

---

## Example 1.1 — Single Catch-All Channel & Dead Trampoline vs. Partitioned Channels + Direct `TaskStackBuilder`
**Gates:** `G1` (Android 12 Trampoline ban, Android 12 `PendingIntent` mutability, Android 13 `POST_NOTIFICATIONS`, Android 8 immutable channels)
**Scenario:** Opening a chat thread when the user taps a message notification from a killed process, while allowing users to mute marketing alerts without muting direct messages.

### ❌ BEFORE (Avoid — Trampoline Dead Tap, `requestCode = 0` Collision, Single Channel)
```kotlin
// BUG 1: One catch-all channel -> user mutes promos and permanently loses DMs & security alerts!
// BUG 2 (Android 12+ G1): Routing tap through BroadcastReceiver -> startActivity() is SILENTLY BLOCKED!
// BUG 3 (Android 12+ G1): Missing FLAG_IMMUTABLE crashes immediately with IllegalArgumentException!
// BUG 4: Hardcoded requestCode = 0 causes Thread B's notification to overwrite Thread A's extras!
// BUG 5 (Android 13+ G1): Missing POST_NOTIFICATIONS runtime check -> alert silently dropped!
fun showChatNotification(ctx: Context, threadId: String, sender: String, body: String) {
    val trampoline = Intent(ctx, AnalyticsTrampolineReceiver::class.java).putExtra("thread_id", threadId)
    val pi = PendingIntent.getBroadcast(ctx, 0, trampoline, PendingIntent.FLAG_UPDATE_CURRENT)

    val n = NotificationCompat.Builder(ctx, "default")
        .setSmallIcon(R.drawable.ic_chat)
        .setContentTitle(sender)
        .setContentText(body)
        .setContentIntent(pi)
        .build()
    NotificationManagerCompat.from(ctx).notify(threadId.hashCode(), n)
}
```

### ✅ AFTER (Preferred — Partitioned Channels, Direct Activity `TaskStackBuilder`, Unique `requestCode` & Privacy Redaction)
```kotlin
object NotificationChannels {
    const val CRITICAL_SECURITY = "critical_security"
    const val MESSAGES = "messages"
    const val ORDER_UPDATES = "order_updates"
    const val MARKETING = "marketing"

    fun registerAll(ctx: Context) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return
        val mgr = ctx.getSystemService(NotificationManager::class.java)
        mgr.createNotificationChannels(listOf(
            NotificationChannel(CRITICAL_SECURITY, "Security & Login Alerts", NotificationManager.IMPORTANCE_HIGH),
            NotificationChannel(MESSAGES, "Direct Messages", NotificationManager.IMPORTANCE_HIGH),
            NotificationChannel(ORDER_UPDATES, "Order & Delivery Updates", NotificationManager.IMPORTANCE_DEFAULT),
            NotificationChannel(MARKETING, "Tips & Promotions", NotificationManager.IMPORTANCE_LOW),
        ))
    }
}

fun showChatNotificationSafe(ctx: Context, threadId: String, sender: String, body: String): Boolean {
    // 1. Android 13+ runtime permission guard (G1)
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
        ContextCompat.checkSelfPermission(ctx, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
    ) return false

    // 2. Direct Activity PendingIntent via TaskStackBuilder (zero trampoline + synthetic Home->Inbox->Thread stack!)
    val targetIntent = Intent(Intent.ACTION_VIEW, Uri.parse("https://app.example.com/inbox/$threadId"), ctx, MainActivity::class.java)
    val tapIntent = TaskStackBuilder.create(ctx)
        .addNextIntentWithParentStack(targetIntent)
        .getPendingIntent(
            threadId.hashCode(), // Unique per thread so Thread B never clobbers Thread A!
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

    // 3. Direct Reply RemoteInput requires FLAG_MUTABLE ONLY on the reply PendingIntent
    val replyInput = RemoteInput.Builder("key_reply_text").setLabel("Reply").build()
    val replyPendingIntent = PendingIntent.getBroadcast(
        ctx,
        ("reply:$threadId").hashCode(),
        Intent(ctx, DirectReplyReceiver::class.java).putExtra("thread_id", threadId),
        PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_MUTABLE,
    )
    val replyAction = NotificationCompat.Action.Builder(R.drawable.ic_send, "Reply", replyPendingIntent)
        .addRemoteInput(replyInput)
        .setSemanticAction(NotificationCompat.Action.SEMANTIC_ACTION_REPLY)
        .build()

    // 4. Redacted lock-screen public version (VISIBILITY_PRIVATE)
    val publicPlaceholder = NotificationCompat.Builder(ctx, NotificationChannels.MESSAGES)
        .setSmallIcon(R.drawable.ic_chat)
        .setContentTitle("New message")
        .setContentText("Unlock to read")
        .build()

    val n = NotificationCompat.Builder(ctx, NotificationChannels.MESSAGES)
        .setSmallIcon(R.drawable.ic_chat)
        .setContentTitle(sender)
        .setContentText(body)
        .setCategory(NotificationCompat.CATEGORY_MESSAGE)
        .setVisibility(NotificationCompat.VISIBILITY_PRIVATE)
        .setPublicVersion(publicPlaceholder)
        .setGroup("group_messages")
        .setContentIntent(tapIntent)
        .addAction(replyAction)
        .setAutoCancel(true)
        .build()

    NotificationManagerCompat.from(ctx).notify(threadId.hashCode(), n)
    return true
}
```

**Verification Check:**
- Force-stop app (`adb shell am force-stop com.example.app`), post notifications for Thread A & Thread B, tap Thread A -> lands directly on Thread A, pressing Back lands on Inbox, Logcat shows zero `Indirect notification activity start (trampoline)` errors.

---

## Example 1.2 — Silently Ignored `setColorized(true)` & Crashing Raw `Notification.CallStyle`
**Gates:** `G1` (Android 12 `CallStyle` class availability; FGS binding requirement for `setColorized(true)`)

### ❌ BEFORE (Avoid — Crashes Android 10–11 & Ignores Background Color)
```kotlin
// BUG 1: android.app.Notification.CallStyle throws NoClassDefFoundError on Android 10/11!
val style = android.app.Notification.CallStyle.forOngoingCall(person, hangUpIntent)

// BUG 2: setColorized(true) called with regular notify() is SILENTLY IGNORED by Android (even sideloaded)!
val n = NotificationCompat.Builder(ctx, CHANNEL_ID)
    .setSmallIcon(R.drawable.ic_phone)
    .setColor(Color.parseColor("#1B5E20"))
    .setColorized(true)
    .setOngoing(true)
    .build()
NotificationManagerCompat.from(ctx).notify(42, n)
```

### ✅ AFTER (Preferred — AndroidX `NotificationCompat.CallStyle` + Active Typed FGS)
```kotlin
val caller = Person.Builder().setName("Alex").setImportant(true).build()
val notification = NotificationCompat.Builder(this, NotificationChannels.CALLS)
    .setSmallIcon(R.drawable.ic_phone)
    .setStyle(NotificationCompat.CallStyle.forOngoingCall(caller, hangUpPendingIntent))
    .setUsesChronometer(true) // Zero-CPU OS live call timer!
    .setColor(Color.parseColor("#1B5E20"))
    .setColorized(true)
    .setOngoing(true)
    .build()

// Bound to active typed Foreground Service -> full green colorization renders cleanly & compat works on API 29–36!
ServiceCompat.startForeground(
    this,
    42,
    notification,
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) ServiceInfo.FOREGROUND_SERVICE_TYPE_PHONE_CALL else 0,
)
```
