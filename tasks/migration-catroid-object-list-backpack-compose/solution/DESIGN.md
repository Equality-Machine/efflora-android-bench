# Reference solution design: android-bench/efflora__catroid-object-list-backpack-compose

Written by the reference solution's author with `solution.patch`; the program copies it here.

## Overview

The object list, the backpack and the Actors and Objects page are rebuilt with Jetpack Compose and Material 3, on top of the existing data model and controllers. SpriteListFragment stays the project screen's fragment but only hosts a ComposeView. It keeps reacting to the project screen's XML options menu (menu_project_activity) and draws its own selection bar while the toolbar and bottom bar are hidden. BackpackActivity and ActorAndObjectActivity are Kotlin BaseActivity subclasses that call setContent, with the same class names and constants. The three screens share Compose building blocks in org.catrobat.catroid.ui.compose: a theme that reads colors and text sizes from the app's XML theme, a list row, menus, a selection bar, a top bar and dialogs. Drag and drop is a list-level long-press gesture that moves entries step by step with the same group rules as before (moveSprite) and converts them when they are dropped. Long-pressing a backpack item or an Actors and Objects entry does nothing, as before.

## Modules changed

- `:catroid`: The module build script applies the Kotlin Compose compiler plugin 2.0.21 (its classpath entry is added to the root build.gradle), enables compose, and depends on compose-bom 2024.12.01 (ui, foundation, material3) and activity-compose 1.9.3.
- `catroid/src/main/java/org/catrobat/catroid/ui/compose`: New shared Compose UI. CatroidTheme resolves the app theme's colors and accessibility text sizes. CatroidComponents provides the list row (check box, drag handle, thumbnail card, title/details, Settings button), the Settings and More options menus with the app's menu icons, the selection bar, the light blue top bar and the dialogs (options, confirm, text input). The input dialog validates with the existing InputWatcher.
- `catroid/src/main/java/org/catrobat/catroid/ui/recyclerview/fragment`: SpriteListFragment, SpriteListState and SpriteListScreen are the object list rewritten in Compose. The fragment handles the options menu, the four selection modes, the single-entry shortcuts, pack/copy/delete/rename/new group, add from local and opening the scripts. The state class mirrors the scene's sprite list as rows and also contains the group helpers and the drag move step. The screen contains the lazy list, the long-press drag, the selection bar and the dialogs. RecyclerViewFragment loses its three object-list special cases and behaves as before for every other list.
- `catroid/src/main/java/org/catrobat/catroid/ui`: ProjectActivity's Back first lets the object list leave a running selection mode.
- `catroid/src/main/java/org/catrobat/catroid/ui/recyclerview/dialog`: NewSpriteDialogFragment refreshes the object list through SpriteListFragment.refreshList() after adding an object.
- `catroid/src/main/java/org/catrobat/catroid/ui/recyclerview/backpack`: BackpackActivity and ActorAndObjectActivity rewritten in Kotlin with setContent. BackpackCategory has one subclass per category for listing, unpacking, removing, saving/restoring for undo, final deletion, thumbnails and details. BackpackState holds the list, the selection mode, the Undo availability and the pending deletion. BackpackScreen draws the top bar with Undo and the overflow menu, the rows with their Settings menu, the item dialog and sound playback. The old fragments and adapters are deleted.
- `catroid/src/main/res`: Deleted the replaced layouts, the menu_backpack_activity menu and view_holder_background (only used by a deleted layout). Added the string backpack_undo_successful for the undo message that used to be hard-coded.
- `catroid/src/androidTest`: UiTestUtils.openSpriteActionMenu and GroupSpriteOptionsTest no longer use the removed group row id; they find the row and its Settings button with UI Automator.

## Where the state lives

The scene's sprite list (and the group flags already stored in GroupSprite/GroupItemSprite) remains the only source of the object list. SpriteListState keeps a snapshot of rows, the selection mode, the checked sprites (by identity), the open dialog, the dragged row and the details flag. The snapshot is refreshed after every change and in onResume. The selection mode ends in onStop. The details settings are the existing SHOW_DETAILS_* preferences. BackpackState lives in the activity instance: the category's items, the selection mode, Undo availability and the items of the most recent deletion. That deletion is made final by the next deletion or in onStop. On recreation BaseActivity finishes the backpack, so nothing is restored. The backpack is stored through BackpackListManager.saveBackpack right after every deletion and undo.

## Interfaces with the existing code

ProjectActivity still creates SpriteListFragment and calls handleBackPressed(); NewSpriteDialogFragment calls refreshList(). The fragment reacts to menu_project_activity ids in onPrepareOptionsMenu/onOptionsItemSelected and uses BottomBar and the support action bar to hide and show the project screen's bars. Data operations go through the unchanged SpriteController (pack, copy, delete, convert, unpack), LookController, SoundController, SceneController and ScriptController, BackpackListManager (lists, replace*, removeItemFromScriptBackPack, saveBackpack, loadBackpack), ActorsAndObjectsManager, UniqueNameProvider, InputWatcher, ProjectAndSceneScreenshotLoader, FileMetaDataExtractor, ToastUtil and SnackbarUtil. Callers open BackpackActivity and ActorAndObjectActivity with the same EXTRA_FRAGMENT_POSITION and FRAGMENT_* constants.

## Known trade-offs

- Visual details (menu and dialog colors, check box colors, button caps, the black status strip above the selection bar) are derived from the XML theme and the AppCompat/Material Components behavior rather than copied from screenshots, so small color differences are possible.
- Dragging does not auto-scroll when the row reaches the edge of the list.
- Undoing a script group deletion also restores its variables, lists and user bricks (the old code restored only the scripts); a final deletion of a backpacked actor deletes only its files and no longer resets same-named Create clone bricks in the project.
- Backpack rows are keyed by position, which is enough because the backpack list is never reordered.

## Full build of every module (contract 1.7)

- Result: checked on 1 modules; tasks the start cannot build offline, not held against the reference: [':catroid:lintVitalAnalyzeCatroidRelease', ':catroid:lintVitalAnalyzeCatroidSignedRelease', ':catroid:lintVitalAnalyzeCreateAtSchoolRelease', ':catroid:lintVitalAnalyzeCreateAtSchoolSignedRelease', ':catroid:lintVitalAnalyzeEmbroideryDesignerRelease']
- Modules built: `:catroid`
