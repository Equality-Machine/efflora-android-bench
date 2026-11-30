# Reference solution design: android-bench/efflora__cryptomator-vault-list-compose

Written by the reference solution's author with `solution.patch`; the program copies it here.

## Overview

The vault list screen is rebuilt with Jetpack Compose (Material 3) on top of the unchanged MVP layer. VaultListActivity keeps implementing VaultListView; its root view is a ComposeView that renders VaultListScreen: top app bar with overflow menu, sale promo banner, a LazyColumn of vault rows with long-press drag reordering, the empty-list hint with its arc to the add button, and the add button. The same composition shows the add sheet and the vault settings sheet (ModalBottomSheet) and the rename, remove and recovery key dialogs (AlertDialog styled like the app's AppCompat dialogs: colorBackgroundFloating background, small corners). All view methods the presenter calls just update a VaultListState holder. Sheets and dialogs that took the place of the activity's current dialog (add sheet, rename, recovery key) take part in BaseActivity's single-dialog mechanism through overrides of closeDialog, showProgress and showError, so progress and generic dialogs replace them as before. The unlock screen shows the same recovery key composable over its existing content.

## Modules changed

- `:presentation`: Added the Compose compiler plugin, compose buildFeature and the Compose libraries in presentation/build.gradle. Added the ui/compose package (theme, screen, sheets, dialogs, state holder, drag reordering, dialog-window helpers, ComposeViewBinding). Rewrote VaultListActivity to host the Compose screen. Redefined VaultListCallback as the screen's event interface. Changed UnlockVaultActivity.showRecoveryKeyDialog to the Compose dialog. Removed the replaced XML layouts, menu, view classes, VaultListFragment and its injection, and an unused drawable. Added three spoken-label strings.
- `:`: Root build.gradle: put the Kotlin Compose compiler Gradle plugin (org.jetbrains.kotlin:compose-compiler-gradle-plugin 2.4.21) on the buildscript classpath so :presentation can apply org.jetbrains.kotlin.plugin.compose.
- `buildsystem`: dependencies.gradle: declared versions and coordinates for the Compose BOM 2026.09.00 (runtime, ui, ui-graphics, ui-tooling(-preview), foundation, material3, material-icons-core), activity-compose 1.8.2, lifecycle-runtime/viewmodel-compose 2.11.0 and fragment-compose 1.9.1, following the existing dependencies map.

## Where the state lives

VaultListState is a plain holder owned by VaultListActivity (one per activity instance), with Compose snapshot state for: the shown vault list (an immutable list replaced on every change and compared by reference, because VaultModel.equals compares vault ids only), the creation hint flag, the sale promo, the highlighted row, the active dialog (add sheet, rename with its input/progress/error, recovery key), the vault whose settings sheet is open, and the vault whose remove confirmation is open. The last two are written to the activity's saved instance state in onSaveInstanceState and restored in onCreate, so they survive rotation and process death. The active dialog is deliberately not saved, so the add sheet, the rename dialog and the recovery key dialog are closed on recreation as before. The list itself is reloaded by the presenter on every resume and window-focus gain.

## Interfaces with the existing code

VaultListActivity still extends BaseActivity (the binding is a ComposeViewBinding whose root ComposeView carries the id activity_root_view, so BaseActivity.onResume keeps setting the obscured-touch filtering) and still implements VaultListView with unchanged signatures. Screen events go through VaultListCallback to the existing VaultListPresenter methods: onVaultClicked, onVaultLockClicked, onVaultSettingsClicked, onRowMoved/onVaultMoved, onCreateVaultClicked, onAddExistingVault/onCreateVault (behind LicenseEnforcer.ensureWriteAccess), renameVault, deleteVault, onSalePromoBannerDismissed, onUnlockFullVersionClicked, startIntent(settingsIntent()). BaseActivity.showDialog/closeDialog/showProgress/showError remain the single-dialog entry points (closeDialog, showProgress and showError are overridden to include the Compose dialogs); hasOpenDialog counts the Compose sheets and dialogs plus DialogFragments. Dialog windows get BaseDialog's behaviour: obscured-touch filtering from SharedPreferencesHandler.disableAppWhenObscured, FLAG_SECURE for the recovery key in release builds when secureScreen is on, and orientation locking. Rows use VaultPositionComparator, CloudTypeModel images and FileNameValidator; the recovery key box uses the existing recoveryKeyBackground color. The CBC migration still uses BiometricAuthenticationMigration with a headless Fragment. UnlockVaultActivity calls closeDialog() and then shows the Compose recovery key dialog; when it is closed it calls finish().

## Known trade-offs

- Sheets and dialogs are pure Compose windows rather than DialogFragments, so their saving and restoring and their part in the single-dialog logic are reimplemented in VaultListActivity instead of coming from FragmentManager.
- Icon-only controls and dialog buttons are built from single Image/Icon/Box nodes instead of Material3 FAB/IconButton/TextButton, so the click and the spoken label share one accessibility node; their look approximates the M3 widgets.
- Dialogs take the AppCompat dialog colours (the theme's colorBackgroundFloating, 2dp corners) but keep Compose M3 layout, width and typography, so spacing and line breaks differ slightly from the view-based dialogs.
- The rename field does not reproduce the IME flagNoPersonalizedLearning option, because Compose has no direct equivalent.
- Drag reordering is a small custom gesture handler on the LazyColumn (long press, then drag, then report the move once on release), with simple auto-scroll at the list edges, instead of ItemTouchHelper.

## Full build of every module (contract 1.7)

- Result: checked on 6 modules; tasks the start cannot build offline, not held against the reference: [':data:checkAccrescentDebugAarMetadata', ':data:checkAccrescentDebugAndroidTestAarMetadata', ':data:checkAccrescentDebugAndroidTestDuplicateClasses', ':data:checkAccrescentReleaseAarMetadata', ':data:checkApkstoreDebugAarMetadata']
- Modules built: `:presentation`, `:generator-api`, `:util`, `:domain`, `:generator`, `:data`

## Grading emulator (per-task exception to D4)

- Grading emulator API 36, target_sdk 37; reason: targetSdk 37: the API 37 emulator aborts on screencap and system_server crashes under software rendering on the grading hosts (no GPU); the user approved grading on API 36 on 2026-11-25
