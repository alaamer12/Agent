# The Physical Feel: Gestures, Motion, Haptics, and Feedback Engineering

The difference between an app that "moves" and an app that feels **physically alive** is closed-loop continuity: touch input drives motion directly with real momentum, every animation can be interrupted mid-flight without snapping, and subtle haptics fuse with visual detents within 10 milliseconds.

---

## 1. Gesture Engineering & Arbitration

### 1.1 Core Mobile Gesture Contracts

| Gesture | Native Interaction Contract | Critical Edge Cases & Conflicts |
|---|---|---|
| **Tap** | Immediate feedback on non-scroll chrome (0 ms); deferred highlight (`~150 ms`) inside scroll views (`delaysContentTouches`) with brief release flash on quick taps `<150 ms`. | Enforce 44x44 pt (iOS) / 48x48 dp (Android) invisible hit-slop; support ~70 pt drag-out hysteresis cancel/re-enter on buttons; reject accidental tap when stopping a fast fling (**Touch-to-Stop Momentum Guard**). |
| **Double Tap** | Reserve strictly for explicit idioms (zoom image/map, like media). **Never** attach a double-tap recognizer to routine buttons or list rows (adds 250-300 ms lag to every single tap!). | On web/WebView, set `touch-action: manipulation` globally to kill browser double-tap-to-zoom latency. |
| **Long Press** | ~350-500 ms threshold with movement < touch slop (~8-10 pt/dp). Fires `.medium` haptic on activation and keeps finger live for single-gesture press-lift-scrub-release menus on iOS. | **MUST** disable browser/OS text selection on UI chrome so long-pressing a button or list row never highlights text. |
| **Drag & Drop** | Clear lift affordance (subtle 1.03x scale + elevation shadow + light haptic). Neighboring items spring aside smoothly; holding near top/bottom viewport edges triggers proximity-scaled auto-scroll. | Cancel cleanly on OS interruption/call; provide accessible alternative actions ("Move Up / Move Down") for screen readers. |
| **Swipe (Row / Card)** | Lock strictly to X-axis after exceeding touch slop (`|dx| > |dy| * 1.15`). Single-open-row invariant; rubber-banded reveal + full-swipe commit threshold with haptic snap. | **Reserve outer 24-32 pt edges for OS back gestures!** Never trap a swipe-row against iOS edge-swipe back or Android Predictive Back. |
| **Edge Swipe** | Leading-edge 1:1 interactive pop on iOS (right edge in RTL); both-edge system Predictive Back on Android 14-16+. | Scrubs views, nav bars, and return-cell deselection continuously; aborting below threshold springs back with **zero screen unmount or state loss**. |
| **Pan** | Free 2D tracking using coalesced touch samples (`coalescedTouches` / `getHistoricalX/Y`) and 1-frame motion prediction (`predictedTouches` / `MotionPredictor`). | Maintain multi-touch centroid stability when a second finger lands or lifts so canvas never teleports. |
| **Pinch & Zoom** | Anchor zoom around live midpoint between the two fingers (never screen center). Rubber-band past min/max bounds and spring back on release. | Double-tap to zoom as accessible one-handed companion; disable viewport pinch-zoom on app chrome in WebViews. |
| **Scroll** | Platform-exact inertia (`d = 0.998/ms` iOS normal; `OverScroller` friction `0.015f` Android) and boundary physics (iOS rubber-band / Android 12+ stretch). | Auto-fade scrollbar; compress scrollbar thumb during rubber-band; tap iOS status bar to scroll primary list to top; touch-to-stop guard consumes tap on fast fling. |
| **Pull-to-Refresh** | Active ONLY when `scrollY == 0` and pulling downward. Progressive gesture-linked fill -> `.medium` haptic at threshold -> smooth hold -> gentle collapse without scroll jump. | Never enable simultaneously inside a drag-to-dismiss modal sheet where downward pull at `offset == 0` owns sheet dismissal. |

### 1.2 Unified Gesture Arbitration State Machine (`[Architecture Rec]`)

```
                              POINTER_DOWN
                     (prepare haptics, record x0,y0,t0)
                                   |
                                   v
                        [PENDING_DISAMBIGUATION]
            _______________________|_______________________
           |           |           |           |           |
   edge zone &     dist>=slop  150ms no    400ms no    POINTER_UP
   horiz angle     (lock X/Y)   move        move       (<150ms,<slop)
           |           |           |           |           |
           v           v           v           v           v
   [EDGE_BACK]  [AXIS_LOCKED] [TAP_TRACK] [CTX_MENU]  [TAP_COMMIT]
        |             |            |           |        (flash row)
        |      hit offset==0   drag >70pt  finger move     |
        |             |            |        over item      v
        |             v            v           |         [IDLE]
        |      [HANDOFF_PARENT] [TAP_SUSP]     |
        |             |        (re-enter ok)   |
        |_____________|________________________|
                      |
                 POINTER_UP (with release velocity v)
                      |
                      v
              [SPRING_SETTLING]  <---- POINTER_DOWN mid-flight:
                      |                INTERRUPT at live pos!
               rest threshold          (if fast fling -> stop only,
                      |                 do NOT fire tap!)
                      v
                    [IDLE]

   * OS_CANCEL / incoming call from ANY state -> SPRING_SETTLING (safe rollback)
```

