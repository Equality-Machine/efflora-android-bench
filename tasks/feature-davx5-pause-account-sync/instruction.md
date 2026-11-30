# Pause and resume synchronization per account

## Current state

DAVx5 synchronizes every account on its own (in the intervals set in the account settings, on local changes to its calendars, tasks and contacts, on WebDAV-Push messages, and when the system's sync framework or another app asks for it) and whenever the user asks for it from one of several places in the app. The only way to stop an account from synchronizing is to set every interval to "Only manually", which loses the configured intervals and still leaves push messages, other apps and every manual request synchronizing the account.

DAVx5 has two kinds of accounts. By default an account is stored as an Android account. With the experimental setting "New account system" turned on, new accounts are stored in the app's database ("app accounts"); the Android account of an app account is created, or renamed after the app account was renamed, when the account synchronizes. Each address book of an account is represented in the system by an address book account of its own that belongs to the account.

The account list shows one card per account with its name and a sync progress bar. The account screen shows the account name, the CalDAV and CardDAV tabs, the "Synchronize now" button and an options menu with "Rename account" and "Delete account".

## Goal

Let the user pause synchronization of a single account and resume it later. A paused account exchanges no data with its server, whatever asks for a synchronization, until the user resumes it.

### The paused state

- The options menu of the account screen offers "Pause synchronization" for an account that is not paused and "Resume synchronization" for a paused account. Choosing the item takes effect at once, without a confirmation step.
- The paused state belongs to that one account, for both kinds of accounts, and never affects another account. It is persistent and only resuming ends it: it survives closing the app, the app process being killed, a device restart and renaming the account.
- While an account is paused, its card in the account list shows the text "Synchronization paused" below the account name, and its account screen shows the same text without scrolling, on every tab. Both places reflect the current state as soon as it changes, including on screens that are already open. Accounts that are not paused do not show this text.

### While an account is paused

- Nothing queues or starts a synchronization of the account, neither an automatic trigger nor anything the user does; a request addressed to one of its address book accounts is a request for the account. An ignored request shows no notification about a synchronization.
- Everything else the user does with a paused account (editing its collections and settings, renaming it) works as usual, only without synchronizing.
- The account has no automatic synchronization: no periodic synchronization for any data type, and in the system's account settings automatic sync is off for the account's entries and for those of each of its address book accounts.
- Pausing cancels the account's queued synchronizations and stops one that is running at that moment.
- A synchronization of the account that still gets to run does not contact the server and makes none of the changes a synchronization would make: no change to local calendars, tasks or contacts, and no creating or renaming of the Android account of an app account. It ends quietly and is not reported as a synchronization error.
- Pausing does not change the account's sync settings. Sync settings changed while the account is paused (sync intervals, WiFi only, the tasks app) are saved and shown as usual, but nothing except resuming turns synchronization of the account back on.

### Resuming

- From the moment it is resumed, the account behaves like an account that was never paused, with its sync settings as they are at that moment, and resuming requests a synchronization of the account right away, as "Synchronize now" does.

## Scope

The account screen, the account list and the account settings, and every way an account is synchronized today, automatic or requested by the user, for both kinds of accounts.

Not in scope: "Refresh list" on the account screen (refreshing the list of collections) may keep working while an account is paused, or not. There is no global pause for all accounts, no pausing of single collections and no automatic resume.

## Behavior to keep

- Accounts that are not paused keep behaving exactly as today: how and when they synchronize through every entry point, how their sync settings drive automatic synchronization, the progress shown on their card, and what renaming does to them and to their settings.
- Apart from the new menu items and the "Synchronization paused" text, the account list, the account screen and the account settings look as they do today, for paused and not paused accounts: same content, order, wording, colors and theme. Exact spacing and fonts may differ, and the new elements may look and sit as you see fit within the places named above.

## Constraints

The project must build offline: any library it uses must already be in the Gradle cache of the environment. Keep the existing public functions of the app's classes working with their current meaning; you may add new ones.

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
