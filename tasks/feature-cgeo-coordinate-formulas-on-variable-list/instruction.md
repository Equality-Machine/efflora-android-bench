# Evaluate waypoint coordinate formulas directly on the cache's variable list

The c:geo app lives in /workspace/testbed (a single commit, no history); it is a Java project. The project's original tests are not supplied in the development workspace; you may write your own plain JVM unit tests (JUnit 4 + AssertJ).

A geocache can carry a list of variables (the "Variables" page of the cache details), computed by the app's formula calculator. Waypoint coordinate formulas should be evaluated directly on such a list, with the full calculator grammar. Build this as one plain-Java building block that the UI can later sit on: a cache variable list with its editing, missing-variable and unsaved-changes rules that can be saved and restored, and waypoint coordinate formulas that are evaluated on such a list, can travel together with the variables they need (multi-character names included) through a one-line personal-note text, and report changes of their coordinates.

## Public API

Hidden JVM unit tests call this API by name, so keep the package, the class names, method names, parameter types and return types. Both classes go into the package `cgeo.geocaching.utils.calc`. You may add further members and helper classes.

```java
package cgeo.geocaching.utils.calc;

public class VariableList implements java.io.Serializable {
    public VariableList();                                   // empty list
    public static boolean isValidVariableName(String name);  // null -> false
    public void put(String name, String formula);            // add or change a formula; null formula = ""
    public boolean remove(String name);                      // false (and no change) if name is not in the list
    public void rename(String from, String to);
    public void sortByName();
    public void clear();
    public java.util.List<String> getNames();                // names in list order (a copy)
    public boolean contains(String name);
    public int size();
    public String getFormula(String name);                   // null if name is not in the list
    public Object getValue(String name);                     // null unless the state is OK
    public java.util.Set<String> getMissingVariables();      // a copy
    public void addAllMissing();
    public String toStateString();                           // also makes the current content the saved content
    public static VariableList fromStateString(String state);
    public boolean hasUnsavedChanges();
    public void discardUnsavedChanges();
}

public class CoordinateFormula implements java.io.Serializable {
    public CoordinateFormula(String lat, String lon);        // null = ""
    public String getLatFormula();
    public String getLonFormula();
    public void setLatFormula(String lat);                   // null = ""
    public void setLonFormula(String lon);                   // null = ""
    public void bind(VariableList variables);                // null unbinds
    public VariableList getVariableList();                   // the bound list or null
    public java.util.Set<String> getNeededVariables();       // a copy
    public cgeo.geocaching.location.Geopoint getCoordinates();  // null if not computable
    public String toStateString();
    public static CoordinateFormula fromStateString(String state, VariableList variables);
    public String toNoteText();
    public static CoordinateFormula fromNoteText(String note, VariableList variables);
    public void addChangeListener(CoordinateFormula.ChangeListener listener);
    public void removeChangeListener(CoordinateFormula.ChangeListener listener);

    public interface ChangeListener { /* one void method taking the CoordinateFormula whose coordinates changed */ }
}
```

`VariableList` also has a public `getState(String name)` that returns the calculator's existing per-variable state (the state type with the values OK, ERROR and CYCLE that the calculator already reports for its variables), or null if the name is not in the list. Where this statement says an operation is rejected, it throws Java's standard illegal-argument exception.

## Variable list

