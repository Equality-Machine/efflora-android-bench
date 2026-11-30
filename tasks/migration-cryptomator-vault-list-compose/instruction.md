# Move the vault list screen from XML views to Jetpack Compose

## Current state

The vault list is the screen Cryptomator opens on once the welcome flow is done. Its content (the top bar with its overflow menu, the vault rows with drag reordering, the empty-list hint, the sale promo banner and the floating add button), the "Add to Cryptomator" sheet, the vault settings sheet, and the "Rename vault", remove confirmation and "Recovery key" dialogs are all drawn with Android XML views. The unlock screen's "Show recovery key" flow ends in the same view-based recovery key dialog. The project does not use Jetpack Compose anywhere yet.

The checkout is a single commit with no history. The app is built and run in its lite flavor (debug build).

## Goal

Rebuild this UI with Jetpack Compose (Material 3) and remove the view-based implementation it replaces.

- The vault list content (the top bar with its overflow menu, the vault rows with drag reordering, the empty-list hint, the sale promo banner, the add button), the add sheet, the vault settings sheet, and the rename vault, remove vault and recovery key dialogs are Compose UI. The unlock screen's "Show recovery key" flow shows the same Compose recovery key dialog.
- The view-based layouts, the menu and the classes that only drew this UI are deleted: the list screen layout and the row layout, the empty-list hint and promo banner layouts, the layouts of both sheets and of the remove and recovery key dialogs, the overflow menu resource, the list adapter and its drag helper, and the view-based classes of both sheets and of the rename, remove and recovery key dialogs. Nothing in the app's production or test sources refers to them or to their generated view bindings any more.
- Compose comes in at these versions: the Kotlin Compose compiler Gradle plugin 2.4.21 and the Compose BOM 2026.09.00 (Compose 1.12.1, Material 3 1.4.0), together with the Compose integrations for activities 1.8.2, for the lifecycle runtime and view models 2.11.0 and for fragments 1.9.1, and UI tooling for previews. Adding them moves the app's Activity library to 1.8.2, the Lifecycle libraries to 2.11.0, Emoji2 to 1.4.0 and Window to 1.5.0; that is expected.
- Icon-only controls get spoken labels: the open-lock icon on an unlocked vault's row reads "Lock", each row's settings button reads "Vault settings", the add button reads "Add vault", the top bar's overflow button reads "More options" and the banner's close button reads "Dismiss".

## Scope

In scope: the vault list screen and the sheets and dialogs named above; the list's host fragment, which may stay as a host of the Compose content or go away, as long as the screen's password migration for old CBC vaults can still show its biometric prompt; the screen's callback interface; the dependency injection of the removed classes; the build files that bring in Compose; and, on the unlock screen, only the place that shows the recovery key dialog.

Out of scope, with no change in behavior or API: the vault list's presenter and the view interface it drives, the unlock screen's presenter, the generated intents and the code generator, licensing and flavor logic, the shared base activity, every other screen and dialog (welcome, unlock and password prompts, change password, CBC migration, startup prompts, progress dialogs, the obscured-app notice, settings), the database and the preferences.

## Behavior to keep

Everything the user sees and does on these screens stays as it is today. Where a detail (wording, launched screen, saved data) is not spelled out below, the current app is the reference.

### List and rows

- Each row shows the vault's cloud icon, its name and its path, the open-lock icon only while the vault is unlocked, and a settings button; rows are listed in the saved vault order. Tapping a row opens the vault: a locked vault asks for its password on the unlock screen, an unlocked vault opens its files directly. Tapping the open-lock icon locks the vault.
- Every row shows the current state of its vault, and each vault appears in the list exactly once: locking, renaming or adding a vault updates that vault's own row in its place instead of adding another one. A renamed vault shows its new name and path as locked (renaming locks an unlocked vault).
- The list reloads every time the screen resumes and every time its window regains focus.
- The hint "Tap here to create a new vault" is shown exactly when the list has no vault, and it follows every change to the list at once, without waiting for another load.
- Long-pressing a row and dragging it up or down moves it. When the finger is lifted the new order is saved once, as one move from the position where the drag started to the position where it ended, counting vault rows only. The saved order is the order the list shows from then on, also after the app restarts.