### 1.3 Nested Gesture Resolution Rules

1. **Parent-Child Axis Orthogonality:** Horizontal carousel inside vertical feed locks to X or Y at touch slop (`~8-10 pt/dp`) and ignores perpendicular drift until release.
2. **Same-Axis Nested Handoff (Scroll inside Sheet / Collapsible Header):** Expanding consumes drag at parent first until fully expanded (`.large` detent / collapsed header), then scrolls child; collapsing scrolls child to `offset == 0`, then transfers remaining delta + release velocity seamlessly to parent drag without lifting the thumb.
3. **System Gesture Priority:** OS edge gestures (iOS edge-swipe back, Home indicator, Android Predictive Back `systemGestures` insets) ALWAYS outrank custom in-app horizontal swipes at screen edges.
4. **Exclusive Multi-Touch Lock:** Sibling actionable buttons and list rows enforce `isExclusiveTouch` (or navigation transition locks) so two simultaneous fingers cannot push duplicate routes or trigger conflicting destructive actions.

---

## 2. Motion Physics, Interruptibility & Concrete Cross-Stack Code

### 2.1 Springs vs. Timing Curves & Exact Physical Formulas

- **Springs for ALL interactive/spatial motion:** Preserve finger release velocity (`initialVelocity`) and maintain C1 continuity across mid-flight grabs. NEVER use fixed CSS `cubic-bezier` for interactive drag releases.
- **Material 3 Expressive Dual Scheme:** **Spatial springs** (position/size/shape; gentle overshoot allowed, restrained on high-frequency utility flows) vs. **Effects springs** (color/opacity; critically damped, zero overshoot).
- **Intent vs. Actual Transition State Machine:** Coordinator Intent (`REST_A`, `TRACKING_GESTURE`, `COMMIT_TO_B`, `CANCEL_TO_A`, `FORCE_ABORT`) vs. Compositor Actual (`AT_A`, `INTERPOLATING(p, v)`, `AT_B`, `CANCELED`). **Invariant:** Never unmount screen `A` while Actual is `INTERPOLATING`; clean up ONLY on `AT_B` (or `AT_A`) with matching `generationId`.

```ts
// Exact iOS Exponential Projection (d = 0.998 normal, 0.990 fast) & Rubber-Band (c ~= 0.55)
export function projectLandingOffset(x0: number, velocityPxPerSec: number, d = 0.998): number {
  return x0 + ((velocityPxPerSec / 1000) * d) / (1 - d);
}
export function rubberBand(rawOverpull: number, viewportDim: number, c = 0.55): number {
  const damped = (1 - 1 / ((Math.abs(rawOverpull) * c) / viewportDim + 1)) * viewportDim;
  return Math.sign(rawOverpull) * damped;
}
```

### 2.2 Concrete Velocity-Preserving Spring & Arbitration Implementations

#### A. Swift / UIKit (Pre-Warmed Haptics + Mid-Flight Interruptible Spring + Epoch Guard)
```swift
final class InterruptibleSheetAnimator {
    private var epoch: UInt64 = 0
    private var animator: UIViewPropertyAnimator?
    private let impact = UIImpactFeedbackGenerator(style: .light)

    func onPanBegan() {
        epoch &+= 1
        impact.prepare() // Lowers Taptic spin-up latency to ~5 ms
        animator?.stopAnimation(true) // Captures live position with 0 px jump
        animator = nil
    }

    func onPanEnded(currentY: CGFloat, velocityY: CGFloat, targetY: CGFloat, onSettled: @escaping () -> Void) {
        let myEpoch = epoch
        let dist = max(abs(targetY - currentY), 1.0)
        let timing = UISpringTimingParameters(dampingRatio: 0.86, initialVelocity: CGVector(dx: 0, dy: velocityY / dist))
        let spring = UIViewPropertyAnimator(duration: 0.45, timingParameters: timing)
        spring.addAnimations { /* set sheet transform to targetY */ }
        spring.addCompletion { [weak self] pos in
            guard let self, myEpoch == self.epoch, pos == .end else { return }
            self.impact.impactOccurred(intensity: 0.7)
            onSettled()
        }
        animator = spring
        spring.startAnimation()
    }
}
```