- Variables have a name and a formula and are kept in list order. Names are case-sensitive; a valid name is a letter (A–Z, a–z) followed by any number of letters or digits (0–9).
- `put` of a name not in the list appends it at the end; `put` of a listed name only replaces its formula (same position, never a duplicate). `put` with an invalid name (including null and "") is rejected and changes nothing.
- `rename` keeps the formula and the list position under the new name. It is rejected, changing nothing, if the new name is invalid, the old name is not in the list, or the new name is already a different variable of the list; renaming a listed variable to its own name does nothing. Formulas are never rewritten: formulas using the old name keep using it, formulas that already referenced the new name now see this variable.
- `sortByName` orders the list by name in ascending character-code order (Java's natural string order). `clear` removes every variable; bound coordinate formulas stay bound, so the variables they need become missing.
- Formulas use the existing calculator grammar unchanged: single-letter variables are written directly (`A+B`), adjacent letters are a concatenation of single-letter variables (`AB`), any variable can be written as `$NAME` (the only way to reference multi-character names such as `A1` or `LON`), string literals use single quotes (`'it''s'`), and functions are the calculator's registered functions (such as `cs`, `rot13`, `lv`).
- Values and states are always computed live from the current formulas. The state is OK when the formula has a computed value, CYCLE for variables that are part of a cyclic dependency, and ERROR otherwise (empty formula, syntax error, a dependency that is missing or not OK, failed evaluation). In state OK the value is a `java.lang.Number` for numeric results (compared by numeric value) or a `String`. Names not in the list, missing variables included, have no formula, state or value (null) and are not contained.
- Missing variables are the names referenced by the formulas of the list or needed by the coordinate formulas currently bound to the list, minus the names in the list. A formula that is not syntactically valid references nothing. So a removed or renamed variable that is still referenced is missing again, and a name nothing references any more is not missing. `addAllMissing` appends every missing variable with the empty formula, in ascending name order (as for sorting); afterwards nothing is missing.

## Coordinate formulas

A coordinate formula consists of a latitude text and a longitude text, for example `N 48° 12.ABC'` and `E 9° 7.(G*2)HJ'`.

- The first non-blank character of the latitude text, if it is N or S, and of the longitude text, if it is E, W or O (O means the same as E), is the hemisphere letter: it is kept and is not a variable.
- A bracket group starts at `(`, `[` or `{` outside any group and ends at the matching closing bracket of the same kind (nested brackets of the same kind are counted). Its content is evaluated with the calculator (full grammar, values from the bound list), and the numeric result with its fractional part dropped replaces the whole group, brackets included. Variable values take part as the numbers or strings they are, so large numbers, fractional numbers and string values all calculate correctly. A group whose content is not a valid expression, does not evaluate or gives a non-numeric value, and unbalanced brackets, make the coordinates null.
- Outside groups, each uppercase letter A–Z is a single-letter variable and is replaced by the decimal digits of its value, without zero padding (values used there are non-negative whole numbers; other values are out of scope). All other characters outside groups (digits, blanks, °, ', ., lowercase letters, …) stay as they are; `$NAME` is only recognised inside groups.
- `getNeededVariables()` is the set of uppercase letters outside groups (without the hemisphere letter) plus, for every group holding a valid expression, the variables that expression reads by the calculator grammar (function names, string literals and numbers contribute nothing; `$NAME` contributes NAME). It does not depend on the binding; for unbalanced brackets it is not specified.
- `getCoordinates()` is null when the formula is unbound, when a needed variable is not in the bound list or not OK, when a group fails, or when the substituted texts cannot be parsed as a latitude and a longitude the way the returned point type parses a latitude text and a longitude text. Otherwise it is that point, always computed from the current state of the bound list: after any change of a variable, direct or arriving through variables it depends on, reading the coordinates never gives a stale result, and formulas that do not depend on the change are not affected.
- `bind(list)` makes the formula's needed variables count for that list's missing variables from now on; the previously bound list no longer counts this formula; `bind(null)` unbinds. A text change of a bound formula updates the list's missing variables immediately. Every bound formula object counts on its own, also when two formulas have identical texts: while one formula still needs a variable, another one dropping it does not make it stop being missing. Binding a formula again to the list it is already bound to keeps it bound once.

## Saving and restoring

- `VariableList.fromStateString(list.toStateString())` gives a new, independent list with the same names in the same order and identical formulas (empty ones included); values and states are recomputed, so they are the same as before saving. Bound formulas are not part of a list's state string.
- `CoordinateFormula.fromStateString(formula.toStateString(), list)` gives a new formula with identical latitude and longitude texts, bound to `list` (unbound for null).
- The string formats are yours, in plain Java (no org.json). Any text, including quotes, `;`, `|`, `=`, `\`, line breaks and non-ASCII characters, survives unchanged. Strings not produced by `toStateString` are out of scope.
- Java serialization: a `VariableList` with no formula bound round-trips with the same names, order, formulas, values and missing variables. A serialized `CoordinateFormula` brings the list it is bound to along: the copy has the same texts, is bound to the copy of the list, gives the same coordinates, the list copy reports the same missing variables as the original list did, and changes to the list copy drive the copied formula.
- Restored objects (from state strings or deserialization) and the originals never affect each other. A restored formula is an ordinary bound formula of the list it is restored onto: its needed variables count for that list's missing variables, and listeners registered on it afterwards are told about changes of that list, never of the original one; the original formula keeps its binding and its listeners.

## Personal-note text

- `toNoteText()` returns one line (neither `\n` nor `\r`) holding the latitude and longitude texts and the exported variables, read from the bound list at the moment of the call. Exported are exactly the variables defined in the list with a non-empty formula among those the coordinates reference directly and those referenced indirectly, level by level, through the formulas of such variables ("referenced" as for missing variables), in list order. Unrelated variables, referenced names that are not in the list, and variables with the empty formula are not exported; an unbound formula exports its texts only. Exporting changes nothing, neither the list nor its unsaved-changes state.
- `fromNoteText(note, list)` (list not null) merges the note's variables into `list` and returns a new formula with the note's texts, bound to `list` and evaluated on the merged content. Names not in the list are appended in the order of the note; listed names with the empty formula take the imported formula; listed names with a non-empty formula keep theirs. An import never removes or reorders variables. A text that is not a note produced by `toNoteText` (including the empty string) is rejected and changes nothing.
- Importing an exported note into an empty list gives the same latitude and longitude texts, the same variable names (multi-character ones too) and formulas, and the same coordinates as at the time of export. The note format is yours (plain Java, no org.json); texts and formulas containing `|`, `\n` or `\r` are outside the note round-trip.

## Unsaved changes

- A list's saved content is its sequence of (name, formula) pairs at creation (empty), when restored by `fromStateString`, or at its last `toStateString()`. `hasUnsavedChanges()` is true exactly when the current sequence differs from the saved one: order counts, a null formula equals "", and changing back to exactly the saved content makes it false again. Putting the same formula again, reads, missing-variable queries, export, binding or unbinding, and rejected operations are not changes.
- `discardUnsavedChanges()` makes the names, order and formulas equal to the saved content again (variables added since then disappear, removed ones come back). Afterwards there are no unsaved changes, and the formulas bound to the list stay bound and are immediately evaluated on the restored content.
- For a list obtained by Java deserialization, unsaved changes are not specified until its next `toStateString()`; from then on these rules apply.

## Change listeners

- Whenever one operation — `put`, `remove`, `rename`, `sortByName`, `clear`, `addAllMissing`, `discardUnsavedChanges` or an import with `fromNoteText` on the bound list, or `setLatFormula` / `setLonFormula` on the formula itself — makes the formula's coordinates differ from what they were just before that operation (compared as coordinate values; null counts as a value, so valid to null and null to valid are changes), each listener registered on that formula is called exactly once, synchronously on the calling thread before the operation returns, and reading the coordinates inside the callback already gives the new value. Operations that leave the coordinates unchanged call no listener; an unregistered listener is no longer called.
- Not specified: whether `bind` notifies, and what happens when a listener changes the list or registers listeners from inside a callback.
- Listeners are never part of state strings, note texts or Java serialization: a formula with registered listeners (serializable or not) serializes without error, and restored or imported formulas start without listeners.

## Situations that must come out right

- **Importing into a list being edited.** Several formulas with listeners are bound to a saved list and a note is imported. Variables that were empty, for example because missing variables were just added, take the note's formulas, while variables that already have formulas keep them. Every formula on the list, formulas created by earlier imports included, is then evaluated on the merged content, and each listener whose coordinates changed is called once for that import. Discarding afterwards restores the saved names, order and formulas, and the bound formulas follow.
- **Continuing after a restore.** In the middle of editing, a list and its formulas are saved and restored as copies. From then on the original and the copy change independently: listeners registered on a restored formula hear only about the copy, the original formula's listeners only about the original. Each list has its own saved content: the original keeps what it held when it was saved, the copy starts from what it was restored from, and discarding takes each back to its own last save. The same independence holds for a formula copied by Java serialization and its list copy.
- **Listener away, formula moved.** A listener is unregistered, the coordinates change, and it is registered again: the next operation that changes the coordinates compared with just before that operation calls it, even when the new value equals the last value it was given. Once the formula is bound to another list, changes of the old list neither notify it nor count it there for missing variables, while changes of the new list do.

## Keep as is

- The calculator (its grammar, functions, cyclic-dependency detection and error states) and everything else the app already does stay as they are. The existing coordinate calculator dialog, the "Variables" page and the reading of waypoints from the personal note may keep their current implementation; wiring them to the new classes is optional and not graded, and nothing has to be stored in the database.
- The debug app keeps building offline, and the original project tests restored for grading must compile and pass.

## Constraints

- The new code must run in plain JVM unit tests: no Android framework classes (anything under android.*) and no org.json. It may use the existing calculator, the app's coordinate type, the JDK and libraries already on the classpath (for example Apache Commons Lang).
- Toolchain and dependencies stay as they are: Gradle 6.8.3 wrapper, Android Gradle Plugin 4.2.1, compile and target SDK 30, min SDK 21, Java 8 language level (no `var`, no `List.of`), application ID `cgeo.geocaching`, no removed or re-versioned libraries, and no changes to the Gradle build, settings or properties files or the test setup. There is no network access: builds run offline with the dependencies already in the Gradle cache.
- Production code must not detect or special-case tests. Write Java only.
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
