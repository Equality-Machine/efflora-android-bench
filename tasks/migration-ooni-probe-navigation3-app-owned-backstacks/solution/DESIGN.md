# Reference solution design: android-bench/efflora__ooni-probe-navigation3-app-owned-backstacks

Written by the reference solution's author with `solution.patch`; the program copies it here.

## Overview

Navigation 2 (NavHost/NavController) is replaced by Navigation 3 with back stacks the app owns. Screen extends NavKey. NavigationState holds a root NavBackStack<Screen> (the top-level destinations: Onboarding, or Dashboard followed by the tab on screen) and one NavBackStack<Screen> per bottom tab, each saved with rememberSerializable(NavBackStackSerializer(Screen.serializer())). Navigator runs every navigation action on these stacks. Navigation.kt builds an entryProvider with the same pages and ViewModel wiring as before. It decorates the entries of every back stack (saveable state plus ViewModel store), so hidden tabs keep their pages and ViewModels, and passes the tab stacks in use plus the root pages to NavDisplay with a DialogSceneStrategy for the two dialog destinations.

## Modules changed

- `:composeApp`: ui/navigation: Screen now extends NavKey. New NavigationState (the back stacks and the shared ViewModelStoreProvider, plus rememberNavigationState()). New Navigator (start, navigate, goBack with a Dashboard fallback, goBackToDashboard, goBackAndShowTab, goBackAndNavigate, navigateReplacingSameDestination for login links, showTab). Navigation.kt moves from NavHost to entryProvider + NavDisplay with per-stack decorated entries and DialogSceneStrategy metadata for AddDescriptorUrl and UploadMeasurements (back and outside taps disabled for the upload dialog). BottomNavigationBar reads and changes the selected tab through Navigator. App.kt takes a NavigationState instead of a NavHostController, reads the first-run flag only while the back stacks are empty, and opens link pages through Navigator once a first page exists. The iOS host (mainViewController) keeps rememberNavigationState() outside key(languageTag). Build script: runtimeOnly pin of androidx navigationevent-compose 1.1.2 on Android, the version the app ran with before.
- `:androidApp`: MainActivity keeps rememberNavigationState() outside key(languageTag) and passes it to App. Build script: drops libs.navigation and adds version constraints (lifecycle-runtime-compose 2.11.0, savedstate-compose 1.5.0, JetBrains savedstate 1.4.0) that keep the versions Navigation 2 used to pull in.
- `:desktopApp`: Main.kt keeps rememberNavigationState() outside key(languageTag); the tray/window handling and DeepLinkParser are unchanged. Build script: drops libs.navigation and adds the same version constraints, without which its compile classpath falls back to uncached older lifecycle/savedstate versions.
- `gradle/libs.versions.toml`: Removes the navigation-compose entry and its place in the ui bundle. Adds savedstate-compose 1.5.0 (into the ui bundle), the JetBrains savedstate 1.4.0 entry and androidx navigationevent-compose 1.1.2, so resolved versions stay those of the start.

## Where the state lives

The back stacks live in NavigationState, created by rememberNavigationState() in each host (MainActivity, desktop Main.kt, iOS mainViewController) outside key(languageTag); App creates one by default when none is passed. Each stack is a NavBackStack<Screen> saved with rememberSerializable and the sealed Screen serializer, so it survives process death on Android and needs no reflection on iOS. The entries' ViewModel stores come from a ViewModelStoreProvider remembered in the same place, so ViewModels survive the language-change rebuild and are cleared when their entry leaves its back stack (ViewModel decorator onPop). Each stack's rememberSaveable UI state is kept by a SaveableStateHolder decorator inside App. The first page is chosen from the first-run flag only when the restored or kept root stack is empty.

## Interfaces with the existing code

App(dependencies, deepLink, onDeeplinkHandled, useDarkTheme) keeps its signature; the navController parameter is replaced by navigationState with a default. The existing Dependencies ViewModel factories and their navigation callbacks (onBack, goToX, goToDashboard, goToResults…) are wired to Navigator methods with the calling page as `from`. The deep link handling for DeepLink.AddDescriptor/RunUrls/Login/Error and the MAIN_NAVIGATION_SCREENS list are reused. The pages' own NavigationBackHandler (Tests search, discard-changes question) stays registered after NavDisplay's handler and therefore runs first. Uses Navigation 3 NavDisplay, entryProvider, NavEntry, rememberDecoratedNavEntries, rememberSaveableStateHolderNavEntryDecorator, DialogSceneStrategy, NavBackStack, NavBackStackSerializer, and lifecycle-viewmodel-navigation3's rememberViewModelStoreNavEntryDecorator(ViewModelStoreProvider) with rememberViewModelStoreProvider.

## Known trade-offs

- Content keys are "<stack>/<index>/<key>", which keeps them unique when the same page is opened twice and across stacks that share one ViewModelStoreProvider. Replacing an open page with an identical key at the same position keeps that entry: a login link with the same token as the open page does not recreate it.
- rememberSaveable UI state inside pages is not hoisted: a shared SaveableStateHolder across the key(languageTag) rebuild throws 'key used multiple times', so scroll positions reset on a language change as they did on the start; ViewModel state is kept.
- goBackToDashboard cuts the source tab's stack back to its first page but keeps that page's state, while Navigation 2 also dropped the first page's entry.
- Page transitions use Navigation 3's default animations instead of NavHost's fade.
- Version pins (catalog entries, a runtimeOnly dependency, constraints in the app modules) were needed because navigation-compose was what held savedstate, navigationevent and lifecycle at their versions.

## Full build of every module (contract 1.7)

- Result: checked on 1 modules; tasks the start cannot build offline, not held against the reference: [':androidApp:produceFdroidReleaseComposeMapping', ':androidApp:produceFullReleaseComposeMapping', ':androidApp:produceXperimentalReleaseComposeMapping', ':composeApp:extractAndroidMainAnnotations']
- Modules built: `:`

## Grading emulator (per-task exception to D4)

- Grading emulator API 36, target_sdk 37; reason: The start's targetSdk is 37; following the user's decision of 2026-11-25 for this repository (as for Cryptomator: the API 37 emulator crashes when taking screenshots under software rendering without a GPU), grading boots an API 36 emulator (system-images;android-36;default;x86_64, AVD test_emulator_36).
