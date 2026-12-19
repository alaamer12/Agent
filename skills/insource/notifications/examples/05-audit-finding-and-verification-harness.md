# Examples 05 — Golden `/notifications` Audit Finding & Hostile Device Test Commands

Before-and-after output calibration and executable device verification commands for `references/09-audit-checklists-anti-patterns-and-verification.md`.

---

## Example 5.1 — Generic Advice vs. Golden 7-Field `/notifications` Audit Finding

### ❌ BEFORE (Avoid — Vague, Ungrounded, Missing Gate & Verification)
> "Make sure your notifications work on Android 12 and 13, check your permissions, and test background delivery on different phones."

### ✅ AFTER (Preferred — Evidence-Backed 7-Field `/notifications` Audit Finding)
```markdown
### [P0] [Gate G1] [Confirmed Defect] Notification Tap Routes Through Blocked BroadcastReceiver Trampoline (`Android 12+`)
1. **Location & Affected Flow:** `android/app/src/main/java/com/example/push/PushRenderer.kt:74-86` — Order status push tap routing
2. **What Currently Happens:** `PushRenderer.showOrderUpdate()` attaches `PendingIntent.getBroadcast(ctx, 0, Intent(ctx, OrderClickReceiver::class.java), PendingIntent.FLAG_UPDATE_CURRENT)` to `.setContentIntent(...)`, and `OrderClickReceiver.onReceive()` logs analytics then calls `ctx.startActivity(orderIntent)`.
3. **Why It Is Wrong:** Violates Android 12+ Notification Trampoline ban (`G1`)—tapping the notification is silently blocked by `ActivityManager` so clicks appear completely dead. It also omits `FLAG_IMMUTABLE` (crashing API 31+) and hardcodes `requestCode = 0` (so Order #2 overwrites Order #1's tap extras).
4. **Expected Platform Behavior (Android & iOS):** On Android 12+, tapping the notification launches `MainActivity` directly with a synthesized back stack (`Home -> Orders -> Order #42`) via `TaskStackBuilder` (`FLAG_IMMUTABLE`, unique `requestCode`), recording analytics inside `MainActivity`. On iOS, `userNotificationCenter(_:didReceive:)` routes through the same unified deep-link queue.
5. **Proposed Implementation:** Delete `OrderClickReceiver`, wire `.setContentIntent(...)` directly to `TaskStackBuilder.create(ctx).addNextIntentWithParentStack(MainActivity.orderIntent(ctx, orderId)).getPendingIntent(orderId.hashCode(), PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)`, and log `notification_opened` in `MainActivity.handleDeepLink()`.
6. **Classification:** `P0` · `G1` · `Confirmed Defect`
7. **Verification Steps:** Run `adb shell am force-stop com.example.app`, send pushes for Order #101 and Order #102, tap Order #101 -> assert `MainActivity` opens directly to Order #101, pressing Back lands on `OrdersList`, and `adb logcat -d | grep -i trampoline` returns zero matches.
```

---

## Example 5.2 — Executable `adb` Hostile Verification Commands (Android)

Run these commands against a release build on real hardware or an API 35/36 emulator during QA:

```bash
# 1. Force Deep Doze Mode & test High-Priority visible FCM delivery
adb shell dumpsys deviceidle force-idle
# (Send high-priority visible FCM push -> verify immediate wake/render!)
adb shell dumpsys deviceidle unforce

# 2. Simulate hostile App Standby Buckets (RARE / RESTRICTED)
adb shell am set-standby-bucket com.example.app rare
adb shell am get-standby-bucket com.example.app
# Reset after test:
adb shell am set-standby-bucket com.example.app active

# 3. Verify Cold-Launch Tap Routing & Zero Trampoline Blocks
adb shell am force-stop com.example.app
# (Send 2 notifications for Thread A & Thread B, tap Thread A)
adb logcat -d | grep -iE "trampoline|NotificationManager|ForegroundService"

# 4. Inspect Active Channels, User Mute State & Blocked Groups
adb shell dumpsys notification --noredact | grep -A 30 "com.example.app"

# 5. Test Android 15 FGS dataSync/shortService Timeout Behavior
adb shell dumpsys activity services com.example.app

# 6. Personal Sideloading Without Triggering Restricted Settings (ECM)
adb install -r app-release.apk
# Optional personal-device ADB permission grant (never available to Play apps):
# adb shell pm grant com.example.app android.permission.WRITE_SECURE_SETTINGS
```
