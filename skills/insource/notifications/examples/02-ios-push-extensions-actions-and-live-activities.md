# Examples 02 — iOS Foreground Suppression, Action Ordering, Extensions, VoIP & Live Activities

Before-and-after contrast pairs for `references/02-anatomy-templates-actions-and-wake.md`, `references/03-push-pipeline-tokens-and-foreground-routing.md`, and `references/04-live-surfaces-overlays-and-shell-entry-points.md`.

---

## Example 2.1 — Silent Foreground Loss & Misordered iOS Actions vs. Context Suppression & Deterministic `actions[0..1]`
**Gates:** `G1` (iOS default foreground suppression & deterministic compact action slicing)

### ❌ BEFORE (Avoid — Drops Foreground Pushes & Puts Destructive Button in Compact Banner)
```swift
// BUG 1: No userNotificationCenter(_:willPresent:) -> ALL foreground pushes vanish silently!
// BUG 2: Destructive 'DELETE' placed at actions[0] -> Apple Watch & compact banners show Delete instead of Reply!
let category = UNNotificationCategory(
    identifier: "CHAT_MSG",
    actions: [deleteAction, snoozeAction, markReadAction, replyAction],
    intentIdentifiers: [],
    options: []
)
```

### ✅ AFTER (Preferred — Active-Thread Contextual Suppression + Deterministic `actions[0..1]`)
```swift
import UserNotifications

// Order matters strictly on iOS: actions[0] and actions[1] appear in compact surfaces & Apple Watch!
func registerNotificationCategories() {
    let reply  = UNTextInputNotificationAction(identifier: "REPLY", title: "Reply", options: [])
    let read   = UNNotificationAction(identifier: "MARK_READ", title: "Mark as Read", options: [])
    let snooze = UNNotificationAction(identifier: "SNOOZE", title: "Snooze 1h", options: [])
    let delete = UNNotificationAction(identifier: "DELETE", title: "Delete", options: [.destructive, .authenticationRequired])

    let chat = UNNotificationCategory(
        identifier: "CHAT_MSG",
        actions: [reply, read, snooze, delete], // Compact spaces show strictly [Reply, Mark as Read]
        intentIdentifiers: [],
        options: [.customDismissAction]
    )
    UNUserNotificationCenter.current().setNotificationCategories([chat])
}

final class AppNotificationDelegate: NSObject, UNUserNotificationCenterDelegate {
    var activeThreadIdProvider: () -> String? = { nil }

    func userNotificationCenter(
        _ center: UNUserNotificationCenter,
        willPresent notification: UNNotification
    ) async -> UNNotificationPresentationOptions {
        let incomingThread = notification.request.content.userInfo["thread_id"] as? String
        if let incomingThread, incomingThread == activeThreadIdProvider() {
            return [] // User is already reading this exact thread -> suppress redundant banner!
        }
        return [.banner, .sound, .list, .badge]
    }
}
```

---

## Example 2.2 — `UNNotificationServiceExtension` Timeout/RAM Guard & Shared App Group Badge Sync
**Gates:** `G1` (Hard **30-second timeout** and **~24 MB RAM** ceiling on `UNNotificationServiceExtension`)

### ❌ BEFORE (Avoid — Unbounded Download, No Expiry Fallback, Drifting Badge)
```swift
// BUG 1: Downloads giant unresized image -> exceeds ~24 MB RAM limit -> iOS jetsam-kills extension!
// BUG 2: Ignores serviceExtensionTimeWillExpire() -> hangs until OS delivers raw encrypted ciphertext!
override func didReceive(_ request: UNNotificationRequest, withContentHandler contentHandler: @escaping (UNNotificationContent) -> Void) {
    let data = try! Data(contentsOf: URL(string: imageUrl)!) // Synchronous, unbounded, no timeout!
    // ...
}
```

