# Put transactions toward savings goals, and keep those links right when transactions change

PennyWise has savings goals on the Budgets screen. A goal has a name, a target, a due date and a currency; its "Money in and out" list holds what the user added with "Add money" or took out with "Take out", and its Saved is what was already saved plus that money. The stored goal data can already link a contribution to a transaction: the contribution then uses up part of that transaction, its *share*, counted in the transaction's currency. Nothing in the app creates such links yet, and nothing that changes transactions takes them into account.

Let users put a transaction's money toward a goal, show the link on both sides, and keep links consistent wherever transactions change.

## Terms

- A transaction is *linked to a goal* when a contribution of that goal, archived or not, is linked to it.
- *What is left* of a transaction is its amount minus all of its shares in all goals, archived ones included.
- Money shown to the user is formatted in its currency the way the app formats money elsewhere.

## Add to goal

- The "More actions" menu of Transaction details has an "Add to goal" item. It opens a panel titled "Add to goal" that lists, by name, every goal that is not archived.
- When a goal is picked, the amount taken from the transaction (its share) starts at what is left and can be changed. Save is usable exactly when every amount in the panel is filled in and above zero and the share is no more than what is left. While the share entered is more than what is left, the panel shows "Only ₹X of this transaction is left for goals", where ₹X is what is left in the transaction's currency.
- Saving adds one contribution of that amount to the picked goal, linked to the transaction and dated on the transaction's date, and closes the panel. Saved reflects it everywhere it is shown.
- When there is no goal to pick, the panel offers "Create goal", which does exactly what "New goal" on the Budgets screen does, free-plan check included.
- When the picked goal's currency differs from the transaction's, the panel asks for two amounts: the share, in the transaction's currency, filled in and limited as above; and the amount added to the goal, in the goal's currency. If the app has an exchange rate from the transaction's currency to the goal's (the rates "Add money" on a goal uses), the goal amount is filled in with the share converted at that rate, rounded to two decimals; otherwise it starts empty, the panel says there is no exchange rate, and the user types it. The saved contribution's amount is the goal-currency amount, recorded together with the share in the transaction's currency.

## Showing the links

- Transaction details of a transaction linked to a goal shows a "Toward goals" section with one row per linked contribution: the goal's name and the amount added to it, in the goal's currency. When the goal's currency differs from the transaction's, the row also shows the share as "From <share>" (for example "From AED100"). An unlinked transaction shows no such section. The section stays current while the screen is open.
- Tapping a row opens that goal's detail screen. Each row has a remove button that screen readers announce as "Remove from <goal name>"; it removes that contribution from its goal at once.
- In a goal's "Money in and out" list, an entry linked to a transaction is titled with that transaction's current merchant name instead of "Contribution", and tapping it opens that transaction's details instead of the edit sheet. The title follows every merchant change immediately, without the goal being reopened.

## Shares never exceed the transaction

The shares of a transaction never add up to more than its amount. Whenever they would — because any path that stores transactions lowers a transaction's amount, or because the duplicate cleanup moves contributions onto it — all of that transaction's shares are scaled down in proportion so they add up to exactly its amount; a contribution in another currency has its goal-currency amount shrunk in the same proportion as its share. Nothing else scales shares. A transaction's new amount and its scaled shares are stored together: no moment and no failure leaves one stored without the other. Scaled shares are not more precise than the amounts involved (whole-rupee amounts keep whole-rupee shares): each may differ from the exact proportion by less than one unit of that precision, but together they add up to exactly the amount and none goes below zero.

## Currency changes

- A transaction linked to a goal can't change its currency. Saving an edit on Transaction details that would change it shows "This transaction is part of a goal. Remove it from its goals before changing its currency." and stores nothing of that edit. The existing loan lock takes precedence: a transaction linked to a loan gets the existing loan message, whether or not it is also linked to a goal.
- The scan's automatic amount repair never changes the currency of a transaction linked to a goal; when it would, that transaction is left exactly as it is.
- On a goal's "Edit goal" screen, in addition to today's lock, the currency is locked (with the existing note "The currency can't change once money has been added") while the goal holds any contribution at all, including contributions of deleted transactions that don't count toward Saved right now. Only the currency is locked; the other fields can still be edited and saved, and the screen's figures, such as the "Save X a month to make it" helper, still use only money that counts toward Saved.

## Duplicate cleanup

When the end-of-scan duplicate cleanup removes a duplicate transaction, its contributions stay in their goals: those whose share is in the kept transaction's currency become linked to the kept transaction; the others keep their amounts, are linked to no transaction, and keep counting toward Saved. Which transaction is kept and the soft delete of duplicates stay as they are; the cleanup's amount repair works as today apart from the goal rules above.

## Deleting and Undo

Deleting transactions, in any way the app offers, never removes, unlinks or changes their contributions: while a transaction is deleted its contributions don't count toward Saved, and undoing the delete counts them again. Undo after deleting several selected transactions from the Transactions list currently restores none of them; it must restore all of them.

## The panel across recreation

When the system recreates the screen while the "Add to goal" panel is open — on a configuration change such as rotation, or when the user comes back after Android ended the app in the background — the panel is still open with the same goal picked and the same amounts typed. What is left is worked out from the data as it is at that point, and the "Only ₹X…" message and whether Save is usable follow it.

## Everything else stays as it is

- Apart from the above, transactions and goals behave as today: editing and currency changes, deleting and Undo, applying rules, the SMS scan with its amount repair (including what it already refuses to repair) and duplicate cleanup; creating goals with the free-plan limit, archiving and unarchiving, Add money, Take out, editing or deleting typed contributions, the goal edit screen, and how Saved is computed.
- Apart from the new menu item, the panel, the "Toward goals" section and the merchant-titled entries, Transaction details and the goal detail screen look and behave as today in light and dark theme: same content, order, wording, colors and theme; exact spacing and fonts may differ.

## Constraints

- The database schema stays as it is: no new tables, columns or migrations. The existing goal and transaction tables already hold everything this feature needs.
- The toolchain, SDK levels, bytecode and language targets, application ID and every dependency version stay as they are. Grading builds offline with only the dependencies already cached.
- Everything the app's dependency injection creates today (repositories, use cases, view models, the SMS scan worker) is still created by it; constructor parameters may change.
- The standard debug app must build, and the existing unit tests must keep compiling and passing. If you change a constructor that an existing test calls, update only that call, not what the test checks.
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
