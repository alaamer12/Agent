# Startup Perception, Complex Lists, Media Pipelines, Audio Focus & Real-Time UI

Many mobile apps pass a static visual review yet collapse in real daily use: a white splash flash on launch, scroll position jumping wildly when chat history loads, 4K photos causing OOM kills, inline videos pausing the user's Spotify, or streaming messages yanking the screen out from under the user's thumb. This reference defines the exact engineering contracts for these critical runtime seams.

---

## 1. Cold, Warm, and Hot Launch Choreography

### 1.1 Manual Splash Screen Handoff (Zero White Flash)
The OS draws a static launch screen (`LaunchScreen.storyboard` on iOS; Android 12+ `SplashScreen` API) while the process initializes. A jarring white flash occurs when the splash screen dismisses BEFORE frame 1 of real UI has hydrated.

- **Android:** Hold the splash screen using `installSplashScreen().setKeepOnScreenCondition { !viewModel.isFirstFrameReady }` until session + local cached frame 1 are ready (cap hold strictly at <= 500-800 ms; fall back to skeleton if cold-empty!).
- **iOS:** Match `LaunchScreen` background color and base chrome geometry to the initial screen's light/dark theme; avoid blocking `application(_:didFinishLaunchingWithOptions:)` with network calls or heavy synchronous disk migrations.
- **React Native / Expo / Capacitor:** Set `SplashScreen.preventAutoHideAsync()` (Expo) or `launchAutoHide: false` (`capacitor.config.ts`) and call `SplashScreen.hide()` ONLY inside the first-layout/first-paint callback after local cache renders.

### 1.2 Zero-Reflow Fonts & Post-First-Paint Deferral
- **Bundled Local Fonts:** Package custom/brand fonts inside the binary/local bundle (NEVER fetch primary UI fonts from a remote CDN at launch) so frame 0 renders with final glyph metrics and zero FOUT/FOIT layout jump.
- **Initialization Tiering:**
  - *Tier 0 (Before First Frame — target < 300 ms):* Session token read, restored navigation route ID, local SQLite/MMKV cache read for visible tab.
  - *Tier 1 (After First Paint — `InteractionManager` / `Choreographer.postFrameCallback` / `Task.detached`):* Analytics SDKs, crash reporters, remote feature flags, push-token registration, background delta sync.
  - *Tier 2 (Lazy on Route Entry):* Secondary tabs, Settings, PDF/chart libraries, onboarding assets.

---

## 2. Production List Engineering: Virtualization, Scroll Anchoring & Multi-Select

### 2.1 Virtualization, Recycling & Bounded Prefetch Windows
Never mount 500 full DOM/view nodes for a long feed. Bound active memory tightly:

| Tier | Starting Budget | Materialized Resources | Cleanup on Exit |
|---|---|---|---|
| **Active Viewport** | `1.0x` viewport height | Live bound cells, display-sized bitmaps, max **1** active video | Pause video immediately; keep bitmap briefly |
| **Warm Buffer** | `+/- 0.5-1.0x` viewport height | Recycled pre-measured cells; decoded bitmaps ready | Detach & return cell to recycler pool |
| **Prefetch Window** | `+2-5` items ahead (velocity-adaptive) | JSON metadata + compressed disk bytes (NOT raw RGBA bitmaps!) | Cancel in-flight fetches via `CancellationToken` |
| **Cell Binding Epoch (`bindId`)** | Per recycled view instance | Every async image/data bind checks `jobEpoch == cell.bindId` | Discard stale decode so wrong avatar NEVER flashes! |

### 2.2 Bidirectional Pagination & Scroll Position Anchoring
- **Prepending Items at the Top (Chat History / "Load Newer"):** Inserting rows above the current viewport shifts every item's Y offset downward and causes a disorienting jump unless anchored.
  - **iOS:** `UICollectionView` batch updates compensating `contentOffset.y` OR SwiftUI `scrollPosition(id:)`.
  - **Android:** `LazyColumn` stable `key = { item.id }` with `firstVisibleItemIndex` + `firstVisibleItemScrollOffset` delta anchoring.
  - **React Native:** `maintainVisibleContentPosition={{ minIndexForVisible: 0 }}` on `ScrollView`/`FlashList`.
- **Infinite Bottom Pagination:** Prefetch next page when user is ~3-5 items from the end (NOT after hitting a dead stop!). Render a calm inline footer: `Loading spinner` -> on error, inline `"Couldn't load more · Retry"` footer (never wiping the 40 already-loaded items!) -> at end, subtle end-of-list cap or clean spacing.
- **Variable-Height Stability:** Always reserve explicit aspect ratios (`aspectRatio(w / h)`) from server metadata for photos/videos/embeds BEFORE media loads so scrollbar length and row positions never jump mid-scroll.

### 2.3 Multi-Select List Mode
- **Entry:** Long-press a row (Android) or tap `"Edit / Select"` toolbar button (iOS). Emit subtle `.light` haptic.
- **Chrome Transformation:** Replace standard header with Contextual Selection Bar (`"3 Selected"`, `"Select All"`, `"Cancel"`) and present a bottom action bar (`Archive`, `Move`, `Delete`) while hiding competing FABs.
- **Exit:** System Back on Android (or `"Cancel"` / `"Done"` on iOS) exits selection mode FIRST without popping the screen! Clear selections cleanly after batch actions complete (with Undo Snackbar if reversible).

