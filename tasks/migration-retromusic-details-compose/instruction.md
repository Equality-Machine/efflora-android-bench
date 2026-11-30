# Move the album and artist screens to Jetpack Compose

Retro Music Player opens an **album screen** when you tap an album anywhere in the library, and an **artist screen** when you tap an artist (by artist, or by album artist when the library is grouped that way). Both are still built from XML layouts, RecyclerView adapters and Material views. Two things users notice: pick a sort order on one of these screens and then switch the system dark mode (the activity is recreated) — the list jumps back to the old order while the sort menu still shows the new choice. And long-press a few songs to select them, then switch dark mode or come back after Android has reclaimed the app in the background — the selection and its bar are gone.

We want both screens drawn by Compose, and a screen that is recreated, or restored after the process was killed, must come back with the order the user picked and the same selection (with its selection bar). The project is in `/workspace/testbed` (a single commit, no history).

## Scope

- Everything below the top bar of the album screen and of both artist screens is drawn by Compose: the cover, the artist picture, the title and subtitle, **Play all** / **Shuffle**, the song list with its rows, the albums row, **More from …**, the **About …** / **Biography** text and the **Listeners** / **Scrobbles** figures. The top bar with its menu may stay a toolbar.
- `fragment_album_details.xml`, `fragment_album_content.xml`, `fragment_artist_details.xml` and `fragment_artist_content.xml` (every variant) are deleted, and these screens no longer use a RecyclerView or the song and album adapters. Hosting old layouts or views in `AndroidView` does not count as moving them.
- The other screens, the adapters, menus and dialogs they share (song menu, selection actions, Add to playlist, Delete, Details, tag editors), the navigation destinations and their argument names, and `MainActivity` stay as they are and keep working.

## Everything else stays as it is now

- The album subtitle reads artist • year • total length (artist • total length when the album has no year); the artist subtitle reads albums • songs • total length. Section titles, plurals and number formats are the ones the app uses today.
- Song rows show the track number (or `-`), the title and the length, and open the same song menu from their menu button. Tapping a row plays the list from that song in the order shown; **Play all** plays it from the top in the order shown, and **Shuffle** plays the same songs with shuffle on.
- **Play all** is outlined and **Shuffle** is filled, both tinted with the colour taken from the screen's big picture (the album cover, or the artist picture on the artist screens), as today.
- **More from …** appears only when the artist has other albums; tapping an album card or the artist picture opens that album or artist.
- The album screen's **Sort order** offers Ascending, Descending, Track number and Song duration with the current one checked; the artist screen's sort buttons for songs (Ascending, Descending, Album, Year, Song duration) and albums (Ascending, Descending, Year ascending, Year descending) work the same way. A choice reorders the list at once and is remembered as it is today.
- The top bar keeps its actions where they are today: on the album screen **Sort order** and **Tag editor** as icons and the rest in the overflow menu; on the artist screens everything in the overflow menu.
- Long-pressing a song or an album card starts the same selection mode: a bar shows how many items are selected in the same words as today ("2 selected") and offers the same actions, tapping toggles items, **Select all** selects the whole list, and Back ends the selection.
- The **About …** and **Biography** texts start collapsed to four lines and expand or collapse when tapped; **Listeners** and **Scrobbles** use the same short number format.
- An album with no songs left closes its screen, as today.

## Constraints

- This is a UI and state change only. Keep the Kotlin, AGP and Gradle versions, `compileSdk`/`targetSdk` 36, `minSdk` 24, the application id, the Room schema and version, the preference keys and the versions of the libraries already in the build (both `normal` and `fdroid` debug builds). If you change a shared data class, existing callers must keep compiling unchanged.
- Compose is already set up (Compose BOM 2025.06.01 with Material 3, `activity-compose` 1.8.2 and the lifecycle Compose integrations). The verifier builds offline from the dependency cache in this environment, so anything you download only into your own cache is not available to it.
- `./gradlew :app:assembleNormalDebug :app:assembleFdroidDebug` must stay green. Do not meet any requirement by editing build outputs or post-processing bytecode.
- The verifier adds its own unit tests under `app/src/test` and runs them with any existing tests as they are; do not change how Gradle selects or runs unit tests.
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
- Within the scope, no code may keep using XML layouts and RecyclerView.
- Within the scope, do not leave behind resources that only the XML layouts and RecyclerView code used.
- Do not look for the solution in the project's upstream repository, its other branches, forks or released source archives; work only from this checkout.

## Accessibility contract

Hidden tests drive the screens through visible text and accessibility semantics:

- Icon-only buttons are labelled: the top bar's **Sort order**, **Tag editor** and **More options**, the artist screen's two sort buttons "Sort order", and each song row's menu button "More options".
- The sort menus mark the current order as selected (or checked).
- The artist picture on the album screen is clickable and labelled with the artist's name.
- Selected songs and albums report themselves as selected; the selection bar's actions are labelled with their names, and its close button is labelled "Done" or "Close".

## Visual check

The album screen (light, dark and landscape), the artist screen and the selection mode are compared semantically with today's screens. Content, structure, colours, theme, shapes, button styles, text case, font weight and the order of rows and sections must match; exact pixel positions, sizes, the typeface and animations may differ.
