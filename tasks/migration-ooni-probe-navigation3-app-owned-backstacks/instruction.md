# Move OONI Probe's navigation from Navigation 2 to Navigation 3, with back stacks the app owns

## Current state

OONI Probe is a Kotlin Multiplatform app built with Compose Multiplatform: a shared module, an Android app and a desktop app, plus an iOS entry point in the shared module.

All in-app navigation runs on Navigation 2 for Compose Multiplatform (2.10.0). A navigation controller declares every destination of the app, two of them as dialogs (the "Install New Link" address dialog opened from Tests, and the dialog that uploads measurements), owns a single back stack, and saves and restores the pages of each bottom tab. The bottom bar and the handling of links and shared text read and drive that controller, and each of the three hosts (Android, desktop, iOS) creates it outside the part of the app that is rebuilt when the app language changes.

For users, the app has a bottom bar with four tabs (Dashboard, Tests, Results, Settings) on the first page of each tab; each tab remembers the pages opened in it; OONI Run links, login links and text shared from other apps open their page on top of whatever is on screen.

Navigation 3 for Compose Multiplatform (its UI library, 1.2.0, and the lifecycle view model integration for Navigation 3, 2.11.0) is already in the project's version catalog and in the offline Gradle cache.

## Goal

Replace Navigation 2 with Navigation 3 in the whole app, so that the app itself, not a navigation controller, owns its back stacks, while everything users see and do around navigation stays as it is today.

- The app's destinations become Navigation 3 navigation keys: the existing destination type and every destination in it implement Navigation 3's navigation key type, with the same destinations and the same arguments as today.
- Navigation 3 shows every destination, including the two dialog destinations, which stay entries on the back stack and are shown as dialogs over the page underneath.
- The app keeps a root back stack and one back stack for each bottom tab, as Navigation 3 saveable back stacks of its destinations, saved and restored with the app's saved state on Android, desktop and iOS alike. Each host keeps this navigation state outside the language-change rebuild, as it keeps the controller today.
- Every navigation action in the app, whether it comes from a page, the bottom bar, a link or shared text, works on these back stacks and keeps the outcome it has today.
- Each destination's view model belongs to its own back stack entry: it is created when the entry is added, lives as long as the entry is on any back stack (also the back stack of a tab that is not shown), and is cleared when the entry leaves the back stacks.
- Navigation 2 is gone: its Compose Multiplatform library is removed from the version catalog and from every module's build script, and no source file uses Navigation 2 any more.

### Navigation rules

"Back" means both the system back action and a page's own back button, unless a rule names one of them.

- A page's own back handling takes precedence over navigation: while a page handles back itself, back does not navigate.
- Opening a page puts it on top of the page on screen, in the same tab. Leaving a page, whether by back, by one of its own buttons or by the page closing itself, shows the page underneath as it was, with the same tab selected.
- Leaving a page that has nothing under it, and back on the first page of Tests, Results or Settings, opens Dashboard's first page. Back on Dashboard's first page leaves the app; apart from that, leaving a page never closes the app or leaves the screen empty.
- Each tab keeps its pages and their state while other tabs are shown, whatever happens elsewhere in the app. Selecting a tab, including the one already selected, shows its pages as they were.
- The bottom bar shows on the first page of each of the four tabs, and only there, with the tab of the page on screen selected.

### Saved state and rebuilds

- When Android ends the app's process while it is in the background and the user comes back to it, the back stacks and the selected tab are restored: the same page is on screen with the same pages behind it. What was typed on a page does not have to survive this.
- Changing the app language rebuilds the app in the new language without changing its navigation: the back stacks, the selected tab and the state of the pages in every tab stay as they were, so the user stays where they were (on the app's own language page, where the app has one).

## Scope

The work covers the app's shared navigation code (the destinations, the navigation itself, the bottom bar and its view model), the root of the shared app, the navigation and link handling parts of the three hosts (the Android activity, the desktop app and the iOS entry point), the version catalog and the build scripts of the shared module, the Android app and the desktop app. New files next to these are fine.

Every existing entry point has to work through the new navigation: all destinations, the bottom bar, links and shared text on Android, desktop and iOS, and the language-change rebuild on the three platforms.

Out of scope: the content of the pages and their view models' own logic, new features, how links are recognised (the Android intent handling, the desktop link parsing, the iOS app's URL handling), the Android manifest, and the stored preferences. iOS cannot be compiled in this environment; the iOS host still has to be moved to the new navigation in the same way as the other two.

