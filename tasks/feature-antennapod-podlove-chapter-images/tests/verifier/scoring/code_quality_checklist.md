# AGENTS.md: Global Android Development & Code Review Standards

This document defines the universal architectural patterns, coding standards, and performance guidelines for Android development. AI agents must adhere to these rules to ensure code is maintainable, performant, and follows modern Android best practices.

---

## 1. Architecture & Data Flow

### Strict Layering & Separation of Concerns

- **Rule**: Maintain a hard boundary between the UI layer and the Logic/Data layer.
- **Instruction**:
  - **ViewModels** must never reference `android.content.Intent`, `Activity`, or `Context` (except for `ApplicationContext` via `AndroidViewModel` if strictly necessary).
  - **Navigation** and Activity-specific logic (e.g., starting activities, permission requests) must be handled in the UI layer (Fragment/Composable) or a dedicated Navigator.
  - **UI Logic**: The UI should be "dumb." Move decision-making, complex calculations, and data transformations into the ViewModel. The UI should only observe state and emit events.
- **Rationale**: Prevents memory leaks, ensures ViewModels are unit-testable, and avoids crashes during configuration changes.

### Module & API Integrity

- **Rule**: Depend on abstractions, not implementations.
- **Instruction**: Feature modules should depend on `:api` or interface modules rather than direct `:impl` modules.
- **Rationale**: Reduces build times and prevents circular dependencies.

---

## 2. Jetpack Compose Best Practices

### Modifier Ownership

- **Rule**: Every public Composable should accept a `modifier: Modifier = Modifier` as its first optional parameter.
- **Instruction**: Apply this `modifier` **only** to the root component of the Composable. Internal layout details (padding, alignment) should be handled via internal modifiers or `Spacer` components.
- **Rationale**: Gives the caller control over the layout without leaking internal implementation details.

### State & Performance Optimization

- **Rule**: Minimize recomposition and UI flicker.
- **Instruction**:
  - **Async Loading**: Never perform URI-to-Bitmap conversion or heavy I/O inside a Composable. Handle this in the ViewModel and expose a `Bitmap` or `State` object.
  - **Derived State**: Use `derivedStateOf` when a state changes more frequently than the UI needs to update (e.g., scroll positions).
  - **Stability**: Use `rememberUpdatedState` for callbacks in `LaunchedEffect` to avoid capturing stale variables.
  - **Flows**: Use `collectAsStateWithLifecycle()` to observe flows in a lifecycle-aware manner.

### Framework Access

- **Rule**: Use idiomatic Compose ways to access Android components.
- **Instruction**: Use `LocalActivity.current` (if available) or safe context unwrapping to access the host Activity. Avoid direct casting of `LocalContext.current`.

---

## 3. Kotlin Idioms & API Design

### Defensive Programming & Null Safety

- **Rule**: Prioritize null safety and avoid runtime crashes.
- **Instruction**:
  - **Never** use the not-null assertion operator `!!`. Use safe calls (`?.`), Elvis operator (`?:`), or `requireNotNull()`.
  - **String Handling**: Use `isNotBlank()` instead of `isNotEmpty()` for user input or network data.
- **Rationale**: Minimizes `NullPointerExceptions` and handles "dirty" data gracefully.

### Function Signatures & Naming

- **Rule**: Use descriptive, professional, and self-documenting identifiers.
- **Instruction**:
  - Place mandatory parameters _before_ optional parameters (those with default values).
  - **Avoid Boolean Traps**: Instead of `fun update(true)`, use named arguments `update(isVisible = true)` or descriptive enums.
  - **Inclusive Naming**: Use "sample," "placeholder," or "example" instead of "dummy."

### Functional Optimization

- **Rule**: Use Kotlin's functional features to reduce boilerplate.
- **Instruction**:
  - Use `fun interface` (SAM) for single-method listeners.
  - Use `.fold()`, `.getOrNull()`, or `.map()` for `Result` types instead of manual `if/else`.
  - Use `Sequences` (`asSequence()`) when chaining more than three operations on large collections to reduce GC pressure.

---

## 4. Concurrency & Threading (Coroutines)

### Main-Thread Safety

- **Rule**: Never block the Main thread with I/O or heavy computation.
- **Instruction**: Explicitly wrap `ContentResolver` queries, File I/O, and complex Bitmap processing in `withContext(Dispatchers.IO)`.
- **Rationale**: Prevents Application Not Responding (ANR) errors.

### Structured Concurrency

- **Rule**: Manage the lifecycle of asynchronous tasks strictly.
- **Instruction**:
  - **Cancellation**: Never "swallow" `CancellationException`. If catching `Throwable`, rethrow `CancellationException`.
  - **Job Management**: Cancel existing jobs (e.g., `searchJob?.cancel()`) before starting a new one for the same operation.
  - **Timeouts**: Wrap indefinite suspensions (e.g., `flow.first()`) in `withTimeoutOrNull`.
  - **Monotonic Time**: Use `SystemClock.elapsedRealtime()` for measuring durations; never use `System.currentTimeMillis()` for intervals as it is affected by clock drift.

---

## 5. Resources & Internationalization (i18n)

### String Formatting

- **Rule**: Ensure strings are localization-ready.
- **Instruction**:
  - Always use positional placeholders (e.g., `%1$s`, `%2$d`) to allow translators to reorder words.
  - **Plurals**: Every `<plurals>` entry must include the `%d` formatting argument.
- **Rationale**: Supports languages with complex grammar and pluralization rules.

---

## 6. Data Persistence & Security

### Atomic Operations & Integrity

- **Rule**: Ensure data consistency during persistence.
- **Instruction**: Persist critical metadata (e.g., auth tokens, file paths) _before_ emitting a success signal to the UI.
- **Privacy**: Never log User-Generated Content (UGC) or Personally Identifiable Information (PII). Log only technical metadata (IDs, error codes).

---

## 7. Build System & Testing

### Gradle Optimization

- **Rule**: Use lazy configuration to improve build speeds.
- **Instruction**: Use `tasks.register()` and `configurations.register()` instead of `create()`. Centralize SDK versions and dependency constants in a single source of truth (e.g., Version Catalog).

### Testing Strategy

- **Rule**: Prioritize reliability and coverage.
- **Instruction**:
  - Test the "Real" implementation of logic (processors, encoders) rather than over-mocking.
  - Avoid using reflection to modify private state for tests; use `@VisibleForTesting`.
  - Ensure every logic branch in a ViewModel or Repository has a corresponding unit test.

---

## AI Agent Checklist for Code Review

1.  **Architecture**: Is there any `android.content.Intent` or `Activity` reference in the ViewModel?
2.  **Safety**: Are there any `!!` operators?
3.  **Performance**: Is heavy I/O or Bitmap processing happening on the Main thread or inside a Composable?
4.  **Compose**: Does the Composable accept a `Modifier` as the first optional parameter and apply it to the root?
5.  **Coroutines**: Is `CancellationException` being caught and not rethrown?
6.  **Resources**: Are string placeholders positional (e.g., `%1$s`)?
7.  **Naming**: Are there "Boolean traps" in function calls?
