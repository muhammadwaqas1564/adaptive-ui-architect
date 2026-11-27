# Android: native Jetpack Compose

Load this for Jetpack Compose (phones, foldables, tablets). Build with Material 3 conventions.

## Tokens

```bash
python scripts/domain_lookup.py emit <industry-id> --format compose > ui/theme/Color.kt
```
This gives `LightColors` / `darkColorScheme` and `Shapes`. Use them in your `MaterialTheme`
(or `MaterialExpressiveTheme`) and read colors only through `MaterialTheme.colorScheme` (K01).

## Theme and dynamic color

```kotlin
@Composable
fun AppTheme(darkTheme: Boolean = isSystemInDarkTheme(), dynamic: Boolean = true, content: @Composable () -> Unit) {
    val context = LocalContext.current
    val colors = when {
        dynamic && Build.VERSION.SDK_INT >= Build.VERSION_CODES.S ->
            if (darkTheme) dynamicDarkColorScheme(context) else dynamicLightColorScheme(context)
        darkTheme -> DarkColors
        else -> LightColors
    }
    MaterialTheme(colorScheme = colors, shapes = AppShapes, typography = AppTypography, content = content)
}
```
Decide deliberately: brand-led products often turn dynamic color off. Utility apps usually keep it on.

## Material 3 Expressive (check the library version)

- Expressive APIs include `MaterialExpressiveTheme`, `MotionScheme.expressive()`, `ButtonGroup`,
  `LoadingIndicator`, `FloatingToolbar`, `SplitButtonLayout`, the flexible top app bars and the
  emphasized type styles.
- **Version gate:** the stable material3 1.4 line exposes almost none of them. They arrived through the
  1.5.0 alphas, and some still need `@OptIn(ExperimentalMaterial3ExpressiveApi::class)`.
- Check the project's `androidx.compose.material3` version (or Compose BOM) before using them. Otherwise
  fall back to the standard M3 components.
- Use expressive motion and shapes for brand surfaces. Keep utility screens on the standard motion scheme.

## Typography

- Every text style comes from `MaterialTheme.typography` (displayLarge ... labelSmall). Never write
  `fontSize = 22.sp` in screens (K02).
- Custom fonts:
  - load them with the downloadable Google Fonts provider (`androidx.compose.ui:ui-text-google-fonts`);
  - or bundle them in `res/font`;
  - then map them into a `Typography(...)` in your theme file.
- Text sizes are in `sp`, so they follow the user's font scale. Test at 200% font scale.

## Adaptive navigation

- Use `NavigationSuiteScaffold` (`androidx.compose.material3.adaptive:adaptive-navigation-suite`). It
  switches between a navigation bar, rail and drawer based on window size. Don't hand-roll
  `if (wide) NavigationRail else NavigationBar` (K08).
- For list-detail and supporting-pane layouts, use `ListDetailPaneScaffold` / `SupportingPaneScaffold`
  from material3-adaptive.
- Make decisions from `currentWindowAdaptiveInfo().windowSizeClass`, never from the device type.

## Edge-to-edge (required on Android 15+ when targeting SDK 35)

```kotlin
override fun onCreate(savedInstanceState: Bundle?) {
    enableEdgeToEdge()
    super.onCreate(savedInstanceState)
    setContent { AppTheme { App() } }
}
```
- `Scaffold` passes `innerPadding`, so apply it.
- For custom layouts, use `Modifier.windowInsetsPadding(WindowInsets.safeDrawing)`, or the
  `systemBarsPadding()` / `imePadding()` helpers.
- Static audit K05 flags activities without `enableEdgeToEdge()`.

## Touch and accessibility

- Touch targets are at least 48dp. `IconButton` already is; for custom clickables use
  `Modifier.minimumInteractiveComponentSize()` (K03).
- Icons inside interactive elements need a `contentDescription` (K04). Purely decorative icons next to
  text use `null`.
- Merge a row's semantics with `Modifier.semantics(mergeDescendants = true) {}`. Use `Role.Button` on
  custom clickables. Express state with `stateDescription`.
- Never convey status by color alone: add an icon and text.

## State

- In the ViewModel, expose `StateFlow<UiState>` and collect it with `collectAsStateWithLifecycle()`
  (K06, K07).
- Model screens as `sealed interface UiState { Loading; Empty; Error(msg); Content(data) }` and render
  every branch.
- Use `rememberSaveable` for UI state that must survive rotation and process death.

## Motion

- Use `animate*AsState`, `AnimatedVisibility`, `AnimatedContent` and `SharedTransitionLayout` for
  continuity.
- Read motion specs from `MaterialTheme.motionScheme` (expressive) or use `spring()` defaults.
- Honour the system's "Remove animations" setting. Compose follows the animator duration scale
  automatically for most APIs, so don't force your own infinite animations.
