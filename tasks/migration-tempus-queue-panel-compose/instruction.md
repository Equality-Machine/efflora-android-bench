# Move the player's play queue panel to Jetpack Compose and drop the vertical pager

Tempus (a Subsonic and Navidrome music client, one Gradle app module) shows the expanded player as a vertical pager: the player controls, and below them the View-based play queue. On the queue, a downward swipe is contested between scrolling the list, flipping back to the controls and collapsing the player sheet.

Rebuild the queue panel in Jetpack Compose and remove the vertical pager. The queue opens from the existing queue button on the player controls page. Apart from no longer being able to swipe vertically between the controls and the queue, everything the user sees and does stays the same.

## Scope

- The whole queue panel (list, rows, reordering, swipe-to-remove, action menu) becomes Compose UI written in new Kotlin source files and hosted inside the existing player sheet. The player sheet hosts the controls page directly and shows the queue panel when the queue button is pressed. The player body layout and the player sheet itself no longer contain or refer to any pager; the horizontal cover/lyrics pager inside the controls page is not part of this change and stays.
- The old View-based queue is removed, not wrapped or kept as a fallback: delete the files of its page, its list adapter, its page layout and row layout, of the vertical pager's page adapter, and of the nested-scrolling wrapper only the queue page used. Nothing new takes over their names, and no code, layout or resource of the app refers to them or to the vertical pager any more — including their view IDs, their generated view bindings and the player sheet's operation for switching the vertical pager's dragging on and off.
- Source files you add must not embed Android Views in Compose or touch the layout inflater in any way (no inflating layouts, no inflater parameters), and neither they nor the player sheet may use the View list widget, its item-touch helper or its linear layout manager, or the Material floating action button.
- The panel's user-facing texts are string resources in the app's default (English) strings, keeping the existing resource names, the exact English wording of today and the existing translations. This includes the texts that are hard-coded today: "Queue is empty", "Queue loaded", "No saved queue found", "All songs already downloaded", "Download service unavailable." and the menu button description "Toggle FAB Action menu".
- Add nothing new (no queue summary header, no overflow menu, no haptic feedback, no new animations). The only allowed addition is at most one control in the panel that returns from the queue to the player controls.

## Required behaviour

### Opening, closing and gestures

1. The queue button on the controls page opens the queue panel scrolled so that the current track's row is visible. While the queue is open, the player controls are not shown and can be reached neither by touch nor by a screen reader.
2. Every collapse of the player sheet, whatever causes it, dismisses the queue panel and returns the controls page to the cover (not the lyrics); an expanded player always starts on the controls.
3. The queue opens only from its button: no swipe on the controls page (cover or lyrics) opens it, and lyrics keep scrolling as today. Inside the panel, a vertical drag on the list belongs to the list whenever the list can still scroll in that direction: it scrolls the list and neither moves the sheet nor leaves the queue. Only when the list is at its top may a downward drag collapse the player as elsewhere, or do nothing.
4. The mini player's play/pause and next buttons, locally and during a LAN remote session, and the switching between cover and lyrics keep working exactly as today.

### Rows

