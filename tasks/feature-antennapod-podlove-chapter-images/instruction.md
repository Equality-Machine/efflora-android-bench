# Show Podlove chapter images in the chapter list and on the player cover page

AntennaPod 1.8.1 lives in /workspace/testbed (a single commit, no history). It is a Java project with two Gradle modules, each with a free and a play flavor.

Many podcasts publish chapter marks in their feed as Podlove Simple Chapters (namespace `http://podlove.org/simple-chapters`), and a chapter may carry an image:

```xml
<psc:chapters version="1.2">
  <psc:chapter start="00:00:00" title="Intro" href="https://example.com/intro" image="https://example.com/intro.jpg"/>
  <psc:chapter start="00:05:00" title="News"/>
</psc:chapters>
```

AntennaPod already imports the start time, title and link of these chapters, stores them with the episode, lists them on the player's chapter page and highlights the chapter that is playing. It ignores the `image` attribute: the chapter list is text only, and the player's cover page always shows the episode cover, whatever chapter is playing. Add chapter images.

## What to build

- **Import.** A Podlove chapter with an `image` attribute records that image address as given; a chapter without one has no image. Everything else about importing chapters (start times, titles, links, the number of chapters, chapters with or without `href`, an empty `<psc:chapters/>` element, chapters read from media files) stays exactly as today.
- **Storage.** Chapter images are saved together with the chapters, for every kind of chapter the app stores: chapters from the feed and chapters read from a media file's ID3 tags or Vorbis comments. Whenever chapters are read back from the database, including after the app restarts or the system ends its process, every chapter has the same image as before (and a chapter without image still has none); its kind, start time, title and link are kept too. Users upgrading from the current version keep the chapters they had stored (reading them does not crash) and can save and read chapters with images; their existing database is upgraded when the new version opens it.
- **Refresh.** For an episode that is already stored and whose chapters came from the feed's Podlove chapters, every refresh of the subscription updates each stored chapter's image from the feed chapter with exactly the same start time: the image is added, replaced or removed accordingly, and a stored chapter with no feed chapter at its start time keeps its image. Episodes stored before the upgrade therefore get chapter images on their next refresh. A refresh never replaces, adds, removes or duplicates chapters of a stored episode that already has chapters or changes their start times and order (a start time that is new in the feed does not become a chapter), and chapters read from the media file are not affected by images in the feed. Episodes are matched to stored ones as today; whether a refresh also updates the titles or links of stored chapters is up to you.
- **Chapter list.** On the player's chapter list, the row of a chapter that has an image shows a thumbnail of that chapter's image. The row of a chapter without image shows no picture at all (no placeholder) and never the image of another chapter, also after the list has been scrolled back and forth. When none of the episode's chapters has an image, the list looks exactly as today, with no empty image space in any row.
- **Cover page.** The player's cover page shows the image of the current chapter as its cover picture; it shows the episode cover (what it shows today) when the current chapter has no image, the playback position is before the first chapter, or the episode has no chapters.
  - The current episode is the one the player reports: the episode that is playing or, when no playback is running, the last played one. The current chapter is chosen exactly like the highlighted row of the chapter list: the last chapter whose start time is not after the playback position, and none while the position is before the first chapter.
  - The cover changes whenever the position crosses a chapter boundary, forwards or backwards, including jumps such as a chapter's play button in the chapter list. If the cover page is already open while the episode's chapters are still being loaded, it switches to the current chapter's image once they are available, without leaving the page. When the player screen is recreated (for example rotated), the cover page still shows the image it should show and is never left blank. A position update that arrives before the cover page knows the current episode must not crash it or show another episode's image.
  - The screen learns about position changes, a switch to another episode, and chapters that finished loading after playback started from what the player already reports: its regular position updates and its existing announcements of those two events. Do not rely on new announcements from the playback service.
- **Images that cannot be shown.** When the current chapter's image cannot be loaded (the address is broken, the server is unreachable, or the download is blocked by the setting below), the cover page shows the episode cover, never a blank cover or the image of a previous chapter. Moving on to a chapter whose image loads shows that image again.
- **Image download setting.** Chapter images, in the list and on the cover page, obey the existing "Cover images" option of the "Mobile Updates" setting (network settings): on a metered network where it is not allowed, no chapter image is requested from the network; once it is allowed, or on a non-metered network, chapter images load and show normally. As for the app's other images, the setting and the network type at the moment an image is loaded are what count.
- **Display.** Thumbnails and the cover show the whole image scaled to fit, as the episode cover is shown today, never cropped. Animations between images are allowed, but the view must settle on the image it should show.

## Situations that must come out right

- **Player opened with no playback running.** After the app was started again, the user opens the player without starting playback. The playback position is then the position stored for the last played episode, the same position the player screen shows: the cover page shows the image of the chapter at that position, and the chapter list highlights that same chapter.
- **Refresh while the player is open.** With the player screen open, a refresh adds, replaces and removes some of the episode's chapter images. Whenever the player screen is shown again (after leaving and returning to it, after a rotation, or when it is opened again), the cover page and the chapter list show the chapters as they are stored at that moment: rows gain, change or lose their thumbnails, and a cover whose chapter lost its image goes back to the episode cover. Whether a page that stays open during the refresh changes immediately is up to you.
- **Switching episodes.** The cover page always belongs to the episode that is playing. When playback switches to another episode (including the queue starting the next episode automatically), it shows what the new episode should show (its current chapter's image or its episode cover) and nothing of the previous episode remains, even when both episodes are at the same chapter number or both have no chapters. This still holds after the screen is then rotated, and later jumps in the new episode keep changing the cover.

## Interface

- The chapter model gets a public `getImageUrl()` (the chapter's image address, `null` when it has no image) and a public `setImageUrl(String)`; both work for every kind of chapter.
- The thumbnail in a chapter list row is an image view with the id `imgvCover`.

## Everything else stays as it is

- The existing entry points for importing, saving, reading and refreshing chapters, the existing ways of creating a chapter (which create a chapter without image), the player screen with its cover page and chapter list, and the chapter list's creation, row views (with their existing view ids) and play-button callback keep their names and signatures; you may add new ones.
- The chapter list keeps its rows (start time, title, link, duration), its play button works as today, and the current chapter is highlighted as the position moves.
- The cover page keeps showing the podcast and episode titles and toggles play/pause when the cover is tapped; episodes without chapters look exactly as today.

## Constraints

- Keep the toolchain and the build configuration: Gradle 5.6.3 wrapper, Android Gradle Plugin 3.5.0, compile and target SDK 28, min SDK 16, Java 8 source level, application ID, version, both flavors, and every existing library and version. Do not change the Gradle build, settings or properties files; everything needed (including the JVM test stack) is already set up. There is no network access: builds run offline with the dependencies cached in the environment.
- Keep the database file, its existing tables and columns, and existing preference keys; existing users' data must keep working.
- The project's original tests are not supplied in the development workspace; you may write your own JVM unit tests for either module. The debug app and the original tests restored for grading must compile and pass. Keep the start's JVM test support working (resetting the database between tests, and an application start-up that tolerates several Robolectric test cases in one process).
- Production code must not detect or special-case tests.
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
- Do not look for the solution in the project's upstream repository, its other branches, forks or released source archives; work only from this checkout.
