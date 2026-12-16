# Mobile Forms, Keyboard Choreography, and Focus Engineering

A desktop form squeezed into a 390 pt viewport feels hostile on mobile: the software keyboard buries the active field, the submit button disappears behind the IME, numeric inputs lack a Done button, and validation screams in red on keystroke 1. Native mobile forms treat the **software keyboard, focus chain, scroll viewport, and safe areas** as one synchronized mechanical system.

---

## 1. Native Text Fields, Semantic Keyboards, and Autofill

| Field Type | Keyboard Type | Autocap / Autocorrect | iOS `UITextContentType` | Android `AutofillHints` / InputType | HTML / WebView `autocomplete` & `inputmode` |
|---|---|---|---|---|---|
| **Full Name** | Default | Words / Off | `.name` | `personName` | `autocomplete="name"` |
| **Email** | Email (`@` & `.` visible) | None / Off | `.emailAddress` | `emailAddress` | `type="email" autocomplete="email" inputmode="email"` |
| **Phone** | Phone Pad | None / Off | `.telephoneNumber` | `phoneNumber` | `type="tel" autocomplete="tel" inputmode="tel"` |
| **Sign-In Password** | Default (secure) | None / Off | `.password` | `password` | `autocomplete="current-password"` |
| **Sign-Up Password** | Default (secure) | None / Off | `.newPassword` | `newPassword` | `autocomplete="new-password"` |
| **SMS / Email OTP** | Number Pad / Ascii | None / Off | `.oneTimeCode` | `smsOtpCode` + SMS User Consent API | `autocomplete="one-time-code" inputmode="numeric"` |
| **Decimal / Money** | Decimal Pad | None / Off | None | `TYPE_NUMBER_FLAG_DECIMAL` | `inputmode="decimal"` |
| **URL** | URL (`.` & `/` visible) | None / Off | `.URL` | `TYPE_TEXT_VARIATION_URI` | `type="url" inputmode="url"` |
| **Postal / ZIP** | Locale-aware! | Characters / Off | `.postalCode` | `postalCode` | `autocomplete="postal-code"` |
| **Search** | Default + `Search` key | Sentences / On | None | `IME_ACTION_SEARCH` | `type="search" enterkeyhint="search"` |

**Password Manager & Passkey Rule:** Never break autofill with custom non-native text canvases or `readOnly` hacks. Configure Associated Domains (`apple-app-site-association`) and Digital Asset Links (`assetlinks.json`), and support Passkeys (`ASAuthorizationPlatformPublicKeyCredentialProvider` / Android Credential Manager).

---

## 2. Focus Choreography: `Next -> Next -> Submit` & Input Accessories

1. Every non-final single-line field uses **`Next`** return key (`submitLabel(.next)` / `ImeAction.Next` / `returnKeyType="next"` / `enterkeyhint="next"`).
2. Pressing `Next` moves focus to the next **editable, enabled, visible** field (skipping disabled/hidden fields) and scrolls it into the upper-middle safe zone above the IME.
3. The final field uses a **task-specific action label** (`Sign In`, `Save`, `Send`, `Done`) and triggers validation/submit.
4. **iOS Numeric Accessory Bar (CRITICAL):** `.numberPad`, `.decimalPad`, and `.phonePad` on iOS have **no Return or Done key**. Always attach a 44 pt `ToolbarItemGroup(placement: .keyboard)` / `inputAccessoryView` offering `Prev (^) / Next (v) / Done`.
5. **Focus Restoration:** When opening a modal picker from a form row, remember the trigger field ID and restore focus to the next field (on select) or trigger field (on cancel).

---

## 3. Non-Punitive Validation, First-Error Focus & Scroll-to-Error

1. **Reward Early, Punish Late:** Never display a red error on the first typed character. Validate untouched fields **on blur** or **on submit**. Once invalid, switch that field to **live re-validation per keystroke** so the error clears the exact millisecond the user fixes it.
2. **Submit-Time Failure Sequence:**
   - Collect ordered field errors matching visual layout order.
   - Fire one error haptic (`UINotificationFeedbackGenerator(.error)` / Android `REJECT`).
   - Auto-expand any collapsed accordion containing the first error!
   - Smoothly scroll so **both the first invalid field and its inline error text** sit clearly above the keyboard (~24 pt clearance).
   - Move keyboard + screen-reader focus to that field and announce `"Email is invalid. 2 fields need attention."`
