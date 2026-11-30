# Remote signer: honour the trust level, gate requests by per-app permissions, and let users approve waiting requests

Primal acts as a NIP-46 remote signer: a client app's Nostr Connect link is opened in Primal, the user picks an account and a trust level in the Nostr Connect sheet and taps "Connect", and from then on Primal answers the client's requests (connect, ping, get public key, sign event, NIP-04 / NIP-44 encrypt and decrypt) inside app sessions, keeping a request log per session. Connected apps are managed under Settings › Connected Apps.

Today the trust level chosen on the sheet's "Permissions" tab ("Full Trust", "Medium Trust", "Low Trust") and the permissions requested in the link are discarded, and every request is answered immediately. Make the trust level and per-app permissions decide how requests are handled, and let the user approve or reject requests that are waiting.

## Handling rules

- On "Connect", the selected trust level (Medium unless the user changes it) is saved with that app's connection, and the NIP-46 permission list carried in the link is saved as that app's "Allow" permissions. Each app's requests are handled by its own saved trust level and its permission settings as they stand when the request arrives:
  - Full: answered directly.
  - Medium: answered directly if the app's permission for that request is "Allow"; answered straight away with an error if it is "Deny"; otherwise ("Ask" or no setting) the request waits for the user.
  - Low: waits for the user.
- Per-app permission settings only affect Medium apps.
- connect and ping are outside these rules: always answered directly, as today.
- A permission covers exactly one request type; for signing it covers exactly one event kind. Encrypt and decrypt, and NIP-04 and NIP-44, are separate permissions.
- A waiting request gets no reply until it is resolved, and only the user's decision in the approval sheet resolves it. It is recorded as pending, without a completion time, in its session's request log — the same log where directly answered requests are recorded as approved (success reply) or rejected (error reply) with their completion time, as today; a "Deny" refusal is recorded as rejected.
- Sessions still auto-start as today, governed by the app's "Auto start session" setting at the moment the request arrives. The request that starts a session is handled by the rules above and recorded in that new session's log. With it off, a request from an app without an ongoing session is ignored entirely, as today: no session, reply, log entry or waiting request.

## Approval sheet

- A sheet titled "Pending Requests" lists every waiting request, grouped by app session; each group is headed, above its rows, by the app's current name.
- Each request is a checkbox row with the label from the table below whose checked state is reported to screen readers. Nothing is checked whenever the sheet opens. A "Select All" button checks every row in every group; whenever every row is checked it reads "Deselect All" and unchecks everything.
- "Allow Once", "Always Allow", "Reject Once" and "Always Reject" act only on the checked requests. Both allow buttons send the client the same result a direct answer would carry (signatures made with the connected account's key); both reject buttons send an error. The reply goes through the relays of that app's connection, the request's existing log entry becomes approved or rejected with its completion time, and the request leaves the sheet. The "Always" buttons additionally set the app's permission for that request type (for signing, that event kind) to "Allow" or "Deny".
- The sheet opens by itself when the app comes to the foreground while a request is waiting, and when a request starts waiting while the app is in the foreground. It closes by itself once nothing is waiting. The user can dismiss it with the system Back button; it stays closed until the next of those opening events.

| Request | Label (sheet and permissions screen) |
|-|-|
| Get public key | Read public key |
| NIP-04 encrypt | Encrypt data (NIP-04) |
| NIP-04 decrypt | Decrypt data (NIP-04) |
| NIP-44 encrypt | Encrypt data (NIP-44) |
| NIP-44 decrypt | Decrypt data (NIP-44) |
| Sign event of kind N | Sign event (kind N) |

## Permissions screen

- The connected app's details screen gets a "Permissions" entry opening a screen titled "Permissions". It lists the five non-signing permissions of the table plus one row per signing kind that has a setting for this app. Each row shows its label and current setting, "Allow", "Deny" or "Ask" (no setting shows "Ask").
- Tapping a row lets the user choose "Allow", "Deny" or "Ask". The choice is saved immediately and persistently and applies to requests that arrive afterwards.

## Deleting a connected app

- Deleting a connected app ("Delete Connection", then "Delete") also deletes its waiting requests, which are never answered, and its permission settings. Settings belong to the connection, so connecting the same client again starts with none.

## Unchanged behaviour

- Apart from also saving the trust level and the link's permissions, connecting works as today.
- The details screen's existing functions — starting and ending sessions, "Auto start session", renaming ("Edit Name", "Save"), deletion with its confirmation that removes the connection and all its sessions together — work as today.
- Apart from the new "Permissions" entry, the connected app details screen and both tabs of the Nostr Connect sheet look as today: same content, order, wording, colors and theme; exact spacing and fonts may differ.

## Constraints

- Keep the toolchain (Gradle 9.1.0, AGP 8.13.0, Kotlin 2.2.0, JDK 21), SDK levels, application ID and all dependency versions unchanged; the build must work offline from the existing Gradle cache.
- The account modules are shared with the iOS app. Keep the existing public API of those modules and of the app's existing classes source-compatible: you may add classes, members and parameters with default values, but must not remove, rename or change the types of existing public classes, constructors, functions or properties.
- The AOSP debug build and the existing unit tests must keep passing.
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
