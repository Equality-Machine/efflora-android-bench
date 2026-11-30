# Move the object list, the backpack and the Actors and Objects page to Jetpack Compose

## Current state

Pocket Code has no Jetpack Compose in its build yet. Three screens are built from XML layouts, View-based recycler lists with adapters, a touch helper for drag and drop, the platform's contextual action mode and popup menus.

The object list on the project screen shows the current scene's background, plain objects, groups and group members, with drag and drop, the Pack, Copy, Delete and Rename selection modes, a New group dialog, Show details and a menu behind each row's three-dot button. Part of its behavior lives in object list special cases inside the base it shares with the other list screens.

The backpack screen shows one of five categories (scenes, actors and objects, looks, sounds, scripts), chosen by whoever opens it, with an options menu and an Undo action. The Actors and Objects page, opened from the dialog of the object list's "+" button, lists ready-made actors and objects in the backpack's layout.

## Goal

Rebuild these three screens in Jetpack Compose with Material 3. Every behavior a user can see stays as it is today; Behavior to keep states what that includes.

- The object list of the project screen, with everything it opens directly (its dialogs, row menus and selection modes), is drawn by Compose.
- The backpack screen is drawn by Compose in all five categories, including its toolbar, overflow menu, item dialog, row menus and selection modes.
- The Actors and Objects page is drawn by Compose.
- Add Compose to the app module with exactly these versions, the only ones available offline: the Kotlin Compose compiler Gradle plugin org.jetbrains.kotlin.plugin.compose 2.0.21 (the project's current Kotlin version), the Compose BOM androidx.compose:compose-bom:2024.12.01 (Compose UI and Foundation 1.7.6, Material 3 1.3.1) and androidx.activity:activity-compose:1.9.3.
- Remove the code, layouts and menus that only the replaced screens used.

## Scope

In scope: the object list and everything it opens directly, the backpack screen with its five categories, the Actors and Objects page, the parts of the project screen and of the new-object dialog that talk to the object list, the object list special cases in the shared list base, the build of the app module, and the existing instrumented tests that refer to removed layouts, ids or classes.

Out of scope and unchanged: the scene, look, sound, NFC tag and project lists and every other screen; the project screen's own toolbar overflow menu, which other lists use too; the shared list layouts used by other lists; the shared backpack storage, the item controllers, the common activity base, the project and backpack data model, and the way projects and the backpack are stored.

## Behavior to keep

### Entry points

- The classes that host the backpack screen, the Actors and Objects page and the object list keep their names and packages, and the launch parameters other code uses to open them keep their names and values. Every screen that opens the backpack today still opens it on the same category.

### Object list

- The background is always the first row, followed by the headline "Actors and objects". It can not be dragged, no row can be placed above it, it has no three-dot button and it never takes part in a selection mode.
- Outside the selection modes, tapping the background, a plain object or a group member opens that entry's scripts. Tapping a group's row expands or collapses the group, in a selection mode as well; its arrow points right when collapsed and down when expanded. Groups are collapsed when the project is opened. At all times exactly the members of collapsed groups are hidden, according to the scene's current group structure.
- Long-pressing a row and dragging it reorders the list; groups themselves can not be dragged. An object dropped among a group's members, or onto a group's row while moving down, becomes a member of that group; a member dropped outside its group's members, or onto a group's row while moving up, becomes a plain object.
- The project screen's overflow menu keeps its object list entries Backpack, Copy, Delete, Rename, New group and Show details (Hide details while details are shown).
- Pack, Copy, Delete and Rename on a scene that holds nothing but the background show "There are no items in this list yet. Please add some first." and start no selection mode. When the scene holds exactly one entry besides the background, Copy copies it and Delete deletes it at once, without a selection mode and without asking, and Pack packs it at once; when that single entry is a plain object, Rename opens its rename dialog at once. Otherwise Pack, Copy and Delete start a selection mode.
- Backpack in the overflow menu goes straight to packing while the backpack holds no actors or objects. Once it holds some, Backpack first asks "Your backpack" with the choices Pack and Unpack; Unpack opens the backpack on its actors and objects category.
- Only plain objects and group members are selectable: they alone have check boxes, are counted, and are checked by "Select all". A selection mode's bar shows the mode's name ("Pack", "Copy", "Delete"), then the name and the number of checked rows after each change ("Delete 2"), a check mark announced as "Confirm", and a three-dot button announced as "More options" holding "Select all", which reads "Deselect all" once everything selectable is checked. Tapping a selectable row toggles its check box. Confirming with nothing checked, or pressing Back, leaves the mode and changes nothing.
- Confirming Delete asks first: title "Delete this actor or object?" (or "Delete these actors or objects?"), message "You can't undo this!", buttons Delete and Cancel. Copy appends the copies at the end of the list under unique names. Packing copies the chosen objects into the backpack, stores each of them right away, then opens the backpack on its actors and objects category. Each finished action shows its message, for example "Deleted 2 actors or objects.", "Copied 1 actor or object." or "Backpacked 2 actors or objects.".
- Rename mode hides the background row and shows no check boxes; tapping a plain object or group member opens the rename dialog ("Rename actor or object", hint "Actor or object name"), which starts with the current name. New group opens a dialog titled "New group" with the hint "Group name", prefilled with a default name no entry of the scene uses yet ("Group", or "Group (1)" and so on); confirming adds the new, empty group at the end of the list.
- Both name dialogs check the name against every entry of the current scene, the background included: a name in use shows "This name is already in use, please choose another one." and disables OK, an empty name shows "Please enter a text".
- The three-dot button of a plain object or group member opens a menu with Pack, Copy, Delete, Rename and Add from local; the one of a group offers only Delete and Rename. Delete in a row menu deletes at once, without asking.
- Every way of deleting actors or objects has the same effect on the project as today, including resetting each "Create clone of" brick in the scene that pointed to a deleted object back to cloning itself. Deleting a group turns its members into plain objects where they are.
- Show details adds the line "Bricks: N, looks: N, sounds: N" under the background, every plain object and every group member (groups get none), and the overflow entry then reads Hide details.
- The object list always shows, and acts on, the current scene as it is, including entries added from other screens (the "+" button's dialog, the backpack, the Actors and Objects page) by the time the user is back on the list.

### Backpack

- The backpack opens on the category its caller asks for, under the title "Your backpack" with an up arrow that closes it; Back closes it too.
- Its overflow menu offers Unpack, Delete and, in every category but scripts, Show details or Hide details. Tapping an item opens a dialog titled with the item's name with the choices Unpack and Delete; the item's three-dot button opens a menu with Unpack and Delete.
- Unpack and Delete in the overflow menu start a selection mode whose bar shows "Unpack" or "Delete", then the name and the number of checked items ("Unpack 2"), and the "Confirm" check mark; a category without items shows "There are no items in this list yet. Please add some first." instead.
- Unpacking puts copies of the chosen items where they belong today (scenes into the project, actors and objects into the current scene under unique names, looks, sounds and scripts into the current object), shows its message (for example "Unpacked 1 look."), and closes the backpack. Unpacking a script group adds its scripts, its own bricks, and its variables and lists with the scope they had when packed: what was local to the packed object becomes local to the current object, what was global stays global to the project.
- Deleting, from any of its entries, removes the items without asking and shows its message (for example "Deleted 1 look."). Only the most recent deletion can be undone: the Undo action, announced as "Undo", is in the toolbar exactly while such a deletion exists, and it brings back exactly that deletion's items in their old places, as usable as before, and shows "Last delete was successfully undone". A deletion becomes final when another deletion is made or when the backpack screen goes out of sight; a final deletion removes its items' files from the backpack's storage and can no longer be undone.
- The backpack is stored right away after every deletion and every undo, and every other screen that reads the backpack sees that stored content.
- If Android recreates the backpack screen (after a configuration change such as switching dark mode or the display language, or when the app's process was killed while the backpack was in the background), the backpack closes instead of coming back, as it does today.

### Shared settings

- Each Show details setting stays in the preference it uses today, so it survives leaving the project and is shared between a list screen and the matching backpack category (the object list with the actors and objects category).

### Actors and Objects page

- The page is titled "Actors and Objects" and lists the ready-made actors and objects with their thumbnails and names, without check boxes, three-dot buttons or an options menu. Tapping one adds a copy to the current scene under a unique name, shows "Unpacked 1 actor or object.", and closes the page.

### Look and labels

- The object list (all row kinds, collapsed and expanded groups, with and without details, in each selection mode, with its dialogs and row menus), every backpack category (with and without details, with and without Undo, with its item dialog) and the Actors and Objects page look as they do today in the app's own dark blue theme: same content, order, wording, icons, drag handles, check boxes, thumbnails and colors, including the menus' item icons, the backpack's light blue toolbar and the project screen's round play and "+" buttons. Small differences in spacing, fonts, ripples and animations are fine.
- Controls keep the accessibility labels they are announced with today, and every row's three-dot button, a group's included, is announced as "Settings".

## Constraints

The project must build offline. Use only the dependencies in the environment's Gradle cache; besides what the project already uses, these are the Compose libraries named above and the artifacts managed by that BOM (runtime, UI, foundation, Material 3, Material icons, tooling, UI test). Keep the toolchain and the app's identity as they are; libraries that already resolve keep their versions, except where the Compose libraries require a newer one.

The instrumented test sources must keep compiling: update the existing instrumented tests that refer to removed layouts, ids or classes instead of deleting them.

- Inside the migrated screens no View-based list, adapter, drag and drop touch helper, platform action mode or popup menu is left, and the backpack and the Actors and Objects page inflate no XML menu of their own. Embedding a View-based list, an old row layout or any other View-based UI inside Compose (or Compose inside an old list) is not a migration, and neither is keeping the old adapters under new names as hidden state holders.
- The object list no longer builds on the base it shares with the other list screens. That base only loses its object list special cases and behaves exactly as before for every other list.
- The shared manager that holds and stores the backpack's contents, the existing controllers that copy, delete, pack and unpack scenes, objects, looks, sounds, scripts and bricks, the common activity base, and the project and backpack model classes stay unchanged; the new screens use them as they are. The backpack's stored form, the project files and the preference keys stay the same.
- Keep the app's existing strings and plurals for every text these screens show, so the wording and its translations stay the same.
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
- Within the scope, no code may keep using XML views.
- Within the scope, do not leave behind resources that only the XML views code used.
- Do not look for the solution in the project's upstream repository, its other branches, forks or released source archives; work only from this checkout.
