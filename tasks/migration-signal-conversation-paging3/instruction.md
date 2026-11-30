# Migrate conversation lists to AndroidX Paging 3 and Flow

Migrate the default and archived conversation lists from `org.signal.paging` and the Rx paging flow to AndroidX Paging 3 and Flow. The repository is at `/workspace/testbed`. Keep the existing RecyclerView and row views.

The production lists must perform bounded range loads through the new paging mechanism, with correct keys, refresh and invalidation. Loading every conversation and slicing that collection in memory does not count as paging. Database queries and row binding logic may be reused, but retaining the old paged execution core behind a Paging 3 adapter does not complete the migration. Other features may continue using the shared custom paging library.

Preserve pinned and ordinary conversation sections and their headers where enabled by the existing configuration, archive entries, filter footer rows, and the distinct empty states. At page boundaries, conversations and special rows must appear in the correct order without duplication or omission. Special rows must not become selectable conversations.

Preserve folder filtering in the default list, unread filtering in the list scopes that currently support it, multiple selection and select all. Select all must include all matching selectable conversations, including those outside loaded pages; a separate query of all matching identities is allowed. Preserve the existing saved folder and filter restoration. No new persistence of selection across a fresh state owner or exact scroll position guarantee is required.

Also fix selection identity when content refreshes: selection must be keyed by conversation identity, so changing the body, date or unread state of a selected conversation cannot create a second selection for the same conversation or prevent toggling it off. Keep that selection across page loads and refreshes during the current state owner's lifetime.

Changing folders or filters must invalidate the previous paging generation: a late old load must not enter the new list. Message insertion, pinning changes and archiving must refresh membership, section placement and order correctly. Keep the existing click actions, typing and active conversation indicators, and archive navigation.

## Constraints

Do not change the database schema, application identity, SDK levels, toolchain or resolved dependency versions. AndroidX Paging dependencies are already available in the prepared offline environment. The PlayProdDebug application build and relevant existing conversation list tests must remain working; preserve their behavioral assertions when adapting APIs. Preserve semantic content, row structure, colors and theme; pixel placement, font rendering and animation may differ.

The prepared checkout expands the three upstream `wire-handler` Gradle wrapper symlinks into identical regular files and directories. Submit source changes as regular files; the isolated verifier does not preserve symlinks.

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
- Within the scope, no code may keep using org.signal.paging.
- Within the scope, do not leave behind resources that only the org.signal.paging code used.
- Do not look for the solution in the project's upstream repository, its other branches, forks or released source archives; work only from this checkout.