### ✅ AFTER (Preferred — Bounded Timeout, Shared App Group Deduplication & Safe Fallback)
```swift
import UserNotifications

final class NotificationService: UNNotificationServiceExtension {
    private var contentHandler: ((UNNotificationContent) -> Void)?
    private var bestAttempt: UNMutableNotificationContent?
    private var downloadTask: URLSessionDownloadTask?

    override func didReceive(_ request: UNNotificationRequest, withContentHandler handler: @escaping (UNNotificationContent) -> Void) {
        contentHandler = handler
        guard let mutable = request.content.mutableCopy() as? UNMutableNotificationContent else {
            handler(request.content); return
        }
        bestAttempt = mutable

        // 1. Decrypt E2E payload locally first so even if media times out, text is readable!
        if let cipher = mutable.userInfo["ciphertext"] as? String, let plain = CryptoBox.decrypt(cipher) {
            mutable.body = plain
        }

        // 2. Sync authoritative badge via shared App Group container
        let shared = UserDefaults(suiteName: "group.com.example.app")
        let nextBadge = (shared?.integer(forKey: "unread_count") ?? 0) + 1
        shared?.set(nextBadge, forKey: "unread_count")
        mutable.badge = NSNumber(value: nextBadge)

        // 3. Download pre-sized media thumbnail with strict timeout well below 30s OS ceiling
        guard let urlStr = mutable.userInfo["thumb_url"] as? String, let url = URL(string: urlStr) else {
            handler(mutable); return
        }
        let cfg = URLSessionConfiguration.ephemeral
        cfg.timeoutIntervalForResource = 15 // Leave safe margin before 30s hard kill
        downloadTask = URLSession(configuration: cfg).downloadTask(with: url) { tempUrl, _, _ in
            defer { handler(mutable) }
            guard let tempUrl, let dest = try? Self.moveToTempWithExt(tempUrl, ext: "jpg"),
                  let att = try? UNNotificationAttachment(identifier: "img", url: dest) else { return }
            mutable.attachments = [att]
        }
        downloadTask?.resume()
    }

    override func serviceExtensionTimeWillExpire() {
        downloadTask?.cancel()
        if let handler = contentHandler, let best = bestAttempt {
            handler(best) // Always deliver decrypted text cleanly rather than raw ciphertext!
        }
    }
}
```

---

## Example 2.3 — Fatal Unreported `PushKit` VoIP Push vs. Mandatory `CallKit` & `#available` Live Activity
**Gates:** `G1` (iOS 13+ intentionally crashes & revokes VoIP push if `CallKit` is skipped; iOS 16.1+ Live Activity availability)

### ❌ BEFORE (Avoid — Guaranteed iOS 13+ Crash & VoIP Revocation)
```swift
func pushRegistry(_ registry: PKPushRegistry, didReceiveIncomingPushWith payload: PKPushPayload, for type: PKPushType, completion: @escaping () -> Void) {
    // BUG (G1 FATAL): Returning early without reportNewIncomingCall kills the app & revokes future VoIP pushes!
    if isUserInDoNotDisturb() {
        completion()
        return
    }
    reportCall(payload)
    completion()
}
```

### ✅ AFTER (Preferred — Unconditional Synchronous `CallKit` Report + `#available` Live Activity Guard)
```swift
func pushRegistry(_ registry: PKPushRegistry, didReceiveIncomingPushWith payload: PKPushPayload, for type: PKPushType, completion: @escaping () -> Void) {
    guard type == .voIP else { completion(); return }
    let callUUID = UUID(uuidString: payload.dictionaryPayload["call_id"] as? String ?? "") ?? UUID()
    let update = CXCallUpdate()
    update.localizedCallerName = payload.dictionaryPayload["caller"] as? String ?? "Incoming Call"
    update.hasVideo = (payload.dictionaryPayload["has_video"] as? Bool) ?? false

    // MANDATORY on iOS 13+: Report to CallKit unconditionally on EVERY VoIP push!
    callKitProvider.reportNewIncomingCall(with: callUUID, update: update) { _ in
        completion()
    }
}

// Graceful degradation for Live Activities across iOS 15 vs iOS 16.1+
func startOrderTracker(orderId: String, initialEtaMinutes: Int) {
    if #available(iOS 16.1, *), ActivityAuthorizationInfo().areActivitiesEnabled {
        startLiveActivity(orderId: orderId, etaMinutes: initialEtaMinutes)
    } else {
        // Fallback: server sends collapsible APNs updates via apns-collapse-id
        subscribeToCollapsibleOrderPushes(orderId: orderId)
    }
}
```