5. Each row shows the track's cover art, title, today's subtitle (artist, duration and audio quality in the app's existing subtitle format) and the drag handle icon at its end.
6. The downloaded badge appears exactly when the track is downloaded under the current download setting: known to the app's download manager with the app's own downloads, or present in the user's custom download folder when one is chosen.
7. With the "Show item rating" preference on, starred tracks show a favorite heart and tracks with a user rating show five small stars (filled up to the rating, outlined after it); with it off, neither is shown.
8. Only the current track's row shows the current-track indicator: a play/pause symbol over a darkened cover, the pause symbol while the track is playing and the play symbol otherwise. A track listed more than once may be marked on every copy; whichever rows are marked, row taps (item 11) must treat exactly those rows as current.
9. Rows before the current track are dimmed (title, subtitle and rating at 20% opacity); the current row and the rows after it are not. Dimming and indicators always reflect the current track and play state of the moment, whatever changed them and from wherever, without reopening or scrolling the panel. The list has enough bottom padding that the last row can be scrolled clear of the navigation bar.
10. "Playing" means what the app's song lists already use: the player is ready and set to play. That notion stays unchanged for the rest of the app.

### Taps

11. Tapping a row that shows the current-track indicator toggles play/pause (pause when playing, play otherwise). Tapping any other row jumps to that row's position in the queue and plays it.

### LAN remote sessions

12. While a LAN remote session is active, the panel represents the receiver: it lists the receiver's queue, and the receiver's reported current index and play state define the current track and the indicator; local player events do not affect them. Taps go to the receiver (on the current row, pause if the receiver reports it is set to play, play otherwise; on another row, ask it to jump to that position) and leave the local player alone.
13. Changes to the local queue keep being followed during a session, though not shown. When the session ends, the panel shows the local queue as it is at that moment, with its current track marked.
14. During a session, reordering, swipe-to-remove, shuffle and clearing go to the receiver through the app's existing remote editing path, which accepts an edit only if it was made on the receiver queue the receiver currently has; the local player and the local saved queue are never touched. The panel always shows the receiver queue the app last loaded: a refused edit leaves no trace in the rows, and a newly loaded receiver queue replaces what is shown.

### Editing the local queue

15. After every local edit — reorder, remove, shuffle, clear — the player's queue, the panel and the saved queue hold the same tracks in the same order, and the queue the app restores after a restart is the one the user last saw.
16. Reorder: long-pressing anywhere on a row and dragging moves it; while dragging, only the list moves. On release the move is committed once, from the row's original position to its final position.
17. Swiping a row to the left removes it. The current track and the last remaining track cannot be removed: the swiped row returns to its place and nothing changes.

### The action menu

18. A round button at the bottom end of the panel, described as "Toggle FAB Action menu", opens and closes the menu. The open menu lists, top to bottom: "Save Queue to Playlist", "Clean play queue", "Download all", "Load Queue" (only when synchronization is enabled in the settings; otherwise it does not exist) and "Shuffle".
19. Every action, whatever its outcome and however long it takes, leaves the menu closed exactly once; the menu never reopens by itself.
20. "Shuffle" randomly reorders only the tracks after the current one; the current track and the ones before it keep their positions.
21. "Clean play queue" removes every track after the current one.
22. "Save Queue to Playlist" opens the existing playlist chooser with all tracks shown in the panel; with an empty queue it shows "Queue is empty" instead.
23. "Download all": with an empty queue it shows "Queue is empty". With the app's own downloads it hands every track to the download manager and shows the existing "Downloading N songs" plural message, or "Download service unavailable." when the download manager cannot be reached. With a custom download folder it downloads only the tracks not already in that folder and shows the same message with their number, or "All songs already downloaded" when there are none.
24. "Load Queue" fetches the queue saved on the server, starts it at the server's current track and shows "Queue loaded", or "No saved queue found" when the server has none.

### Looks

25. The queue panel looks as it does today — rows with and without the indicator, dimmed rows, downloaded, favorite and rated rows, the menu closed and open, in light and dark theme: same content, order, icons, wording and colors. Small differences in spacing, fonts, elevation, ripple or animations are fine, as is the optional return control. The player controls page looks as it does today.

## Accessibility contract

- Each row is one accessibility element whose text contains the track's title and subtitle; it is clickable (as in item 11) and supports the long-press drag and the left swipe.
- A row showing the current-track indicator has the state description "Playing" while its track counts as playing and "Paused" otherwise, even if it is also dimmed. Any other dimmed row has the state description "Played". Remaining rows have none.
- Inside a row, the downloaded badge is described as "Downloaded", the favorite heart as "Favorite" and the star rating as "N of 5 stars" (for example "4 of 5 stars").
- The menu button is described as "Toggle FAB Action menu"; each action is reachable by its label.

## Constraints

- Toolchain and versions stay as they are: Gradle 9.8.0, AGP 9.2.1, Kotlin 2.2.20 with the Compose compiler plugin, compile and target SDK 37, minimum SDK 24, build tools 36.1.0, Java toolchain 21, the application IDs and every existing library version. The build is offline; besides Compose (BOM 2026.08.00 with runtime, ui, ui-graphics, foundation, material3 and runtime-livedata), it already provides a Compose reorderable-list library and Glide's Compose integration.
- Data and interfaces stay as they are: the saved-queue table (columns and meaning), all preference keys, the public operations of the app's shared queue-editing and playback helpers and of the playback state the song lists observe (and what they publish), and the LAN remote session's behaviour. The player sheet keeps its existing fragment registration and its public operations to reset on collapse, open the queue, show the cover and show the lyrics, with the same meaning.
- Both app flavors build in debug, and the existing unit tests still pass.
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
- Within the scope, no code may keep using View-based UI.
- Within the scope, do not leave behind resources that only the View-based UI code used.
- Do not look for the solution in the project's upstream repository, its other branches, forks or released source archives; work only from this checkout.
