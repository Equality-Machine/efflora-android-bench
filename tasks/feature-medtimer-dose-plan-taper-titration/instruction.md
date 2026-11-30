# Dose plans: taper and titration ladders on a reminder

## Current state

MedTimer reminds the user to take medicines. Every reminder has one fixed dosage text, for example "2 tablets", and the app uses that text wherever it shows, records or counts the reminder's doses. Users who taper off a medicine or slowly increase it (titration) have to change the dosage by hand every few days or build several reminders with date ranges; nothing in the app knows that a dose is meant to change on a schedule.

## Goal

A reminder can follow a dose plan: an ordered sequence of steps, each with its own dosage text and a number of days, beginning on a plan start date. Each dose of the reminder then has the dosage of the step its day falls into.

### Plans

- A plan is entered either as a ladder (starting dose, change per step, decrease or increase, days per step, final dose) or as a step list (a dosage text and a number of days for each step). Every plan has a start date (today by default) and a choice of what happens after the last step: stop reminding, or keep the final dose.
- A ladder runs from the starting dose to the final dose in steps of the given change. Each step's dosage is the starting dose text with its first number (read the same way the stock tracking reads a dosage) replaced by the step's value written in the device's number format; the rest of the text stays as it is. "2 tablets" decreased by 0.5 down to 0.5 gives "2 tablets", "1.5 tablets", "1 tablets", "0.5 tablets".
- In languages that write decimals with a comma, the comma is accepted when typing the numbers and is used in the generated dosage texts.
- Dose plans are offered for time based reminders (whatever their day pattern) and for interval and windowed interval reminders, not for linked, out of stock or expiration reminders. A plan affects only the reminder it belongs to.

### Which dosage a dose gets

- The day of a dose is the calendar date of its scheduled reminder time; weekend mode and snoozing move a dose's time but not its day.
- Steps use up consecutive calendar days from the plan start date, whether or not the reminder has a dose on a day. Only changing the plan or holding a step shifts them. Doses before the plan start date keep the reminder's own dosage.
- After the last day of the last step, "Stop reminding" gives the reminder no more doses, exactly as if its active date range ended on that day; "Keep the final dose" gives every later dose the final step's dosage. The plan never changes the reminder's active date range.
- Everywhere the app shows, offers, records or calculates with a reminder's dosage, for a single dose or for the coming doses, it uses the dosage of the dose's day.
- A dose gets its recorded dosage when its reminder goes off or when it is taken or skipped. Saving a changed plan or holding a step applies at once to every dose without a recorded dosage, the next notification and alarm included, and never changes a recorded dosage.
- The dosage a notification or the alarm screen shows is always the dosage that "Taken" records and deducts from the stock.
- The user can hold the current step for a number of days: the current step gets that many more days and all later steps move back by the same number. Holds belong to the plan and add up.

### Copies, backups and upgrades

- Duplicating a reminder, or a medicine including its reminders, copies the plan, and the copies are edited independently afterwards.
- A JSON backup contains the plans and restoring it brings them back complete. Backups without plans, including those made by earlier versions of the app, restore as before and their reminders have no plan.
- After an app update, the database upgrade keeps every existing reminder as it was, without a plan.
- The in-app Help explains dose plans on its "Adjust reminder schedules" page.

### The dose plan editor

The texts below are what the user sees and what the screen reader announces (as the label of a field, the text of an option or button, or the title of an entry); their letter case may differ.

- The reminder's Advanced settings have an entry titled "Dose plan". Its summary is "Off" when the reminder has no plan and otherwise describes the plan. Opening it opens the dose plan editor, which shows the saved plan if there is one.
- The editor offers "No plan", "Ladder" and "Step list". Choosing "No plan" and saving removes the plan.
- A ladder has the fields "Starting dose", "Change per step", "Days per step" and "Final dose", and the choices "Decrease" and "Increase" (decrease is preselected).
- A step list has the button "Add step"; each step has the fields "Step dose" and "Step days" and a "Remove step" button.
- "Plan start date" shows the start date (today for a new plan) and opens the app's usual date picker. "After the last step" offers "Stop reminding" (preselected for a new plan) and "Keep the final dose".
- Under the heading "Steps" the editor lists the steps the current input produces, holds included, one line per step, in order, written as the dosage, " for ", and the number of days, for example "1.5 tablets for 3 days" or "3 mg for 1 day". When the input is invalid the list may be empty.
- "Save" stores the plan and returns to Advanced settings; leaving the editor without "Save" stores nothing. What has been typed but not saved survives screen rotation and the app process being killed by the system.
- An invalid plan is never stored: "Save" keeps the editor open with everything typed and shows the reason, one of "The final dose cannot be reached from the starting dose in whole steps." (also when the change per step is not a number above zero), "Every step needs a dose above zero.", "Each dose needs to contain a number." or "Each step needs to last at least one day.".
- Only while the plan is running (today falls into one of its steps), the editor of a saved plan has the button "Hold current step". It asks for the number of days in a field labelled "Days to hold" and applies it with the button "Hold"; the hold takes effect at once, without "Save".
- The reminder card's summary text on the medicine page contains "Dose plan" and the dosage the plan gives for today, for example "Dose plan: 1.5 tablets today".

## Scope

In scope: dose plans on reminders and how they are stored, backed up, restored, copied and carried through a database upgrade; every place that shows or uses a reminder's dosage; the reminder's Advanced settings with the new editor; the reminder card on the medicine page; and the in-app Help. History views are in scope only in that they must keep showing recorded dosages.

Not in scope: suggesting or calculating medical dosages, plans for linked, out of stock or expiration reminders, plans on manual doses, translations of the new texts into the app's other languages (English texts are enough; the decimal comma rule still applies in every language), and the medicine export's reminder descriptions.

The app is built and used as the foss flavor's debug build on Android 16 (API 36). Everything stays local: no account, no network.

## Behavior to keep

- Reminders without a dose plan behave and look exactly as they do today everywhere.
- Snoozing, repeating, weekend mode, linked reminders, cycles, weekday and day-of-month limits, active date ranges and the time zone and time change handling work as today.
- Stock bookkeeping keeps working from the recorded dosage: marking a dose as taken deducts its recorded dosage, deleting a taken dose gives that amount back, editing a recorded dosage corrects the stock by the difference, and a pending dose in the overview shows the stock change of its recorded dosage.
- The statistics, the calendar, the table, the levels chart and the CSV and PDF exports show the dosage recorded at the time.
- Backups made by the current app restore with every reminder unchanged, and a database of the current app version upgrades without losing or changing any medicine, reminder or event.
- Apart from the new "Dose plan" entry, its editor and the dose plan text on reminder cards, the medicine page, the reminder's Advanced settings, the overview and the stock settings look as they do today for reminders with and without a plan: same content, order, wording, colors and theme. Exact spacing and fonts may differ.

## Constraints

- The project must build offline with the libraries and versions already available in the environment.
- Every date the dose plan works with comes from the app's own clock, the one reminder scheduling already uses, never from the device clock read directly.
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
