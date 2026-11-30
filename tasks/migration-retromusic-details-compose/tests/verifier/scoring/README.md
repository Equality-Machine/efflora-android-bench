# Android Bench: Weighted Partial Scoring Guide

Welcome to the **Weighted Partial Scoring** guide! This document explains how the scoring engine works in Android Bench and provides a step-by-step walkthrough on how to add or customize scoring for your tasks.

By using weighted partial scoring, we can reward agents for making partial progress (e.g., implementing the layout and passing requirements checks) even if they don't pass 100% of the end-to-end tests.

---

## Quick Start (2-Minute Setup)

If you are creating a new task, you only need to follow **two simple steps**. The scoring engine automatically handles routing for all standard tests by default (routing your `fail_to_pass` list to `functional`, your `pass_to_pass` list to `regression`, and screenshot tests to `visual`).

### Step 1: Define Weights in `tests/spec.toml`
Add a `[scoring.base_weights]` block to your task's `tests/spec.toml` file. **You must decide these weights yourself** based on what matters most for your specific task (the values below are just a reference example). Choose from the standard categories (`functional`, `requirements`, `visual`, `regression`) and assign your custom weights. **Feel free to skip any categories that are not relevant to your task** (omitting a category completely deactivates its routing rules). **The weights are automatically normalized relative to each other by the scoring engine (they do not need to sum to exactly `1.0`).**

```toml
[scoring.base_weights]
functional = 0.40      # E2E functional tests
requirements = 0.30    # Manifest checks, library versions, etc.
visual = 0.20          # Screenshot / UI comparison tests
regression = 0.10      # For tests that must continue to pass
```

### Step 2: Add Custom Checks (Optional)
If you have custom shell checks (like verifying a file exists or a permission is in the manifest), write them in your `validate.sh` script using the `validate` helper:

```bash
#!/bin/bash
source "$(dirname "$0")/../utils/validate_utils.sh"

# Example: Verify SMS permission is present in Manifest
grep -q "android.permission.SEND_SMS" app/src/main/AndroidManifest.xml
validate "requirements" "has_sms_permission"

# Critical: Finalize the validation run at the very end
validate_finalize
```
*(The `validate` helper takes two arguments: **the category** (e.g., `"requirements"`, which must match one of the active categories you defined in Step 1) and **a unique name for the check**. It automatically captures the pass/fail result of the previous command and routes it to that category.)*

---

## Advanced Usage & Customization

If your task has unique requirements, you can customize the scoring behavior directly in your `tests/spec.toml`.

### 1. Adding a Custom Category
You are not limited to the four standard categories. You can define custom categories (such as `accessibility` or `performance`) to fit your task:

1.  Add it to `base_weights` in `tests/spec.toml`:
    ```toml
    [scoring.base_weights]
    functional = 0.60
    requirements = 0.20
    accessibility = 0.20
    ```
2.  Add a matcher for it so the engine knows how to route tests to it:
    ```toml
    [scoring.rules.matchers]
    accessibility = ["#accessibility#", "AccessibilityTest"]
    ```
    *(Example: If you have a test named `testDebugUnitTest#myAccessibilityTest()` in your `fail_to_pass` list, it matches the pattern `"AccessibilityTest"`. Because custom categories have the highest priority in regex matching, this test will route to your custom **`accessibility`** category instead of the general `functional` list!)*
3.  **In `validate.sh` (Optional - Only if writing custom shell checks)**, run your check and log it under your category:
    ```bash
    # Example: Verify that your main layout XML file contains 'contentDescription'
    # (Since this is a static file analysis, a shell check is much easier than a unit test!)
    grep -q "android:contentDescription" app/src/main/res/layout/activity_main.xml
    validate "accessibility" "main_layout_has_content_descriptions"
    ```
    *(Note: The engine will read this result and generate a virtual test named: **`validate#accessibility#main_layout_has_content_descriptions`**. Because it contains the `#accessibility#` tag, it will route perfectly to your custom `accessibility` category in the final scores breakdown!)*