#### B. Kotlin / Jetpack Compose (`NestedScrollConnection` Sheet-List Velocity Handoff)
```kotlin
class SheetNestedScrollHandoff(
    private val sheetOffset: Animatable<Float, AnimationVector1D>,
    private val maxExpandedY: Float,
    private val onReleaseToDetent: (velocityY: Float) -> Unit,
    private val scope: CoroutineScope
) : NestedScrollConnection {
    // 1. Pre-scroll: if dragging UP while sheet is not yet fully expanded, expand sheet FIRST
    override fun onPreScroll(available: Offset, source: NestedScrollSource): Offset {
        if (available.y < 0f && sheetOffset.value > maxExpandedY) {
            val newY = (sheetOffset.value + available.y).coerceAtLeast(maxExpandedY)
            val consumedY = newY - sheetOffset.value
            scope.launch { sheetOffset.snapTo(newY) }
            return Offset(0f, consumedY)
        }
        return Offset.Zero
    }

    // 2. Post-scroll: once inner list hits top (offset==0), leftover downward delta drags sheet down
    override fun onPostScroll(consumed: Offset, available: Offset, source: NestedScrollSource): Offset {
        if (available.y > 0f) {
            scope.launch { sheetOffset.snapTo(sheetOffset.value + available.y) }
            return Offset(0f, available.y)
        }
        return Offset.Zero
    }

    // 3. Fling handoff: transfer exact remaining release velocity to detent spring
    override suspend fun onPostFling(consumed: Velocity, available: Velocity): Velocity {
        if (sheetOffset.value > maxExpandedY) {
            onReleaseToDetent(available.y)
            return available
        }
        return Velocity.Zero
    }
}
```

#### C. React Native (UI-Thread Reanimated + Gesture Handler Axis Lock & Velocity Spring)
```ts
import { Gesture } from "react-native-gesture-handler";
import { useSharedValue, withSpring, runOnJS } from "react-native-reanimated";

// Runs 100% on UI thread at 120 Hz; never crosses JS bridge during drag
export function useSwipeRowGesture(onFullCommit: () => void) {
  const translateX = useSharedValue(0);
  const committed = useSharedValue(false);

  return Gesture.Pan()
    .activeOffsetX([-12, 12])   // Require 12 pt horizontal travel before claiming
    .failOffsetY([-10, 10])     // Immediately yield to vertical parent scroll!
    .onUpdate((e) => {
      translateX.value = Math.min(0, Math.max(-220, e.translationX));
    })
    .onEnd((e) => {
      if (translateX.value < -150 || e.velocityX < -900) {
        committed.value = true;
        translateX.value = withSpring(-360, { velocity: e.velocityX, damping: 24, stiffness: 260 });
        runOnJS(onFullCommit)();
      } else {
        translateX.value = withSpring(0, { velocity: e.velocityX, damping: 22, stiffness: 280 });
      }
    });
}
```

#### D. Flutter (`SpringSimulation` Velocity Continuity)
```dart
void settleWithVelocity(AnimationController controller, double currentPx, double targetPx, double velocityPxPerSec, double maxPx) {
  const spring = SpringDescription(mass: 1.0, stiffness: 320.0, damping: 30.0);
  final sim = SpringSimulation(spring, currentPx / maxPx, targetPx / maxPx, velocityPxPerSec / maxPx);
  controller.animateWith(sim); // Interruptible mid-flight by controller.stop() on next pointer down
}
```

---

## 3. Purposeful Haptics & Synchronized Feedback

| Interaction Moment | Semantic Meaning | iOS (`UIFeedbackGenerator` / `.sensoryFeedback`) | Android (`HapticFeedbackConstants`) | Cross-Platform |
|---|---|---|---|---|
| **Picker wheel / segmented scrub / slider tick** | Fine mechanical detent | `UISelectionFeedbackGenerator.selectionChanged()` | `CLOCK_TICK` / `SEGMENT_FREQUENT_TICK` | `selectionAsync` / `selectionClick` |
| **Switch toggle / sheet detent snap / card lift** | Light physical contact | `UIImpactFeedbackGenerator(.light)` | `TOGGLE_ON` / `TOGGLE_OFF` / `GESTURE_THRESHOLD_ACTIVATE` | `Light` / `lightImpact` |
| **PTR threshold / long-press pop / full-swipe commit** | Definite threshold | `UIImpactFeedbackGenerator(.medium)` | `LONG_PRESS` / `GESTURE_START` / `CONFIRM` | `Medium` / `mediumImpact` |
| **Payment complete / biometric unlock / task done** | Positive completion | `UINotificationFeedbackGenerator(.success)` | `CONFIRM` | `Success` |
| **Invalid submit / blocked action / destructive warning** | Boundary or rejection | `UINotificationFeedbackGenerator(.error/.warning)` | `REJECT` | `Error` / `Warning` |

**When Haptics Must NOT Be Used:** Routine list/link taps, every keystroke, free-scroll velocity ticks, background events not triggered by the user, or coarse `navigator.vibrate(100)` WebView buzzes. Always call `prepare()` on pointer down (iOS), route subtle UI audio through `AVAudioSession.Category.ambient` (obeys Silent Switch, never pauses Spotify), and honor **Reduced Motion** (swap spatial slides/zooms/bounces for calm 150-200 ms cross-dissolves).

---

## 4. Authoritative Sources

- Apple HIG Playing Haptics: https://developer.apple.com/design/human-interface-guidelines/playing-haptics
- Android Developers Haptics: https://developer.android.com/develop/ui/views/haptics
- Android Predictive Back Motion Specs: https://developer.android.com/design/ui/mobile/guides/patterns/predictive-back
- Material Design 3 Motion & Transitions: https://m3.material.io/styles/motion/transitions
- React Native Gesture Handler Docs: https://docs.swmansion.com/react-native-gesture-handler/docs/fundamentals/getting-started/
