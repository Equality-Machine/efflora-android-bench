# Reference solution design: android-bench/efflora__duckduckgo-per-site-app-link-choice

Written by the reference solution's author with `solution.patch`; the program copies it here.

## Overview

A site (eTLD+1, or the raw host for IPs and localhost) can have its own app link choice, ALWAYS or NEVER. No choice means the site follows the global setting. The choice lives in the existing per-site preferences store next to the remembered Desktop Site. BrowserTabViewModel turns the choice of the link's destination site into the effective (enabled, showPrompt) pair. That pair is fed into the existing app-link paths in place of the global SettingsDataStore values, so the gesture, form-redirect, same-site-repeat and trusted-caller hand-back rules all still apply on top of it. The user sets the choice in a three-option chooser that applies the tapped option at once. The chooser opens from a new browser-menu entry and from a new 'App Links by Site' screen under Settings > Permissions.

## Modules changed

- `:site-preferences:site-preferences-api`: New SiteAppLinkSettings interface (siteOf, synchronous appLinkChoice, setAppLinkChoice, appLinkChoices Flow), plus the SiteAppLinkChoice enum and SiteAppLinkEntry, so the app module depends only on the API.
- `:site-preferences:site-preferences-impl`: Adds a nullable appLinkChoice column to site_preferences: database version 2 with a 1->2 ALTER TABLE migration that keeps existing desktop-mode rows, registered in SitePreferencesModule. The DAO becomes an abstract class with transactional per-column writers (setDesktopModeEnabled, setAppLinkChoice) that insert-if-missing, update one column and delete the row once it holds no preference, so the two preferences never reset each other. RealSitePreferencesRepository also implements SiteAppLinkSettings with an in-memory cache primed from a Room Flow, and its existing clear and clearAllButFireproofed methods now also drop the app link cache, so a cleared choice stops applying at once.
- `:browser:browser-ui`: BrowserMenuViewState.Browser gains canChangeSiteAppLinks. A new 'App Links for This Site' MenuItemView sits below 'Open in App' in bottom_sheet_browser_menu.xml, is exposed by BrowserMenuBottomSheet and shown only in the Browser render. Its string goes into strings-browser-menu.xml.
- `:app`: BrowserTabViewModel gets SiteAppLinkSettings injected, plus appLinkSettingFor(url), which handleAppLink, appLinkClicked and the submitted-query path now use. It also handles the menu entry (ShowSiteAppLinkChooser command) and the selection. BrowserMenuViewStateFactory shows the entry for any http(s) page. BrowserTabFragment wires the menu item and the command to the shared SiteAppLinkChooser dialog. Settings > Permissions (the redesigned GeneralPermissionsAdapter list and the legacy content_permissions layout) gets an 'App Links by Site' row that launches the new AppLinkSiteSettingsActivity through GlobalActivityStarter. That screen (with its view model, adapter, layouts and manifest entry) lists the choices and reuses the chooser. New strings live in strings-site-app-links.xml.

## Where the state lives

Choices are persisted in site_preferences.db (Room, table site_preferences, column appLinkChoice holding the enum name, null for none), one row per site shared with desktop mode. RealSitePreferencesRepository, an app-scope singleton, keeps a ConcurrentHashMap cache for the synchronous WebView path. The cache is updated synchronously on every write and re-synced from the DAO Flow, which starts collecting in MainProcessLifecycleObserver.onCreate. Before the cache is primed, a read falls back to a one-row DB query, so the first link after a cold start honours the choice. The existing SitePreferencesDataClearer methods delete whole rows (both preferences, fireproofed sites kept) and update both caches. The settings screen observes the DAO Flow through a StateFlow in its ViewModel, so rows change as soon as the DB changes. No UI state needs to survive process death.

## Interfaces with the existing code

Link handling: WebViewClientListener.handleAppLink and appLinkClicked in BrowserTabViewModel, plus the onUserSubmittedQuery branch, still call AppLinksHandler.handleAppLink, isTrustedCaller and setUserQueryState unchanged. Only the global SettingsDataStore.appLinksEnabled and showAppLinksPrompt reads are replaced by the effective values. Non-HTTP app links (nonHttpAppLinkClicked) and the 'Open in App' entry (openAppLink) are untouched. Data clearing: ClearPersonalDataAction already calls SitePreferencesDataClearer.clear and clearAllButFireproofed for Delete This Tab, the Fire button and automatic clearing; no change there. UI: the BrowserMenuBottomSheet / BrowserMenuViewStateFactory / BrowserTabFragment.onMenuItemClicked pattern, the BrowserTabViewModel Command flow, PermissionsViewModel commands with GlobalActivityStarter and @ContributeToActivityStarter, DuckDuckGoActivity with EdgeToEdgeHandler, and design-system TwoLineListItem, OneLineListItem, DaxTextView and RadioButton inside a MaterialAlertDialogBuilder themed Widget.DuckDuckGo.Dialog. Metro DI: @ContributesBinding for SiteAppLinkSettings and @ContributesViewModel for the settings view model.

## Known trade-offs

- The chooser is a small custom dialog rather than RadioListAlertDialogBuilder, because that builder requires Save/Cancel buttons and the statement asks for no confirmation step.
- A site 'Never' maps to enabled=false/prompt=false (what the settings screen writes for global Never), not to whatever prompt flag is stored globally.
- The pre-priming fallback blocks the calling thread for one indexed query; after priming, reads are pure memory lookups.
- The entry is shown on every http(s) page (including SERP, PDFs and Fire Mode tabs), and Fire Mode choices persist like any other.
- Translations for the new strings are not provided (English only).
- SitePreferencesDao changed from an interface to an abstract class to host @Transaction helpers; its existing methods keep their signatures.

## Full build of every module (contract 1.7)

- Result: skipped: the start's own full build did not run through (exit 1: Could not determine the dependencies of task ':intentgenFullBuild'. > Could not create task ':device-migration-impl:spotlessKotlin'. > EditorConfig file does not exist: /workspace/testbed/.editorconfig); log /home/intentgen/runs/ddg-feature/lanes/intent.per_site_app_link_choice/full-build/logs/x1795788172-b556.log
- Modules built: `:`