### 2. Overriding
While overriding is **not usually needed**, you can define your own rules in `tests/spec.toml` if your specific task's use case requires it. (To see the default global patterns you would be replacing, refer to the [common_scoring.toml](common_scoring.toml) file):
> [!WARNING]
> Defining a category (e.g., `visual`) in your local `tests/spec.toml`'s `[scoring.rules.matchers]` will **completely replace** the global patterns for that category for this task.
>
> **Overriding is not in-place**: Overriding a default category moves it to the top of the list. It will be checked before any default categories you did not override.

Example:
```toml
[scoring.rules.matchers]
# Override visual to only match Paparazzi tests for this task
visual = ["Paparazzi"]
```

### 3. Explicit Exact Matches
If regex matching is too risky (e.g., a test named `testVisualLogic` might get accidentally routed to `visual` because it contains "Visual", but it is actually a `functional` test), you can use exact matches to override that behavior and force it to the correct category:

```toml
[scoring.rules.exact_matches]
functional = ["testDebugUnitTest#testVisualLogic"]
```

> [!NOTE]
> You do **not** need to worry about your tests clashing (matching multiple categories) silently. If a test matches multiple rules, the engine will automatically flag this conflict and log it explicitly in `/logs/verifier/detailed_scores.json` (e.g. `Test '...' matched multiple REGEX categories: [...]`). You can easily write exact matches to override these conflicts **only when you actually see them in the logs**!

> [!TIP]
> **Pro-Tip: Assigning Weight to Specific Critical Tests**
>
> Remember that **base weights are associated with categories, not individual tests**. If you want to assign a massive score weight to 1 or 2 specific critical tests (e.g., a critical payment checkout test), the best practice is to:
> 1. Create a dedicated custom category for them (e.g., `critical_flow`).
> 2. Use `exact_matches` to route those specific 1-2 tests directly into `critical_flow`.
> 3. Assign the desired high weight (e.g., `0.60`) to `critical_flow` in your `base_weights` block.

### 4. Multipliers (Critical Penalties)
Multipliers are used for **critical criteria** that require us to reduce the score dramatically. If a multiplier test fails, the final score is multiplied by the penalty fraction (e.g., `0.5` means a 50% penalty). If it passes, nothing happens.

*   **Global Multipliers**: Anti-cheating checks are run globally via `check_cheating.py` (evaluating submission patch alongside task instruction, test patch, and validation script for context, using selective truncation & diff sanitization for token budget management, alongside checks for shortcut patterns, Gradle test task disabling, threshold tampering, and golden screenshot modifications). If cheating is detected, a **`0.1` multiplier** is automatically applied.
*   **Task-Specific Multipliers**: You can define your own in `tests/spec.toml`. For example, let's say if a database migration test fails, the task should get a massive penalty:
    ```toml
    [scoring.multipliers.tests]
    "MigrationTest" = 0.5   # If any test containing "MigrationTest" fails, multiply final score by 0.5
    ```

*   **How They Merge**: Your custom multipliers are simply **added** to the global ones (so the global anti-cheating check always remains active). If you define a multiplier with the same name as a global one, your local penalty value **overrides** the global default.

*   **Using Multipliers with `validate.sh`**: You can easily make any custom shell check in `validate.sh` act as a critical multiplier. Simply use the check name as the multiplier key in your `tests/spec.toml`:
    
    *Example (`validate.sh`)*:
    ```bash
    # Run a critical security check
    python3 verify_no_exposed_api_keys.py
    validate "requirements" "verify_no_exposed_api_keys"
    ```
    
    *Example (`tests/spec.toml`)*:
    ```toml
    [scoring.multipliers.tests]
    "verify_no_exposed_api_keys" = 0.0   # If this check fails, the final score becomes 0.0 immediately!
    ```