### Sheets and dialogs

- The add button opens the "Add to Cryptomator" sheet with "Create new vault" and "Add existing vault". Choosing an option starts that flow and does not close the sheet by itself.
- "Create new vault" needs write access: without a license or a running trial it opens the license check screen and does not start the creation flow. "Add existing vault" never asks for a license.
- The screen shows at most one of the add sheet, the progress dialog, the rename dialog and the recovery key dialog at a time: showing one replaces the other. When an add flow comes back to the list, its progress dialog closes once the vault is in the list.
- After a new vault is created, its recovery key dialog is shown alone on screen; the steps that finish the creation do not cover, replace or close it.
- The row's settings button opens the vault settings sheet: a header with the vault's highlighted cloud icon, name and path, then "Lock" (only while the vault is unlocked), "Change password", "Show recovery key", "Rename" and "Remove". Choosing an option closes the sheet and performs it.
- "Rename" opens the "Rename vault" dialog with the current name filled in. Its "Rename" button is disabled while the name is empty or contains characters a name can't have, which shows "Can't contain special characters.". The dialog shows the rename's progress and errors; only a successful rename closes it and changes the vault's row.
- "Remove" opens a confirmation titled with the vault's name that says "Are you sure you want to remove this vault?" and "This action will only remove the vault from this list and not delete it physically.", with "Delete" and "Cancel". Only "Delete" removes the vault from the list.
- The "Recovery key" dialog shows the description naming the vault, the key in a monospace box and the hint to keep it somewhere very secure, with "Copy" and "OK". "Copy" puts the key on the clipboard marked as sensitive content (below Android 13 it also shows "Recovery key copied"). Only "OK" or Back closes the dialog; the list then stays open, and from the unlock screen the flow ends as it does today.
- While the recovery key dialog is shown, the screen orientation is locked to the current one; when it closes, free rotation is restored. With the secure screen setting on, release builds keep the dialog's window from being captured, as today.

### Banner, top bar, app review

- The sale promo banner shows its existing text with the discount and end date of the promotion the app offers. Tapping it opens the license check screen; its "Dismiss" button hides it and remembers the dismissal until that promotion ends.
- The top bar shows "CRYPTOMATOR"; its overflow menu holds "Settings", which opens the settings screen.
- A pending app review request is only started when the screen resumes with no sheet or dialog of this screen open, and otherwise stays pending. A sheet or dialog counts as open from the moment it is shown until it is closed, including one that came back after the screen was recreated.

### Touch protection and recreation

- With "Block app when obscured" on (the default), the screen ignores touches while another app's window covers it and shows the existing notice, and the dialogs opened from this screen ignore obscured touches too. The setting's current value applies whenever the list is back in front and to every dialog opened after that.
- After rotation or process death, the vault settings sheet and the remove confirmation are still shown for the same vault, and their options still work. The add sheet, the rename dialog and the progress dialog are closed when the screen is recreated, as today.

### Looks

- The vault list, both sheets and the three dialogs look as they do today, with no vault, with locked and unlocked vaults, with the sale banner, and with each sheet and dialog open, in light and dark theme: same content, order, icons, wording and colors. Small differences in spacing, fonts, elevation, ripples or animations are fine.

## Constraints

- The project must build offline: only the dependencies already in the Gradle cache are available, and the Compose versions named above are among them.
- Wrapping the old UI does not count as the migration: no old views or layouts embedded in Compose, no inflating the removed layouts, no view-based list, drag helper or view-based sheet behind this screen, and no old class kept as a fallback or under another name.
- The vault list's presenter and the view interface it drives keep their methods and signatures, and the existing presenter unit tests keep working with them without changes.
- Resources other screens share stay and keep working: the rename dialog layout (the file browser's rename dialog uses it), the shared list layout and floating add button layout that other screens include, and the string and drawable resources that other code still uses. The screen's obscure-aware activity layout with its touch-filtering root view also stays as it is.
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
- Within the scope, no code may keep using XML Views.
- Within the scope, do not leave behind resources that only the XML Views code used.
- Do not look for the solution in the project's upstream repository, its other branches, forks or released source archives; work only from this checkout.
