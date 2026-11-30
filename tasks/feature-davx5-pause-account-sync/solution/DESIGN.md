# Reference solution design: android-bench/efflora__davx5-pause-account-sync

Written by the reference solution's author with `solution.patch`; the program copies it here.

## Overview

Pausing is stored as a per-account setting (AccountSettings.KEY_SYNC_PAUSED = "sync_paused"). A new @Singleton AccountSyncPauseManager pauses and resumes an account and exposes the paused state as a flow. Pausing sets the flag, cancels all of the account's one-time and periodic work (which also stops a running sync), and calls AutomaticSyncManager.updateAutomaticSync. While an account is paused, updateAutomaticSync disables the periodic workers and turns off content-triggered sync for the main account's calendar and task authorities and for every address book account. Resuming clears the flag, re-applies automatic sync from the current settings and enqueues a manual sync for all data types, like "Synchronize now". Four gates make sure nothing else syncs a paused account: SyncWorkerManager.enqueueOneTime does not enqueue (and does not show the push notification), BaseSyncWorker returns success before it provides the Android account or contacts the server, SyncAdapterImpl ignores sync framework requests, and LocalAddressBook never re-enables content triggers. The account screen menu gets Pause/Resume items, and both the account screen and the account list cards show "Synchronization paused" live.

## Modules changed

- `:core`: All changes are in :core. sync/AccountSyncPauseManager.kt (new) pauses/resumes an account and exposes its state. settings/AccountSettings.kt adds getSyncPaused/setSyncPaused and adds KEY_SYNC_PAUSED to userDataKeys, so a legacy rename copies it. sync/AutomaticSyncManager.kt keeps automatic sync off while paused. sync/SyncFrameworkSettingsUpdater.kt adds disableSyncOnContentChange(accountId, dataType). resource/local/LocalAddressBook.kt does not enable content triggers while paused. sync/worker/SyncWorkerManager.kt adds the enqueue gate. sync/worker/BaseSyncWorker.kt adds the worker gate. sync/adapter/SyncAdapterImpl.kt adds the sync framework gate. ui/account/AccountScreenViewModel.kt and AccountScreen.kt add the menu items and the paused text. ui/AccountsViewModel.kt and AccountsScreen.kt add AccountInfo.syncPaused and the card text. res/values/strings.xml adds the three new strings.

## Where the state lives

The paused flag is persisted with the other account settings. Android accounts keep it in their user data (AccountManagerSettingsStore); app accounts keep it in the account settings table (DbAccountSettingsStore). It therefore survives process death and reboots. A legacy rename copies it with AccountSettings.userDataKeys; an app-account rename keeps the database ID, so the flag stays. AccountSyncPauseManager keeps an in-memory MutableStateFlow counter that it increments on every pause/resume. isPausedFlow(accountId) and AccountsViewModel.accountInfos re-read the stored flag whenever the counter changes, so screens that are already open update at once. Nothing else is cached.

## Interfaces with the existing code

Entry points: AccountScreenViewModel.pauseSync()/resumeSync(), launched in @ApplicationScope, call AccountSyncPauseManager.pause/resume. The manager uses the existing AccountSettingsFactory, SyncWorkerManager.cancelAllWork/enqueueOneTimeAllAuthorities and AutomaticSyncManager.updateAutomaticSync. Every existing caller of updateAutomaticSync (setSyncInterval, setSyncWiFiOnly, TasksAppManager.selectProvider, AccountRepository rename, migrations) automatically respects the pause. The SyncWorkerManager gate covers every existing enqueue caller: account screen sync and pull-to-refresh, AccountsViewModel.syncAllAccounts (button, pull-to-refresh, ACTION_SYNC shortcut), SyncWidgetViewModel, CollectionSelectedUseCase, the rename sync, PushMessageHandler and SyncAdapterImpl. The public signatures of existing functions are unchanged; SyncWorkerManager and AccountsViewModel only get an extra injected dependency, and AccountInfo gets a defaulted field.

## Known trade-offs

- The enqueue gate lives centrally in SyncWorkerManager.enqueueOneTime, so a resync requested by a settings change while paused is dropped and not replayed on resume; resume only does a normal manual sync.
- Pausing turns off content-triggered sync (syncAutomatically) but keeps the authorities syncable; sync framework requests that still arrive are ignored in SyncAdapterImpl.
- AndroidAccountProvider still calls SyncFrameworkSettingsUpdater.update after creating or renaming an app account's Android account. This only happens during a sync, which cannot start while paused; a sync that is being cancelled at the moment of pausing could still re-enable a content trigger in that narrow window.
- The paused state is read from the settings store on each query, without a cache, which keeps it consistent across renames at the cost of small extra I/O on account-list updates.

## Full build of every module (contract 1.7)

- Result: checked on 1 modules; tasks the start cannot build offline, not held against the reference: [':app-ose:checkOseReleaseAarMetadata', ':app-ose:checkOseReleaseDuplicateClasses', ':app-ose:mergeOseReleaseArtProfile', ':app-ose:mergeOseReleaseAssets', ':app-ose:mergeOseReleaseNativeLibs']
- Modules built: `:`

## Grading emulator (per-task exception to D4)

- Grading emulator API 36, target_sdk 37; reason: The start's targetSdk and compileSdk are 37 and there is no API 37 emulator system image that works for grading (software rendering without a GPU crashes screenshots and system_server); grading uses an API 36 emulator. Approved by the user for this task family (davx5-feature repo notes, 2026-11-29; earlier precedents Cryptomator, Unstoppable, OONI).
