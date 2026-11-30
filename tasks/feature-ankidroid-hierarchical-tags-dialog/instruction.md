# Tags dialog: show "::" hierarchical tags as a collapsible tree

Anki users organise tags hierarchically with "::" as the separator ("lang::en::verbs", "lang::fr", "school::math").
AnkiDroid's tags dialog — used to edit a note's tags from the note editor and from the reviewer, to edit the tags of
several notes at once in the card browser, to filter the card browser by tag and to pick tags for a custom study
session — still lists every tag as one flat row carrying its full name. Make the dialog show these tags as an
expandable/collapsible tree, in every one of these uses.

The code is in /workspace/testbed (a single commit, no history). Build it offline with the Gradle wrapper (see the
environment notes you were given); there is no network access. The original project tests are not supplied in this
workspace; you may write your own tests, but test files you add are not kept for grading.

## The tree

- A child tag is shown under its parent tag, and the user can expand or collapse any tag that has children. If only
  descendants of a tag exist (for example only "lang::en"), the dialog adds the missing ancestor ("lang") as their
  parent. Such an auto-created ancestor exists only for browsing and selecting.
- Each row shows only the tag's own name (the part after the last "::"). The visible rows of a tag's descendants come
  right after that tag's row, before the next row that is not one of its descendants. Siblings keep today's order:
  checked and partially-checked tags first, then the rest, each group alphabetical ignoring case. A collection without
  any "::" looks and behaves exactly as before.
- When the dialog opens, every checked or partially-checked tag is visible (all of its ancestors are expanded).
  Collapsing a tag hides all of its descendants; expanding or collapsing never changes whether any tag is checked.
- A row whose tag has children shows its own expand/collapse control, separate from the tag's name and checkbox:
  tapping it expands or collapses that row without toggling the tag, while tapping the row itself toggles the tag as
  today. Rows without children do not show this control, and nothing else in a row is separately tappable. The list
  holds exactly one row per tag currently shown; a tag hidden by a collapsed ancestor or by the search is not a row at
  all. Every row's content description (its accessibility label) is the tag's full name, for example
  "lang::en::verbs", auto-created ancestors included.

## Checked, partially checked, unchecked

- A tag that is not checked itself, that the user has not clicked in this dialog, and that has at least one checked or
  partially-checked descendant is shown partially checked.
- Any tag shown partially checked — whether only some of the selected notes have it, or it is an ancestor shown that
  way by the rule above — is treated on confirm as "leave each note as it is": notes that already had it keep it,
  notes that did not have it do not get it.
- Clicking a row shown partially checked makes that tag checked; from then on, clicks toggle it between checked and
  unchecked, and the row always shows the state the user chose. Checking or unchecking a tag never changes the checked
  state of any other tag; ancestors only update how they are displayed.
- An auto-created ancestor the user does not check is never added to any note, whether in single-note editing from
  the reviewer or the note editor or in multi-note editing from the card browser. If the user checks it, or adds a tag
  with the same name, it is written like any other tag.

For example, in the card browser with several notes selected, a parent tag that only some of them have opens
partially checked while one of its children is checked. The user clicks the parent twice (checked, then unchecked).
It must keep showing unchecked — not partially checked — while the user collapses and re-expands it, searches and
clears the search, and toggles its child; confirming removes it from every selected note, while partially-checked
tags the user left alone stay only on the notes that had them.

## "Check/uncheck all tags"

It applies only to real tags: the tags the dialog was opened with and the tags added in this dialog, including those
currently hidden by the search or by collapsed parents. When every real tag is checked, a press unchecks every tag;
otherwise a press checks every real tag, which also resolves every partially-checked real tag, and never checks an
auto-created ancestor. The press is decided by the current state, not by how many times it was pressed before: if the
user unchecks one tag after checking all, the next press checks all real tags again. In multi-note editing, unchecking
all and confirming removes every tag from every selected note.

## Search and adding tags

- Typing in the dialog's search field shows the matching tags (case-insensitive substring of the full tag name, as
  today) together with their ancestor path, expanding ancestors as needed so every match is visible. Clicking any
  visible row changes exactly the tag that row shows, never a hidden tag.
- After a hierarchical tag is added (for example "lang::de::nouns"), it is checked and visible in the tree; missing
  ancestors are created and expanded. Ancestors created this way are auto-created ones: in the reviewer, adding
  "lang::de::nouns" and confirming without checking "lang" or "lang::de" adds "lang::de::nouns" to the note but
  neither ancestor; also adding "lang" by name adds "lang" as well.
- The list stays consistent with what is in the search field. Adding the typed search text (search open with text,
  toolbar "Add tag") adds that tag and clears the search, so the whole tree is shown again. Adding through the
  "Add tag" input dialog keeps the current search text, and the list keeps showing what matches it.

## Behaviour that must not change

- Single-note editing (reviewer, note editor): after confirming, the note's tags are exactly the tags the user left
  checked — nothing the user did not uncheck is lost, nothing the user did not check is added.
- Multi-note editing (card browser with several notes selected): a tag only some of the selected notes have is shown
  partially checked; a checked tag ends up on every selected note; an unchecked tag is removed from every selected note.
- Tags are case-insensitive (adding "TAG" when "tag" exists selects the existing tag, with the existing "Existing tag"
  feedback); spaces cannot be typed in tag names. The empty-collection message, the snackbar feedback after adding, the
  toolbar (search, add, check/uncheck all), the title and buttons, and the "all / new / due cards" option of the filter
  and custom-study variants stay as they are.
- As today, the dialog stays open when the screen showing it is recreated (for example on rotation) and keeps its
  search text, with the list showing what matches it; the rules of this task apply to the recreated dialog as well.
- How screens open the dialog and receive its result, and how the card browser, note editor, reviewer, browser tag
  filter and custom study handle that result, are unchanged; this change is confined to the tags dialog itself.
  Searching the card browser with "tag:" is out of scope.
- The existing public interfaces of the tags dialog and its supporting pieces keep compiling for current callers and
  for the original tests: the dialog itself (both ways of creating it for single-note and multi-note editing, and its
  method for adding a tag by name, which keeps behaving exactly like adding through the "Add tag" input dialog), its
  result listener and dialog factory, the tag list model, the list adapter including its row test accessors, and the
  tri-state checkbox. The dialog keeps its existing tag list, its toolbar items (the search stays a collapsible search
  field in the toolbar) and its row parts — the row's tap area, the name text and the tri-state checkbox, whose state
  shows checked, unchecked or partially checked.

## Constraints

- Do not change the build toolchain, the SDK levels, the application ID or any library version;
  grading builds offline from the dependency cache already in the environment.
- The app (play flavour, debug build) must build offline, and the original unit tests restored for grading must
  compile and pass unchanged, except
  `TagsListTest.test_sort_will_not_call_collectionsSort`: its static-mock implementation check is replaced by
  an equivalent behavior check on Android API 21 and API 29. Using the real APK, grading creates a note with
  flat tags, opens the note editor's tag dialog, verifies checked tags first and alphabetical order within
  both groups, changes the selection, confirms and reopens the dialog. This must preserve the selected tags,
  produce the updated order, and avoid crashes on both supported Android versions. The two Android runs form
  one regression check with the same 0.95 multiplier as the replaced test.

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