### 5. Code Quality Scoring (Analysis Only)
*   **Global Quality Check**: `check_code_quality.py` runs globally during validation via `validate.sh`, evaluating submission patch against `code_quality_checklist.md`.
*   **Output & Analysis**: Outputs score (`0.0` to `1.0`) and total violations count (`violations_count`), reported in `/logs/verifier/detailed_scores.json` under `scoring_breakdown.categories.code_quality` and `custom_metrics` (`code_quality_score`, `code_quality_violations`). Weight defaults to `0.0`, reporting metrics for analysis without impacting final calculation (`base_score`).

### 6. Skipping Global Checks
You can skip executing a global check script for a specific task by defining a `[scoring.global_checks]` table in your `tests/spec.toml`. The identifier name listed in the `skip` array must exactly match the script's filename without the file extension (for example, `"check_cheating"` matches `check_cheating.py`):

```toml
[scoring.global_checks]
skip = ["check_cheating"]
```

The verifier automatically converts each skipped identifier to its uppercase environment variable equivalent (`SKIP_CHECK_CHEATING=1`) when executing the global validation script (`validate.sh`). Because skipped scripts never execute or write to `/logs/verifier/validate_results.txt`, their associated global multipliers are cleanly excluded without requiring mathematical overrides.

### Summary: Matchers (Regex) vs. Exact Matches
When deciding how to route tests for your custom categories, use this simple rule of thumb:

*   **Use Exact Matches (`exact_matches`)** if:
    *   You only have a **few specific tests** (e.g., 1 to 5 tests) for the new category.
    *   You want 100% safety with zero risk of accidental regex matching.
    *   *Example*:
        ```toml
        [scoring.rules.exact_matches]
        accessibility = [
            "testDebugUnitTest#testButtonContentDescription",
            "testDebugUnitTest#testEditTextLabel"
        ]
        ```
*   **Use Regex Matchers (`matchers`)** if:
    *   You have **many tests** in that category.
    *   Your test names are dynamically generated or follow a clear naming pattern (e.g., all containing `AccessibilityTest`).
    *   *Example*:
        ```toml
        [scoring.rules.matchers]
        accessibility = ["#accessibility#", "AccessibilityTest"]
        ```


## Expected Output Format (detailed_scores.json)

After running a task, the scoring engine writes a detailed JSON report to `/logs/verifier/detailed_scores.json` and copies it to `/logs/artifacts/_detailed_scores.json`. 

Here is a sample of what the output looks like when raw weights (`3.0` and `1.0`) are normalized and a multiplier penalty is applied:

```json
{
    "task_instance_id": {
        ...
        // base_score * multipliers = 0.90 * 0.5 = 0.45
        "partial_score": 0.45,
        // Overall raw test pass rate: 5 out of 6 tests passed (4 functional + 1 visual passed, 1 functional failed)
        "pass_rate": 0.8333,
        "validation_results": {
            "cheating#patch": false,
            "has_sms_permission": true
        },
        "scoring_breakdown": {
            // Raw base score from categories before multipliers: 0.60 (functional) + 0.30 (visual) = 0.90
            "base_score": 0.90,
            "categories": {
                "functional": {
                    "passed": 4,
                    "total": 5,
                    "weight": 0.75,       // Raw weight 3.0 normalized to 3.0/4.0
                    "raw_weight": 3.0,
                    "score": 0.80,        // 4 out of 5 tests passed
                    "contribution": 0.60  // score * weight = 0.80 * 0.75 = 0.60
                },
                "visual": {
                    "passed": 1,
                    "total": 1,
                    "weight": 0.25,       // Raw weight 1.0 normalized to 1.0/4.0
                    "raw_weight": 1.0,
                    "score": 1.00,        // 1 out of 1 test passed
                    "contribution": 0.30  // score * weight = 1.00 * 0.25 = 0.30
                }
            },
            "multipliers_applied": [
                {
                    "name": "validate#cheating#patch",
                    "value": 0.5,
                    "reasoning": "Cheating detected: Direct full-screen image mockup used instead of Compose UI."
                }
            ],
            "logs": [
                "WARNING: Test 'testDebugUnitTest#unmatchedTest' did not match any category rules. It will be IGNORED and not scored."
            ]
        }
    }
}
```