3. **Inline vs. Banner Errors:** Place field errors directly below each field (`supportingText` / `aria-describedby`) with clear remediation text. Reserve top banners for form-wide/server errors.

---

## 4. Frame-Locked Keyboard Avoidance & Container Matrix

- **Avoid Double Bottom Padding:** Subtract bottom home-indicator / navigation bar height when the keyboard rises (`WindowInsets.ime.union(WindowInsets.navigationBars)`) so zero 34 pt dead gap floats between keyboard and sticky CTA.
- **Interactive Dismiss:** Enable `keyboardDismissMode = .interactive` / `.scrollDismissesKeyboard(.interactively)` / Compose `Modifier.imeNestedScroll()` on chats and long forms. Never dismiss the keyboard when tapping a password visibility toggle!
- **Multiline Auto-Grow & Dynamic Forms:** Start multiline inputs at 2-4 lines, auto-grow up to ~5-6 lines (~35% remaining height), then scroll internally. Recompute focus chain dynamically when conditional fields appear; preserve user-entered drafts locally across app switches and process death.

| Container | Required Keyboard Choreography |
|---|---|
| **Full-Screen Form** | Scrollable body with `imePadding` + keyboard-docked footer bar (`safeAreaInset(edge: .bottom)` / `KeyboardStickyView`) rising 1:1 with IME. |
| **Modal Bottom Sheet** | Auto-expand `.medium -> .large` on input focus; scrollable inner form with `imePadding` (zero double bottom gap); sticky Submit CTA above IME; arm Dirty-Form Guard; Android Back closes IME FIRST, then prompts Discard on 2nd Back. |
| **Drawer** | Never put multi-field forms inside compact phone modal drawers (use Bottom Sheet or Full Screen). On tablet side panels (`sw600dp+`), apply local `imePadding` inside panel scroll container. |
| **Alert Dialog** | Max 1 short input field only; let OS pan/re-center dialog above IME. Upgrade 2+ fields immediately to Bottom Sheet or Full Screen. |

---

## 5. Concrete Polyglot Form & Keyboard Implementations

#### A. SwiftUI (`@FocusState` Chain + iOS Numeric Accessory Toolbar + Scroll-to-First-Error)
```swift
enum ProfileField: Hashable { case email, phone, bio }

struct ProfileFormView: View {
    @State private var email = ""
    @State private var phone = ""
    @State private var bio = ""
    @State private var errors: [ProfileField: String] = [:]
    @FocusState private var focused: ProfileField?

    var body: some View {
        ScrollViewReader { proxy in
            ScrollView {
                VStack(spacing: 16) {
                    TextField("Email", text: $email)
                        .keyboardType(.emailAddress).textContentType(.emailAddress).textInputAutocapitalization(.never)
                        .submitLabel(.next).focused($focused, equals: .email).id(ProfileField.email)
                        .onSubmit { focused = .phone }
                    if let err = errors[.email] { Text(err).foregroundStyle(.red).font(.footnote) }

                    TextField("Phone", text: $phone)
                        .keyboardType(.phonePad).textContentType(.telephoneNumber)
                        .focused($focused, equals: .phone).id(ProfileField.phone)

                    TextField("Bio", text: $bio, axis: .vertical).lineLimit(3...6)
                        .focused($focused, equals: .bio).id(ProfileField.bio)
                }.padding()
            }
            .scrollDismissesKeyboard(.interactively)
            .safeAreaInset(edge: .bottom) {
                Button("Save") { validateAndSubmit(proxy: proxy) }
                    .buttonStyle(.borderedProminent).padding()
            }
            .toolbar {
                ToolbarItemGroup(placement: .keyboard) { // Essential for iOS .phonePad!
                    Button("Prev") { if focused == .phone { focused = .email } else if focused == .bio { focused = .phone } }
                    Button("Next") { if focused == .email { focused = .phone } else if focused == .phone { focused = .bio } }
                    Spacer()
                    Button("Done") { focused = nil }
                }
            }
        }
    }

    private func validateAndSubmit(proxy: ScrollViewProxy) {
        errors = email.contains("@") ? [:] : [.email: "Enter a valid email address"]
        if let first = [ProfileField.email, .phone, .bio].first(where: { errors[$0] != nil }) {
            UINotificationFeedbackGenerator().notificationOccurred(.error)
            withAnimation { proxy.scrollTo(first, anchor: .center) }
            focused = first
        }
    }
}
```

