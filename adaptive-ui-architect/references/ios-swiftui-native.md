# iOS: native SwiftUI

Load this for SwiftUI (iPhone and iPad). Build with platform conventions; don't port web layouts.

## Tokens

```bash
python scripts/domain_lookup.py emit <industry-id> --format swiftui > Theme.swift
```
This gives adaptive light/dark colors, a `Theme` enum, radius constants and an animation. Prefer
the asset catalog for colors in production apps; keep the hex values in one place either way.

## Typography: Dynamic Type always

- Use text styles: `.font(.body)`, `.font(.title2.weight(.semibold))`. Never `.system(size:)`
  (static_audit I01).
- For a custom brand font: `Font.custom("Fraunces", size: 34, relativeTo: .largeTitle)` scales with the
  user's setting.
- For a serif or rounded look without shipping fonts: `.system(.largeTitle, design: .serif)` (New York)
  or `.rounded`.
- Test at the largest accessibility size. Layouts must reflow (`ViewThatFits`, `AnyLayout`), not truncate.

## Navigation

- `NavigationStack` with value-based `navigationDestination(for:)`. `NavigationView` is deprecated (I02).
- On iPad, use `NavigationSplitView` for list-detail apps.
- `TabView` for 3-5 top-level sections. Use the iOS 18+ `Tab` API where available.
- Use system toolbars and `.searchable` instead of custom bars: they get Liquid Glass and accessibility
  for free.

## State: the Observation framework (iOS 17+)

```swift
@Observable final class InvoiceStore {
    var invoices: [Invoice] = []
    var isLoading = false
    var error: String?
}
struct InvoicesView: View {
    @State private var store = InvoiceStore()
    var body: some View { /* ... */ }
}
```
- Replace `ObservableObject` / `@Published` / `@StateObject` with `@Observable` and `@State` (I03).
- Pass models down with `@Environment(InvoiceStore.self)` or as plain properties. Use `@Bindable`
  for bindings.

## Liquid Glass (iOS 26)

- System bars, toolbars, tab bars and sheets adopt Liquid Glass automatically when built with the
  iOS 26 SDK. Remove custom backgrounds from them so the material shows.
- For custom floating controls: `.glassEffect()` (a regular capsule by default),
  `.glassEffect(.regular.tint(.accentColor).interactive(), in: .rect(cornerRadius: 16))`.
- Group neighbouring glass elements in `GlassEffectContainer(spacing:)` so they blend and morph.
  Use `glassEffectID(_:in:)` for morphing transitions.
- Buttons: `.buttonStyle(.glass)` for secondary actions, `.buttonStyle(.glassProminent)` for the
  primary one.
- Glass is for the navigation and control layer, never for content backgrounds.
- Always gate it, unless the deployment target is already iOS 26 (static_audit I08):
  ```swift
  if #available(iOS 26, *) {
      controls.glassEffect(.regular, in: .capsule)
  } else {
      controls.background(.ultraThinMaterial, in: .capsule)
  }
  ```
- Test with Reduce Transparency and Increase Contrast turned on.

## Touch and accessibility

- Tap targets are at least 44x44pt. Pad small icons with `.frame(minWidth: 44, minHeight: 44)` and
  `.contentShape(.rect)` (I04).
- Icon-only buttons need a name: `Label("Reply", systemImage: "arrowshape.turn.up.left")` with
  `.labelStyle(.iconOnly)`, or `.accessibilityLabel("Reply")` (I05).
- Use `Button` for actions, not `.onTapGesture` (I06). Buttons get focus, VoiceOver and keyboard support.
- Group related elements with `.accessibilityElement(children: .combine)` and add
  `.accessibilityHint` sparingly.
- Never convey status by color alone. Pair it with an SF Symbol and text.

## Motion

- Use springs: `.snappy` for controls, `.smooth` for layout changes, `.bouncy` sparingly.
- Respect Reduce Motion (I09):
  ```swift
  @Environment(\.accessibilityReduceMotion) private var reduceMotion
  .animation(reduceMotion ? nil : .smooth, value: isExpanded)
  ```
- Use `.contentTransition(.numericText())` for changing numbers, and `matchedGeometryEffect` or
  `navigationTransition(.zoom(...))` for continuity.

## States

- Loading: `ProgressView()` or `.redacted(reason: .placeholder)` skeletons.
- Empty: `ContentUnavailableView("No invoices", systemImage: "doc", description: Text("..."))`.
- Error: `ContentUnavailableView` with a retry `Button`.
- Use `.refreshable` for pull to refresh and `.task` for loading, so it is cancelled automatically.

## Colors

- Prefer semantic colors (`.primary`, `.secondary`, `Color(.systemBackground)`) plus your accent.
- Use `.foregroundStyle` (`.foregroundColor` is deprecated, I10) with hierarchical styles
  (`.secondary`, `.tertiary`).
- No `Color(red:green:blue:)` sprinkled through views (I07). Put colors in the theme or the asset catalog.
