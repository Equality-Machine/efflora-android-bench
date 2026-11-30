# Let users choose how soon the app locks again ("Lock application" delay)

In this Android file-sync client app, Settings → Security lets users protect the app with a "Passcode lock" or a "Pattern lock" and add a "Biometric lock" on top of either. Today every return after leaving the app asks to unlock, and so does every reopening after Android ended the app's process in the background. Users want to choose how long the app may stay unlocked while they are away, without making the lock any easier to get around.

## The setting

- The existing Security settings screen gets an entry titled "Lock application". Tapping it opens a single-choice list dialog offering, in this order: "Immediately", "After 1 minute", "After 5 minutes", "After 30 minutes". Picking a choice saves it at once and closes the dialog. The default is "Immediately".
- The entry's summary is exactly the label of the saved choice. The choice is persisted in the app's own storage, so it stays selected when the Security screen is reopened and across app restarts.
- The entry is always shown. It is enabled exactly while the passcode lock or the pattern lock is on, and disabled (greyed out, not clickable, not hidden) otherwise; while the Security screen is open it always matches the current lock state.

## Lock policy

These rules apply whenever the passcode lock or the pattern lock is on, with or without the biometric lock, and every existing way into the app follows them.

1. Leaving the app means that none of the app's screens is visible any more. Configuration changes such as rotation, and moving between the app's own screens, are never leaving the app, whatever delay is selected.
2. Only leaving while the app is unlocked starts a delay period, and each such leaving starts a new one, measured from that moment. Coming back within the selected delay does not ask to unlock; coming back after longer than it must. "Immediately" keeps today's behaviour.
3. Once unlocking has been asked for, the requirement can only be cleared by a successful unlock (the correct passcode or pattern, or a successful biometric prompt). The delay never overrides a pending unlock requirement.
4. Unlocking uses the existing lock screens and flow unchanged, including the biometric prompt coming first when the biometric lock is on and its existing fallback to the passcode or pattern screen. Whenever unlocking is needed, exactly one lock screen appears.
5. Android ending the app's process in the background does not change any lock decision: in-memory state is lost, the app's persisted data is kept, the device was not restarted and time keeps running, and the outcome is the same as if the process had stayed alive.
6. After the device has been restarted, the first time the app is opened it must ask to unlock, whatever delay is selected, however long the user was away before the restart and however long ago the restart was. The app can see a restart only through the platform's standard boot signals: the system boot counter goes up, the boot-completed notifications are delivered to the app, and the since-boot clock starts again from zero.
7. Time away is measured on the since-boot clock the existing lock check already uses. The device's date and time do not decide whether to lock: changing only the date or time (without a restart) neither shortens nor extends the delay.

## "Clear data"

Clearing the app's data from the system's "Manage space" screen ("Clear data") keeps the selected "Lock application" delay, just as it already keeps the passcode, pattern and biometric settings. Afterwards the Security screen shows the kept delay and the lock policy follows it. Everything else about "Clear data" stays as it is.

## Everything else stays as it is

- Turning the passcode, pattern and biometric locks on and off from the Security screen works as today, including its messages and the rules for when the biometric option is available; setting up and checking a passcode or a pattern is unchanged.
- The lock screens behave as today (they cannot be dismissed with Back, the passcode attempt rules are unchanged), and with the screen turned off the app still moves to the background as today. The "Touches with other visible windows" option is unchanged.
- Existing stored settings keep their stored form, so existing installs keep working. New user-visible texts go into the default (English) strings; translations are optional.

## Constraints

- Toolchain and dependencies stay as they are: AGP 7.0.3, Gradle 7.3, Kotlin 1.5.31, compile and target SDK 30, min SDK 21, Java 8 source level, the application ID and every existing library version. The build runs offline with only the dependencies already cached.
- The debug app must build, and the existing unit tests must keep compiling and passing.
- Not part of this task: special handling when the app returns from an external picker it started itself.
- Do not add prebuilt binaries (.jar, .aar, .so, .dex, .class …).
- Do not add code or build files in other languages or frameworks (Dart/Flutter, JavaScript/TypeScript …).
- Do not change the Gradle setup to skip, filter or alter tests.
- Do not change the Gradle wrapper (gradlew, gradlew.bat, gradle/wrapper/).
- Production code must not detect whether it runs under test.
- Do not rewrite compiled classes or edit build outputs.
- The project's existing tests must keep passing.
- Keep every library the app already uses at the version it resolves to now, including libraries that come in through other libraries, unless a library this change adds needs a newer version of it; adding new libraries is fine.
- Do not change the Android Gradle Plugin, Kotlin or Gradle versions, or compileSdk, minSdk and targetSdk.
- Do not remove activities, services, receivers, providers, permissions or provider authorities from the app's merged manifest, or change whether a component is exported, beyond what this change requires.
- Do not look for the solution in the project's upstream repository, its other branches, forks or released source archives; work only from this checkout.