#### B. Kotlin / Jetpack Compose (`imePadding` + `FocusDirection` + `BringIntoViewRequester`)
```kotlin
val focusManager = LocalFocusManager.current
val emailBringIntoView = remember { BringIntoViewRequester() }
val scope = rememberCoroutineScope()

Column(
    modifier = Modifier
        .fillMaxSize()
        .verticalScroll(rememberScrollState())
        .imePadding() // Frame-locked 1:1 IME avoidance
        .padding(16.dp)
) {
    OutlinedTextField(
        value = email,
        onValueChange = { email = it; if (emailError != null) validateEmail() },
        isError = emailError != null,
        supportingText = { emailError?.let { Text(it) } },
        singleLine = true,
        modifier = Modifier.fillMaxWidth().bringIntoViewRequester(emailBringIntoView),
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email, imeAction = ImeAction.Next),
        keyboardActions = KeyboardActions(onNext = { focusManager.moveFocus(FocusDirection.Down) })
    )
    OutlinedTextField(
        value = password,
        onValueChange = { password = it },
        singleLine = true,
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password, imeAction = ImeAction.Done),
        keyboardActions = KeyboardActions(onDone = {
            if (!validateAll()) {
                haptic.performHapticFeedback(HapticFeedbackType.LongPress)
                scope.launch { emailBringIntoView.bringIntoView() }
            } else { focusManager.clearFocus(); submit() }
        })
    )
}
```

#### C. React Native (`react-native-keyboard-controller` + Ref Focus Chain)
```tsx
import { KeyboardAwareScrollView, KeyboardStickyView } from "react-native-keyboard-controller";

// Frame-locked UI-thread keyboard avoidance + sticky CTA above keyboard on BOTH iOS & Android
<View style={{ flex: 1 }}>
  <KeyboardAwareScrollView bottomOffset={80} keyboardDismissMode="interactive">
    <TextInput
      ref={emailRef}
      keyboardType="email-address"
      autoCapitalize="none"
      textContentType="emailAddress"
      autoComplete="email"
      returnKeyType="next"
      blurOnSubmit={false}
      onSubmitEditing={() => passwordRef.current?.focus()}
    />
    <TextInput
      ref={passwordRef}
      secureTextEntry
      textContentType="password"
      autoComplete="password"
      returnKeyType="done"
      onSubmitEditing={handleSubmit}
    />
  </KeyboardAwareScrollView>
  <KeyboardStickyView offset={{ closed: 0, opened: 0 }}>
    <PrimarySubmitFooter onPress={handleSubmit} />
  </KeyboardStickyView>
</View>
```

#### D. Capacitor / Mobile Web (`visualViewport` Sticky Footer Tracking)
```ts
export function bindVisualViewportKeyboardOffset(footerEl: HTMLElement) {
  const vv = window.visualViewport;
  if (!vv) return () => {};
  const update = () => {
    const kbHeight = Math.max(0, window.innerHeight - vv.height - vv.offsetTop);
    footerEl.style.transform = `translate3d(0, ${-kbHeight}px, 0)`;
  };
  vv.addEventListener("resize", update);
  vv.addEventListener("scroll", update);
  return () => { vv.removeEventListener("resize", update); vv.removeEventListener("scroll", update); };
}
```

---

## 6. Authoritative Sources

- Apple HIG Text Fields & Keyboards: https://developer.apple.com/design/human-interface-guidelines/text-fields
- Apple UIKit `UIKeyboardLayoutGuide`: https://developer.apple.com/documentation/uikit/uiview/keyboardlayoutguide
- Android Compose Handling Keyboard Insets (`imePadding` / `imeNestedScroll`): https://developer.android.com/develop/ui/compose/system/insets
- Android Credential Manager & Autofill: https://developer.android.com/identity/sign-in/credential-manager
- React Native Keyboard Controller: https://kirillzyusko.github.io/react-native-keyboard-controller/docs/recipes/architecture
- Capacitor Keyboard Plugin API: https://capacitorjs.com/docs/apis/keyboard