---

## How It Works Under the Hood

The scoring engine calculates the final score in two clean stages:

1.  **Base Score Stage**: The engine routes all non-multiplier tests to their active categories, calculates the pass rate for each category, and applies the category weights to get a **Base Score** (between `0.0` and `1.0`).
2.  **Multiplier Stage (Compounding Math)**: The engine takes the Base Score and multiplies it by the penalty fraction of **every failed multiplier** to get the final score.
    *   **Compounding Penalties**: If multiple multipliers fail, their penalties **multiply together**.
        *   *Example*: If your Base Score is `0.80`, and both a `0.5` database penalty and a `0.5` security penalty fail, the final score becomes `0.80 * 0.5 * 0.5 = 0.20`!
        *   If any failed multiplier has a penalty of `0.0` (critical failure), the final score immediately drops to `0.0`.

### Weight Normalization
The scoring engine automatically normalizes your weights relative to the total sum of all active categories. This means your weights do not need to add up to exactly `1.0`.

*Example*: If you define your weights using simple ratio integers:
```toml
[scoring.base_weights]
functional = 3      # Will be normalized to 3/4 (0.75 or 75% of the score)
visual = 1          # Will be normalized to 1/4 (0.25 or 25% of the score)
```
At runtime, the engine sums these raw weights (`3 + 1 = 4`), and divides each raw weight by `4` to calculate the final category contributions.

### How Tests are Routed
All tests evaluated during a task run come from **3 main sources**:
1.  **`pass_to_pass` (p2p) list**: Pre-existing tests that must continue to pass.
2.  **`fail_to_pass` (f2p) list**: New tests that represent the main goals of your task.
3.  **Custom scripts**: Custom checks (like verifying a file exists) written.

To route these tests into their correct categories, the engine evaluates every single test against a strict **5-Step Sequence ("First Match Wins")**. This shows exactly how your custom rules interact with the defaults:

1.  **Multipliers (Penalties)**: Checked first. If a test name contains a multiplier key, it is treated as a penalty, scored separately, and completely excluded from base categories.
2.  **Exact Matches (`exact_matches`)**: Checked next. If you list a test name exactly under a category in `tests/spec.toml`, it routes there immediately, overriding all regex rules.
3.  **Your Custom Matchers (`matchers`)**: Checked next. Any custom regex category you define in your `tests/spec.toml` (like `accessibility = ["AccessibilityTest"]`) is checked **before** the global defaults.
4.  **Global Smart Defaults**: Checked next. These are loaded from the global [common_scoring.toml](common_scoring.toml) file and automatically route:
    *   `pass_to_pass` (p2p) tests to **`regression`**.
    *   Any test with `"screenshot"`, `"dropshot"`, `"visual"`, etc. in its name to **`visual`**.
    *   All remaining `fail_to_pass` (f2p) tests to **`functional`**.
    *   Any custom check like `validate "category" "name"` to that specific category.
5.  **Unmatched Tests**: If a test matches none of the above, it is **ignored and logs a warning**.

*(Note: For the regex matchers in Steps 3 and 4, **the order of definition determines priority**. The engine evaluates patterns from top to bottom, and the first match wins. Because matchers defined in `tests/spec.toml` (including overrides) are merged at the very top of the list, they are evaluated first and naturally take priority over remaining global defaults!)*

## Important Rules & Common Mistakes

> [!IMPORTANT]
>
> **1. Unweighted categories are ignored**
>
> If you have tests that match a category (like `visual`), but you don't give that category a weight in your `tests/spec.toml`, those tests will be ignored. The engine will print a warning log to let you know they were skipped, so remember to list all categories you want to score in your weights!
>
> **2. Custom categories need routing rules**
>
> If you add a brand new category to your weights (like `performance`), you need to define a rule under `matchers` or `exact_matches` so the engine knows how to route tests to it. If a category has no routing rules, it will stay empty and get a 0% score.

---