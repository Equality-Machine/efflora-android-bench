# Remember the "open links in apps" choice for each site

## Current state

The DuckDuckGo Android browser has one global "Open Links in Apps" setting under Settings > Permissions with the values "Ask every time", "Always" and "Never". It applies to every site when a page in a tab follows an HTTP or HTTPS link that an installed app can open (an app link): under "Always" the app opens without asking and the link's page is not loaded in the browser; under "Ask every time" the page loads and a message offers the app ("You can open this link in <app>." with an "Open in app" action); under "Never" the page loads, with no message and no app.

On top of that value, further rules decide when an app link may open an app: rules about user gestures and about redirects after a form the user submits; not opening the app again for links within a site that already opened it; and handing links that lead back into the app that opened the tab, or opened a Custom Tab, back to that app, which happens even under "Never". On a page that is itself an app link, the browser menu has an "Open in App" entry that opens the app by hand.

The only per-site choice the browser remembers today is "Desktop Site" in the browser menu. It is kept per site, survives restarts and is erased by the Fire button, by automatic data clearing and by deleting a single tab's data, except for fireproofed sites. Users who want app links for one site but not for another cannot say so.

## Goal

Users can give a single site its own app link choice, which overrides the global "Open Links in Apps" value for links to that site, set it from the browser menu, and review and change all such choices in settings.

A site is the registrable domain of a host (its public suffix plus one label), the same rule the "Desktop Site" memory already uses; for an IP address or localhost the host itself is the site. Wherever a site is named to the user, it is named in this form (for example "example.com").

### Making a choice

- While a tab shows a web page, the browser menu has an entry "App Links for This Site"; the New Tab page's menu does not. It opens a chooser titled "Open links to <site> in apps" with three options, in this order: "Use global setting", "Always open in app", "Never open in app".
- The chooser marks the option currently in effect for the site, and screen readers report that option as checked or selected; a site without its own choice has "Use global setting" marked.
- Tapping an option applies it at once and closes the chooser, with no further confirmation. "Always open in app" and "Never open in app" are saved as the site's own choice; "Use global setting" removes the site's own choice.
- Settings > Permissions has a new entry "App Links by Site" next to "Open Links in Apps". It opens a screen titled "App Links by Site" that lists exactly the sites that have their own app link choice, one row per site, sorted alphabetically by site, each row showing the site and its choice ("Always open in app" or "Never open in app"). Tapping a row opens the same chooser for that site. With no site listed, the screen shows the text "No sites have their own app link setting".

### Link handling

- For an HTTP or HTTPS app link whose destination is on a site with its own choice, "Always open in app" takes the place of the global "Always" and "Never open in app" takes the place of the global "Never", whatever the global value is. The site of the link's destination decides, not the site of the page the link is on. Links to sites without their own choice, and links with any scheme other than http and https, follow the global value.
- A site's own choice replaces only the global value: every other rule about when an app link may open an app applies to links to that site exactly as it does under the global value of the same name.

### Lifetime of a choice

- Making, changing or removing a site's choice, from either place or by clearing data, takes effect for the very next link the user follows and shows at once in both the chooser and the "App Links by Site" screen, without restarting the app.
- Per-site choices are kept when the app is closed and started again, and they apply from the very first link followed after the start.
- A site's app link choice and its remembered "Desktop Site" are independent: turning "Desktop Site" on or off leaves the site's app link choice as it was, and changing or removing the app link choice leaves its "Desktop Site" memory as it was.
- Per-site app link choices are browsing data. The Fire button ("Delete All") and automatic data clearing remove the choices of every site that is not fireproofed; "Delete This Tab" removes the choices of the sites that tab visited, except fireproofed sites.

## Scope

In scope: the browser menu shown for web pages in a tab; the handling of HTTP and HTTPS app links in tabs, in tabs opened by other apps and in Custom Tabs; Settings > Permissions and the new "App Links by Site" screen; where per-site choices are stored; the Fire button, automatic data clearing and deleting a single tab's data.

Out of scope: Fire Mode tabs (whether the menu entry appears there, and whether choices made there are kept, is up to you); the browser menu of Custom Tabs; links with custom schemes, which keep following only the global value; the way the app finds out which installed app handles a link.

## Behavior to keep

- For sites without their own choice, app links behave exactly as today under each global value, including the "Ask every time" message and its "Open in app" action, and every existing rule about when an app link may open an app keeps working as today.
- The "Open in App" entry of the browser menu keeps appearing on pages that are app links and keeps opening the app, including on sites whose own choice is "Never open in app".
- The global "Open Links in Apps" setting keeps its place on Settings > Permissions, its three values and its current behavior.
- "Desktop Site" keeps being remembered per site and erased as today, and users who update from the current version keep every site's remembered "Desktop Site" choice; the app starts and works normally after the update.
- Apart from the new "App Links for This Site" entry, the new "App Links by Site" entry and the new chooser and screen, the browser menu, Settings > Permissions and pages showing the "Ask every time" message look as they do today: same items, order, wording, colors and theme; exact spacing and fonts may differ.

## Constraints

The project must build offline, with only the libraries already in the Gradle cache.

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