## Behavior to keep

### First run

- On a first launch (the first-run flag in the preferences was never written) the app opens on the onboarding ("What is OONI Probe?"). "Let’s go" on its last page opens Dashboard's first page; "Change defaults" on that page opens the first page of the Settings tab. The onboarding is then gone for good: back never shows it again, and later launches open Dashboard.
- The app picks its first page once, when it starts, from the first-run flag. The onboarding writes the flag before it leaves; writing it does not reset, replace or duplicate the pages on screen.

### Links and shared text

- Links and shared text open the same pages as today, with the same content: an OONI Run link opens the "Install New Link" page for that link, or that link's detail page when it is already installed; a login link opens the "Create Web Test" page at its login step, with the link's token already in "Login link or token", and the app checks that token right away; text shared from another app opens "Choose websites to test" with the shared text as the first website.
- These pages open on top of the page on screen, on Android, desktop and iOS.
- A login link that arrives while a "Create Web Test" page is open replaces that page instead of adding a second one.
- Each link or shared text is handled exactly once: it opens one page, and the same link or the same shared text arriving again later opens its page again. Each host still hands the pending link to the app and clears it once the app reports it handled; on desktop, a link that arrives while the window is hidden in the tray also shows the window.
- A link the app does not support shows "Unsupported URL" and keeps the page on screen.
- Starting the run on "Choose websites to test" removes that page from the back stacks and opens Dashboard's first page, whatever tab the page was opened on.

### Other flows

- When the run shown on the running page ends (finished or stopped), the running page is removed and the first page of the Results tab opens, once.
- On the "Create Web Test" and "Edit Web Test" pages, back with unsaved changes (a typed email address or token counts) asks "Discard changes?", and only confirming leaves the page; without changes, back leaves the page at once.
- While the search is open on Tests, system back closes the search and stays on Tests.
- The upload dialog ("Upload All" on Results, and the upload actions of a result and of a measurement's raw data) starts uploading as soon as it opens. System back and taps outside the dialog do not close it; it closes by itself after a successful upload, or through its own buttons.
- Apart from how navigation is built, every screen looks as it does today: the four tab pages with the bottom bar and its selected tab, the onboarding, the pages opened from links and shared text, and the dialogs shown over a page (the upload dialog, the "Discard changes?" question, the "Install New Link" address dialog): same content, layout, wording, colors and theme. Small differences in spacing, fonts or page transition animations are fine.

## Constraints

- The project must build offline, with only the libraries already in the Gradle cache: the Navigation 3 libraries in the version catalog and what the project already uses.
- Navigation 2's Compose Multiplatform library is not declared in the version catalog or in any build script, and none of the modules gets it through another dependency.
- No source file of the shared module, the Android app or the desktop app (outside their test folders) imports or uses anything from Navigation 2; the Navigation 3 and Navigation Event libraries are fine.
- Wrapping the old Navigation 2 navigation inside a Navigation 3 entry, keeping Navigation 2 as a fallback, or declaring look-alike types or functions under Navigation 2's names does not count as moving to Navigation 3.
- The two dialog destinations stay back stack entries shown as dialogs; turning them into state of the page underneath does not count.
- These stay as they are: the destination type, where it is declared, and its destinations with their arguments (apart from becoming navigation keys); the first-run and app-language preferences; the link model and how each platform turns a link into it; the Android manifest's activities, aliases and intent filters.
- The shared app's entry point stays callable with its current parameters for the dependencies, the pending link, the link-handled callback and the dark theme; its navigation controller parameter may change or go away.
- The Android app (both flavors) and the desktop app must build, and the project's own tests must keep compiling and passing.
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
- Within the scope, no code may keep using Navigation 2.
- Within the scope, do not leave behind resources that only the Navigation 2 code used.
- Do not look for the solution in the project's upstream repository, its other branches, forks or released source archives; work only from this checkout.