---

## 3. Real-Time, Streaming & Chat UI Stability

When WebSockets, Server-Sent Events (SSE), or live prices update a visible screen:

- **Never Yank a Scrolled-Up Reader:** Track `isNearBottom` (e.g., within 60-100 pt of bottom edge).
  - If `isNearBottom == true`: smoothly auto-scroll to reveal incoming messages/tokens.
  - If `isNearBottom == false` (user scrolled up reading history): **keep viewport anchored strictly where the user is reading**, and show a floating pill button (`"3 new messages ↓"`) that smoothly scrolls to bottom when tapped!
- **Tabular Figures (`tnum`) for Live Numbers:** Always apply monospaced lining digits (`monospacedDigitSystemFont` / `fontFeatureSettings = "tnum"` / `font-variant-numeric: tabular-nums`) to live tickers, countdowns, audio timers, and upload speeds so digits never jitter horizontally left-right.
- **Batch High-Frequency Updates:** Coalesce rapid WebSocket bursts (e.g., 50 ticks/sec) to VSync or 100-250 ms UI state commits so the main/JS thread never saturates.

---

## 4. Image Decoding, Inline Video Pools & Audio Session Etiquette

### 4.1 Off-Main-Thread Image Downsampling & Placeholders
- **The 48 MB Trap:** Decoding a 12 MP camera photo (`4000 x 3000`) at full resolution allocates `4000 * 3000 * 4 = 48 MB` of raw RGBA RAM — even when displayed in a `60 x 60 pt` avatar! Five un-downsampled avatars blow past low-end Android memory limits.
- **Mandatory Pipeline:** Always decode off-main-thread downsampled directly to `targetWidthPx x targetHeightPx` (`CGImageSourceCreateThumbnailAtIndex` on iOS; Coil/Glide exact `Size` on Android; `expo-image`; Flutter `cacheWidth`/`cacheHeight`).
- **Instant Perceived Load:** Render inline **BlurHash / ThumbHash** (tiny 20-30 byte string in API JSON) inside the reserved aspect-ratio box, then cross-fade (150 ms) to the decoded WebP/AVIF/HEIF bitmap.

### 4.2 Inline Feed Video & Hardware Decoder Pool
- **Hard Decoder Cap:** Mobile SoCs have limited hardware video decoders. Never instantiate an `AVPlayer`/`ExoPlayer` inside every recycled list cell! Maintain a **bounded `VideoPlayerPool` (strictly 1 active playing + 1-2 prepared max)** managed by viewport visibility percentage (>60% visible wins active slot).
- **Silent Autoplay Discipline:** Inline feed videos MUST start **muted** (`isMuted = true`) with an explicit mute toggle, and MUST NOT request exclusive audio focus while muted! Pause and detach surface immediately on scroll-out or app backgrounding.

### 4.3 Audio Focus, Ducking, Headphone Disconnect & Picture-in-Picture (`[Official Platform]`)

| Audio Scenario | iOS (`AVAudioSession`) | Android (`AudioManager` / `AudioFocusRequest`) | Required User Experience |
|---|---|---|---|
| **Subtle UI click / muted autoplay video** | `.ambient` (mixes with others, obeys Silent Switch) | Request NO audio focus | **NEVER pauses or lowers user's Spotify/podcast!** |
| **Short voice note / spoken prompt** | `.playback` + `[.duckOthers]` -> deactivate with `.notifyOthersOnDeactivation` | `AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK` -> `abandonAudioFocusRequest` | Softly ducks background music during voice note, restores volume cleanly when done. |
| **Full music / podcast / unmuted video** | `.playback` (exclusive) + `MPNowPlayingInfoCenter` + `MPRemoteCommandCenter` | `AUDIOFOCUS_GAIN` + `MediaSession` + lock-screen controls | Takes focus cleanly; pauses automatically if another app claims focus. |
| **Headphones unplugged / Bluetooth disconnected** | Listen to `AVAudioSession.routeChangeNotification` (`.oldDeviceUnavailable`) | Register `ACTION_AUDIO_BECOMING_NOISY` broadcast receiver | **Immediately pause playback** so audio never blasts out of phone speakers in public! |
| **User swipes Home during active video** | `AVPictureInPictureController` (opt-in `canStartPictureInPictureAutomaticallyFromInline`) | `enterPictureInPictureMode` via `onUserLeaveHint` / `setAutoEnterEnabled(true)` | Smoothly shrinks active video into OS PiP window without interrupting audio/video. |

---

## 5. Thermal & Low Power Mode Hygiene

- **Adaptive Frame-Rate Step-Down:** Allow VRR/LTPO displays to drop from 120 Hz to 10-60 Hz when idle. Kill continuous background `requestAnimationFrame` loops or infinite shimmers on off-screen views!
- **Blur Layer Budget:** Cap simultaneous live `backdrop-filter` / vibrancy / Liquid Glass regions strictly (never put live blur inside scrolling list cells) to prevent GPU thermal throttling from 120 Hz down to 30 fps.
- **Battery Saver / Thermal Signals:** Observe `ProcessInfo.processInfo.isLowPowerModeEnabled` & `.thermalState` (iOS) and `PowerManager.isPowerSaveMode` & `ThermalStatus` (Android). Under Low Power or Serious thermal state, disable decorative autoplay video/parallax, reduce polling frequency, and cap animation frame rate gracefully.
