# Unified blank form updates

ODK Collect keeps blank forms up to date through two separate settings: the periodic form updates check and the experimental "Exactly match server" switch. Replace them with one blank form update method and one shared frequency, preserving unrelated application behavior.

## Update method

The existing Form management screen offers these methods, in this order:

| Method | Background behavior | Editable controls |
| --- | --- | --- |
| Manual | No blank form background work | Neither the frequency nor "Automatic download" |
| Previously downloaded forms only | Checks downloaded forms for updates; "Automatic download" keeps its existing download-or-announce behavior | Frequency and "Automatic download" |
| Exactly match server | Mirrors the server, with the safeguards under Synchronization | Frequency only |

- The method and "Automatic update frequency" are single-choice list settings. They replace the old periodic check control, and the experimental "Exactly match server" switch is removed. Manual is the fresh-install default. The frequency offers 15, 60, 360 and 1440 minutes and defaults to 60; it is one value shared by both automatic methods, so picking another method does not change it.
- Picking a method updates which controls are editable immediately, on the same screen.
- "Get Blank Form" on the main menu is hidden with Exactly match server and otherwise follows its existing admin setting. Fill Blank Form offers "Refresh" only with Exactly match server.

The settings are stored with the app's other general settings and carried in the existing settings import and export format (settings file and QR code):

| Key | Values | Default |
| --- | --- | --- |
| `blank_form_update_method` | String: `manual`, `update_downloaded`, `mirror_server` | `manual` |
| `blank_form_update_interval` | String minutes: `15`, `60`, `360`, `1440` | `60` |
| `automatic_update` | Existing boolean ("Automatic download") | `false` |

The old periodic check and mirror switch values stay readable for migration but no longer control anything.

## Background work

Previously downloaded forms only runs the existing periodic form update check; Exactly match server runs the existing background server sync. Preserve their existing scheduling interfaces, task identities and network constraints.

Settings changes on Form management, settings imports, settings resets and application initialization bring background work in line before they return: only the selected method's task stays scheduled, at the current frequency; with Manual, neither does.

A task that runs while its method is not selected does no form work (it fetches no server form list and downloads or removes nothing) and posts no update notification. This includes work queued before a method change, an import or an upgrade, whether it runs in the same process or after the app's process was killed and started again. For example, with Previously downloaded forms only selected and its check queued, the app's process is killed and the app starts again: method, frequency and check are unchanged, and the check still does its usual work when it runs. If the user then switches to Exactly match server, that already-queued check contacts no server and announces nothing when it runs again, the sync mirrors the server as usual, and a check scheduled after switching back works normally. Likewise, a sync queued before a switch to Manual leaves every local form in place when it runs.

## Older settings and imports

When no update method is present, migrate the older settings at startup and on import: an enabled mirror switch selects Exactly match server; otherwise a periodic check other than "Never" selects Previously downloaded forms only; "Never" or no periodic check selects Manual. Carry over a non-"Never" check period as the frequency, otherwise use 15 minutes. "Automatic download" keeps its value.

New-format values take precedence over older ones. A new-format import without a frequency uses 60 minutes; an import containing neither new nor older update settings selects Manual. Later user choices survive restarts, including the next start after the app's process was killed. Every existing import route keeps its existing behavior after a successful import (the main menu restarts) and after a failed one.

## Synchronization

Background syncs and Refresh follow the same rules, including work that finishes after Fill Blank Form is closed.

- Existing rescan, download, update and removal behavior stays, except that unsent filled forms protect the blank form of their form ID and version: its definition and its existing entry in the forms database are kept even though the server no longer lists it. Draft, finalized and submission-failed forms are unsent; submitted ones are sent. A missing version is a valid version. Protected filled forms remain openable, editable, finalizable and sendable. Once none of them remains unsent, a later sync removes the form as it normally would. Whether a form is on the server is decided by its form ID.
- A blank form kept only for unsent filled forms stays unavailable for new filling, including after rescans. If the server lists the same definition (same hash) again, offer that form again without another download or a second entry; if it lists a newer version, offer the newer version and keep the withdrawn one hidden for its existing filled forms.
- Syncs never overlap. Both routes use the app's shared synchronization status and progress, and release it when their work ends.
- Synchronization and storage migration exclude each other: a migration requested during a sync gets the existing "Background form downloader is running" refusal; a sync of either route during a migration is skipped, without showing progress and without cancelling future runs. Existing migration restrictions for the periodic check and uploads stay.
- When the server's form list cannot be fetched, post one replaceable system notification saying blank forms could not be updated from the server, with notification ID 7700 and no tag; post no other failure notification. A successful sync through either route clears it; skipped work leaves it unchanged.

With Exactly match server selected and Fill Blank Form open:

- A background sync whose server list cannot be fetched shows progress on the open page while it runs and leaves the failure notification. Refresh on the same page then shows progress and disables Refresh until the sync completes or fails, and restores the idle controls afterwards. If that refresh fails, a retry on the same page shows progress again, and a successful retry restores the idle controls and only then clears the notification.
- The server stops listing a form that still has a draft: the sync keeps the form and the draft stays usable, but the open page stops offering the form, and so does the page when reopened. Finalizing the draft keeps the form protected; once that filled form is sent, the next sync removes the form.

## Compatibility

Preserve existing public entry points, settings-screen and form-list interfaces, dependency-provider signatures, resource IDs, forms database columns and the way filled forms look up their blank form. Fill Blank Form keeps listing forms straight from the forms database query; the database may gain columns. Entry points and deferred work must use the application's current dependency component after it is replaced. This includes a page that stays open during the replacement: its actions, and the synchronization progress already being observed on it, must follow the current component without reopening the page.

## Constraints

Use the existing language, Gradle/toolchain, SDK levels, application identity and dependency versions. The development workspace has no network access; build offline with the supplied caches. Original project tests are not supplied in the development workspace; you may write your own tests. The debug app and the original tests restored for grading must compile and pass.

Google Drive method restrictions, new admin controls, protection from other deletion routes and visual redesign are outside scope.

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
