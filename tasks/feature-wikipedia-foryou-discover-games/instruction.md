# Home → For You: add a Discover module and a Games module

The Wikipedia Android app's Home screen has a For You tab made of modules ("Based on your interests", "Because you read", "Continue reading", "Places of interest", "Random"). Each module is a row of cards with a "More options" menu ("Hide this card" with an Undo snackbar, "Hide module"), and the Home feed settings have a For You modules list with a switch per module.

Two existing features cannot be reached from For You: Discover, the personal recommended reading list that users turn on and configure in Discover settings (today shown only in the Saved tab), and the daily "Which came first?" game (today reachable only through the Games hub in the More menu). Add both to For You as two new modules that take part in everything For You already does.

## Discover module

- The module is titled "Discover" and its content depends on Discover's state:
  - Discover off: a prompt "Discover articles picked just for you" with a "Get started" button that opens the existing Discover onboarding.
  - Discover on and there are recommended articles to show: at most 4 article cards, plus one "See all" card only when there are more than 4 recommended articles. "See all" is always the last card and opens the Discover reading list page. The module also says how often it updates ("Updates daily", "Updates weekly" or "Updates monthly"), following the update frequency chosen in Discover settings.
  - Discover on but nothing to show — which includes Discover being unable to build a list from its current source, such as the interests source with no interests selected: the module is not shown.
- An article card shows the article's title, description, image and summary, and tapping it opens the article. The summary comes from the wiki the article belongs to, regardless of the feed language; recommendations can come from any of the user's languages, so one module can mix wikis.
- The articles are the same "new" recommended articles the Discover reading list page shows, produced by the same generation logic; For You never builds a list of its own. A new list is generated only when the current list does not have enough articles, and then exactly as anywhere else in the app, so the Saved tab's new-list red dot and the "new list" badge on its Discover card appear the same way. Rebuilding the module never sets off repeated generations.
- Only opening the Discover reading list page counts as viewing the list; showing the Discover module in For You never clears the red dot or the badge.
- The module always reflects the current Discover settings (turned on or off, number of articles, source, update frequency) and the current recommended list, without a manual refresh and no matter which part of the app changed them; a settings change takes effect immediately, not when the user leaves Discover settings. Changing the number of articles or the source makes the old list obsolete: the module then shows recommendations newly generated for the new settings.

## Games module

- A language supports games when it is one of the "Which came first?" languages — the same rule that decides whether the More menu shows its Games entry. The Games module is shown only when at least one app language supports games; otherwise there is no Games module and no Games hub entry. This is decided anew every time the module is rebuilt.
- The game's language is the feed language if it supports games, otherwise the first language in the app language list that does.
- The module is titled "Games" and contains today's game card and an entry labelled "All games" that opens the Games hub.
- Today's card shows the same status, worded the same way, as today's card in the Games hub for that language, determined only by that language's game history record for today's date: "Play today's game" when there is no record, "You're on question N." while in progress (N counts from 1), "You scored X/Y on today's game." once completed. It always shows the latest status without a manual refresh.
- Today's card always means today's date: tapping it opens today's game in the card's language and never resumes an older archive game left unfinished.

## Part of For You

- Discover and Games are new kinds of For You module with fixed positions: Discover after Places of interest and before Random, Games last. They are listed in the Home feed settings' For You modules list as "Discover" and "Games" and count like any other module in every module-level rule: hiding and showing them from the settings or from "More options" is one shared state, the "Your feed is empty" all-modules-hidden state appears only when every module including these two is hidden, and the settings screen warns that the For You feed will be empty only when the last of all modules is switched off.
- Every card of the new modules — Discover article cards, "See all" and today's game card — can be hidden and undone like other For You cards. A hidden card disappears immediately, undo puts it back in its original module, hiding one card affects only that card, and a hidden card stays hidden until undone, however the module is rebuilt and also when today's cached For You content is loaded or the Home screen is opened again.
- When the feed language is switched, both modules are rebuilt for the new language (Discover is still shown; Games follows the language rule above). Work still running for a previous language never overwrites the result for the current one.
- A failed request may leave a new module missing for the moment, but the module keeps following later changes and appears again when they arrive. A failure in a new module never breaks the rest of For You.

## Unchanged behaviour

- Places of interest keeps all its current states — the location prompt without location permission or a saved location, the loading placeholder, then the article cards — stays at its usual position in each of them, and is rebuilt when the saved location or the feed language changes.
- The other For You modules keep their content, order and today's per-language cache; the existing empty-feed rules and the Community tab are unchanged.
- The Discover reading list page, the Saved tab's Discover card, "new list" badge and red dot, Discover settings and onboarding, background list generation, the Games hub, the More menu's Games entry and the game itself keep working as they do now.
- Apart from the two new modules and their entries, the For You tab (also its "Your feed is empty" state) and the For You modules list of the Home feed settings look as they do today: same content, order, wording, colors and theme. Exact spacing and fonts may differ.

## How results are observed

Automated JVM (Robolectric) tests drive the existing Home and settings screen logic, preferences, Discover settings, the app language list, the stored recommended pages and the game history, answer network calls through the app's existing test hook, and read the existing For You state. Therefore:

- The new modules are part of the same For You state as the existing modules, and their kinds are new entries of the existing list of For You module types that makes up the settings list; each module identifies itself by its type the same way existing modules do.
- All network requests of the new modules go through the app's existing data client.
- A Discover article card exposes its article as a public read-only property of the app's existing page-title type (the one existing For You article cards carry), with the article's own wiki and with the summary shown on the card stored as that title's summary. Cards that are not article cards ("See all", and any card used for the prompt or for "All games") have no such property; while Discover is off the module has no article card.
- While showing articles, the Discover module exposes the update frequency it displays as a public property of the type Discover settings use for that setting.
- Today's game card is the first card of the Games module and exposes the status it shows as a public property of the game-status type the Games hub uses for today's card (or of the existing game type that wraps such a status), with language, current question, score and total questions as the Games hub derives them for today. No other card of that module has such a property.
- Taps are checked on the Home screen through the screen each tap starts, using that screen's existing launch parameters: today's game with the card's wiki and today's date, the Games hub, the Discover reading list page in its recommended mode, and the Discover onboarding.

## Constraints

- Toolchain and dependencies stay as they are: Gradle 9.6.0, AGP 9.2.1, Kotlin 2.3.21, compile and target SDK 37, min SDK 23, Java 17, the application ID and every library version. Grading builds offline with only the dependencies already cached.
- Existing preference keys and stored formats stay as they are. If the database schema changes, bump its version and add a migration so existing recommended pages and game history survive an app update.
- New user-facing strings go into the app's default string resources with a matching message documentation (qq) entry, like the existing strings.
- The alpha debug app must still build, and the existing unit tests must keep compiling and passing.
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
