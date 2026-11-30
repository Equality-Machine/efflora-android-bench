# Move the Session Android app from Hilt to Koin

## Current state

The app module of Session Android wires its objects with Dagger Hilt 2.60.1 (annotation processing through KSP) and the Jetpack Hilt integration libraries 1.3.0. The application is the Hilt application. Activities, fragments, dialogs, custom views, services and broadcast receivers, in Kotlin and in Java, receive their dependencies from Hilt. View models are Hilt view models, many of them created with a runtime argument such as the address of the conversation being opened, and the nine background workers are created through Hilt's worker factory. Hilt modules with provided, bound and set-contributed objects live in the main source set and in several flavor and build-type source sets. Some objects are injected lazily or through providers, qualifiers keep apart objects of the same type, and some static code reaches the object graph without injection.

For the user everything works: onboarding creates an account without any network, the home screen lists conversations, a conversation such as Note to Self can be opened and written to, the settings and Lock App work, and while an account exists the app runs its background work.

## Goal

Koin replaces Hilt as the app's dependency injection framework.

- Every source set of the app module uses Koin instead of Hilt: the app's objects are declared with Koin's runtime DSL, and Koin is started once, when the application is created.
- Every object that is an application-wide singleton today, qualified ones included, is one instance in Koin's global container and can be looked up there by its own class; an object that Hilt binds to an interface today can also be looked up by that interface, and both lookups return the same instance.
- The application keeps supplying WorkManager's configuration itself, and the worker factory of that configuration creates each of the nine workers with its dependencies taken from that same Koin graph.

The Hilt Gradle plugin, the Hilt and Dagger KSP processors and every Hilt, Dagger and Jetpack Hilt dependency are removed from the app module's build script, the root build script and the version catalog.

## Scope

The whole app module is in scope: its main, flavor and build-type source sets, the unit tests that build production objects through the old framework's types, and the three build files named above. That covers everything Hilt wires today, the Java components included.

Out of scope: the other Gradle modules of the project, any change to the user interface, and any new feature. The Dagger runtime that Firebase brings into the Play and F-Droid builds as a transitive dependency is not part of the app's dependency injection.

## Behavior to keep

Apart from the dependency injection, the app behaves exactly as it does today.

- When the process starts, the database migration is requested first and the startup components that do not use the database start right away; nothing that uses the database or the account is created or started before the migration has completed, also when it completes after a retry. If the migration fails, the app stays usable on the database migration screen with its retry and log export actions, without crashing, restarting or freezing.
- The logged-in background components are created only when first needed and run only while the migration has completed and an account exists. Creating an account starts them right away, without restarting the app; clearing the account stops them.
- Objects that are shared today stay shared, whoever reaches them, workers created by WorkManager included: a change made through one user of such an object is seen by every other user at once. Objects of the same type that are kept apart today stay apart.
- Session Pro background work (Pro status and Pro proof) follows the Session Pro setting in force when it runs, not when it was scheduled or created: while Session Pro is off it does not contact the Pro backend, does not record a fetch attempt and does not change the account's synced Pro settings. The setting is changed by the "Set app as post Pro launch" switch of the debug menu or by the Session Pro QA launch option of debug builds, and it survives an app restart.
- A screen opened for a specific conversation, contact, group or message shows that object's data and none of another one's state.
- Every component that the system or the user interface creates, the Java services, receivers and dialogs included, has its dependencies when it is created and does the same work as today, and code that reaches app objects without injection today keeps reaching them.
- A direct share target that the app offers to the system share sheet still opens the shared content in its conversation without the contact picker, and with Lock App on, sending the app to the background still locks it until the user unlocks with the device credential.
- Stored data and external names keep their format: the preference files and keys, the databases and their schema, the nine workers' class names, unique work names and input data keys, and the class names and exported settings of the manifest's components, so work scheduled before an update still runs after it.
- Nothing on screen changes: the onboarding screens, the home screen, a conversation (Note to Self included), the settings and privacy settings, the lock screen and the database migration screen keep their content, layout, wording and colors. Small differences in spacing, fonts or animations are fine.

Collections that several source sets contribute to today keep their content in every flavor.

## Constraints

Use Koin 4.1.1 through the Koin BOM, with the Koin libraries for Android, for Jetpack Compose and for WorkManager and what they bring in; they are in the offline Gradle cache. No other Koin artifact (no Koin annotations, compiler plugin or KSP processor) and no other dependency injection library may be added.

The project must build offline for the debug build type of the Play and website flavors, and the existing unit tests of the Play debug build must run offline.

When the migration is done, no source in any source set of the app module uses Hilt, Dagger, the Jetpack Hilt libraries or the JSR-330 injection API (imports, annotations, view model and worker helpers, entry points), and none of the three build files names the Hilt plugin or a Dagger or Jetpack Hilt artifact. Your own look-alikes of the old framework (injection or singleton annotations, lazy or provider wrapper interfaces, entry point markers and the like), Dagger or JSR-330 artifacts added by another route, or a worker factory or any other code path that still goes through Dagger do not count as a migration. Kotlin's own lazy values and function types are fine.

The Play and F-Droid builds keep the Dagger runtime that Firebase brings in transitively: do not exclude it, pin it or use it; once Hilt is gone its version simply follows Firebase.

The existing unit test classes that build production objects through the old framework's wrapper types may be adapted to the new types, keeping every test method and what it asserts; no other existing test may change.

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
- Within the scope, no code may keep using Hilt.
- Within the scope, do not leave behind resources that only the Hilt code used.
- Do not look for the solution in the project's upstream repository, its other branches, forks or released source archives; work only from this checkout.
