# Move the Home Assistant apps from Jackson to kotlinx.serialization

`/workspace/testbed` is the Home Assistant companion for Android (a single commit, no history): the phone app `:app` (flavors `full` and `minimal`), the Wear OS app `:wear`, the Android Automotive app `:automotive` (built from the phone app's sources) and the shared module `:common`. All of them turn JSON into Kotlin objects and back with Jackson (jackson-module-kotlin and Retrofit's Jackson converter): the REST calls to Home Assistant, the websocket API, JSON the apps keep in their database, and the settings the phone and the watch send each other. Jackson is stuck on 2.13 because later releases need Android 8.0, while the apps still support Android 5.0, so the library can no longer be updated.

Replace Jackson with kotlinx.serialization.

## Scope

- Everything that goes through Jackson today goes through kotlinx.serialization instead, and Retrofit uses its kotlinx.serialization converter. Jackson is no longer a dependency of any module, and no code uses it.
- Existing uses of Android's built-in `org.json` may stay; don't move any other JSON handling to `org.json` or to another JSON library.
- Keep the names of the repositories, services, DAOs and Room type converters and of their functions, and of `Entity` with its properties and the helper functions defined for it, and of the sensor and widget models and their properties, so the rest of the code keeps calling the same things. Parameter, return and property types may change where kotlinx.serialization needs it.
- Existing unit tests keep passing: update the ones that use Jackson or a type you change instead of deleting them. The instrumented `JacksonDummyTest` only exercises Jackson and may be removed.

## Nothing changes for users or their servers

- Home Assistant receives the same requests: the same JSON keys and values, including which keys are left out when empty and which are sent as `null`. That covers device registration and its updates, every webhook call (location, sensors, events, actions, tag scans, templates, zones, config), the push rate-limit check, the login data handed to the web frontend, and every websocket message.
- Numbers keep their digits on the way out: a sensor value of `12.34` is still sent as `12.34`.
- Responses and websocket events are read as they are today, from older and newer servers alike. Fields the app doesn't know are ignored, optional fields may be missing, and values keep their meaning: whole numbers stay whole numbers, decimals stay decimals, lists and nested objects stay as they are, template results that come back as numbers or booleans still come out as text, and timestamps keep meaning the same moment (the watch still shows them in the device's time zone).
- Data saved by the current release (widget state, server settings, sensor attributes, button widget actions, notification history) still loads after updating, and the new version saves it in the same format.
- The phone and the watch keep understanding each other's settings (favorites, supported domains, template tiles), also when only one of them has been updated.
- Screens show the same values: notification details still show the notification's data as indented JSON, and sensor details show list attributes as before.

## Constraints

- kotlinx.serialization 1.8.1 (the JSON library and the Kotlin serialization compiler plugin for the project's Kotlin version) and Retrofit's `converter-kotlinx-serialization` 2.11.0 are declared in `gradle/libs.versions.toml`. Grading builds offline from the Gradle cache that is there now. The converter needs Retrofit 2.11.0, so Retrofit moves from 2.9.0 to 2.11.0; apart from that and the versions these libraries pull in themselves, every dependency keeps its current version in each module's runtime classpath.
- Keep the toolchain, SDK levels (minSdk stays 21), application IDs and flavors.
- Dependency locking stays on and the lockfiles stay current: `./gradlew alldependencies --write-locks` leaves them unchanged.
- These keep building: `:common:assembleDebug`, `:app:assembleFullDebug`, `:app:assembleMinimalDebug`, `:wear:assembleDebug`, `:automotive:assembleFullDebug`, `:automotive:assembleMinimalDebug`. These keep passing: `:common:testDebugUnitTest`, `:app:testFullDebugUnitTest`, `:wear:testDebugUnitTest`.
- Don't meet any of this by editing build outputs or post-processing bytecode.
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
- Within the scope, no code may keep using Jackson.
- Within the scope, do not leave behind resources that only the Jackson code used.
- Do not look for the solution in the project's upstream repository, its other branches, forks or released source archives; work only from this checkout.
