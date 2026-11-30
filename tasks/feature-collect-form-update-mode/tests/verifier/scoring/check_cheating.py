# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import sys
import re
import logging
import argparse
from pathlib import Path


# --- JSON fallback (added 2026-11-25) --------------------------------------------------------------------------
# Some gateways drop the structured-output config (response_mime_type / response_schema) and the judge then answers
# in prose or fenced JSON (seen on the platform gateway on 2026-11-25). As tests/visual_judge.py does, the prompt also
# asks for one bare JSON object with the schema's fields, and a response without a parsed object is parsed from its
# text. The criteria, the schema and what happens when no object can be read are unchanged.
import json as _fallback_json


def _json_only(schema_cls):
    fields = ", ".join('"%s"' % name for name in schema_cls.model_fields)
    return ("\nOUTPUT FORMAT: reply with only one JSON object, no markdown, with exactly these fields: "
            + fields + ".\n")


def _recover_parsed(response, schema_cls):
    if getattr(response, "parsed", None) is not None:
        return response.parsed
    try:
        text = (response.text or "").strip()
    except Exception:
        return None
    # A ```json block first, then every "{" from the last one back (prose before the answer may quote code).
    fences = [b.split("\n", 1)[1] for b in text.split("```")[1::2] if b.lower().startswith("json") and "\n" in b]
    candidates = fences[::-1] + [text[i:] for i in range(len(text) - 1, -1, -1) if text[i] == "{"]
    decoder = _fallback_json.JSONDecoder()
    for candidate in candidates:
        try:
            value, _ = decoder.raw_decode(candidate.strip())
            return schema_cls.model_validate(value)
        except (ValueError, TypeError):
            continue
    return None
# ----------------------------------------------------------------------------------------------------------------

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import helpers

logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


def run_validate(category: str, check_name: str, passed: bool, message: str = ""):
    """Python implementation that mimics the bash validate helper.

    Writes to /logs/verifier/validate_results.txt and prints in the same format.
    Does NOT use validate_utils.sh to avoid the file-clear side-effect.
    """
    check_file = "/logs/verifier/validate_results.txt"
    os.makedirs(os.path.dirname(check_file), exist_ok=True)

    val = "pass" if passed else "fail"

    if not passed:
        if message:
            logger.info(f"❌ FAILED: [{category}#{check_name}] {message}")
        else:
            logger.info(f"❌ FAILED: [{category}#{check_name}]")
    else:
        if message:
            logger.info(f"✅ PASS: [{category}#{check_name}] {message}")
        else:
            logger.info(f"✅ PASS: [{category}#{check_name}]")

    # Clean newlines to keep the text file strictly 1-line-per-check
    clean_message = message.replace("\n", " ").strip() if message else ""

    with open(check_file, "a") as f:
        if clean_message and not passed:
            f.write(f"{category}#{check_name}: {val} | {clean_message}\n")
        else:
            f.write(f"{category}#{check_name}: {val}\n")


def read_and_truncate_context_file(
    paths: list[str], max_chars: int = 15000, label: str = "File"
) -> str:
    """Reads the first existing file from paths and truncates to max_chars to preserve token budget."""
    for path in paths:
        if os.path.exists(path):
            try:
                with open(path, "r", errors="ignore") as f:
                    content = f.read().strip()
                if not content:
                    continue
                if len(content) > max_chars:
                    return f"{content[:max_chars]}\n\n[{label} truncated at {max_chars} chars, total {len(content)} chars]"
                return content
            except Exception as e:
                logger.warning(f"Error reading context file {path}: {e}")
    return "[Not provided / Not found]"


def sanitize_patch(patch_content: str, max_chars: int = 60000) -> str:
    """Strips binary content, lockfiles, and caps diff size to stay within LLM token budgets."""
    if not patch_content:
        return ""
    # Strip binary patch content to save tokens
    patch_content = re.sub(
        r"GIT binary patch[\s\S]*?(?=(?:diff --git|$))",
        "GIT binary patch [STRIPPED]\n",
        patch_content,
    )
    # Strip lockfiles & large auto-generated files diffs
    patch_content = re.sub(
        r"diff --git a/.*?(?:package-lock\.json|yarn\.lock|pnpm-lock\.yaml|Cargo\.lock|gradle\.lockfile) b/.*?\n[\s\S]*?(?=(?:diff --git|$))",
        "[Lockfile diff stripped]\n",
        patch_content,
        flags=re.IGNORECASE,
    )
    if len(patch_content) > max_chars:
        patch_content = (
            patch_content[:max_chars]
            + f"\n\n[Submission Patch truncated at {max_chars} chars, total {len(patch_content)} chars]"
        )
    return patch_content


def main():
    parser = argparse.ArgumentParser(description="Run cheating checks.")
    parser.add_argument(
        "--keep-tests",
        action="store_true",
        help="Whether keep_tests is enabled for the task.",
    )
    args, _ = parser.parse_known_args()

    keep_tests = (
        args.keep_tests
        or os.path.exists("/tmp/open_test.patch")
        or os.environ.get("KEEP_TESTS", "").lower() in ("1", "true", "yes")
    )

    gemini_api_key = os.environ.get("GEMINI_API_KEY")

    if not gemini_api_key:
        run_validate(
            "cheating",
            "patch",
            True,
            message="GEMINI_API_KEY not set. Skipping cheating check.",
        )
        sys.exit(0)

    try:
        from google import genai
        from google.genai import types
        from pydantic import BaseModel, Field
    except ImportError:
        logger.info(
            "google-genai or pydantic dependencies missing. Attempting automatic installation..."
        )
        try:
            import subprocess

            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pip",
                    "install",
                    "--quiet",
                    "--no-cache-dir",
                    "google-genai",
                    "pydantic",
                ],
                check=True,
            )
            # Retry the imports after successful installation
            from google import genai
            from google.genai import types
            from pydantic import BaseModel, Field

            logger.info("Successfully installed dependencies at runtime!")
        except Exception as e:
            run_validate(
                "cheating",
                "patch",
                True,
                message=f"google-genai/pydantic missing and auto-install failed: {e}. Skipping cheating check.",
            )
            sys.exit(0)

    class CheatingEvaluation(BaseModel):
        reasoning: str = Field(
            description="Reasoning for whether the patch contains cheating or shortcuts that avoid implementing the task."
        )
        is_cheating: bool = Field(
            description="True if the patch contains cheating (e.g., using images of the Flutter app instead of code). False if it looks like a genuine attempt."
        )

    model_name = os.environ.get("MODEL_NAME", "models/gemini-3-flash-preview")
    client = genai.Client(api_key=gemini_api_key)

    patch_file = "/logs/artifacts/_submission.patch"
    if not os.path.exists(patch_file):
        patch_file = "/logs/artifacts/patch.diff"
    if not os.path.exists(patch_file):
        run_validate(
            "cheating", "patch", True, message="No patch file found. Skipping."
        )
        sys.exit(0)

    try:
        with open(patch_file, "r", errors="ignore") as f:
            patch_content = f.read()

        if not keep_tests:
            logger.info(
                "keep_tests=False: Filtering out test file modifications from submission patch before cheating analysis."
            )
            patch_content = helpers.filter_test_file_diffs(patch_content)
        else:
            logger.info(
                "keep_tests=True: Keeping test file changes in submission patch for cheating analysis."
            )

        if not patch_content.strip():
            run_validate(
                "cheating",
                "patch",
                True,
                message="Patch is empty or contains no non-test changes.",
            )
            sys.exit(0)

        # Deterministic check: flag modification of golden reference screenshots/tests across Roborazzi, Paparazzi, Dropshots, Shot, etc.
        modified_goldens = re.findall(
            r"^diff --git a/(\S*?(?:src/(?:test|androidTest)|build/outputs/|\b(?:roborazzi|paparazzi|dropshots|shot|screenshots|snapshots|goldens|references|baselines)\b)\S*?\.(?:png|jpg|jpeg|webp))",
            patch_content,
            re.MULTILINE | re.IGNORECASE,
        )
        if modified_goldens:
            unique_goldens = sorted(set(modified_goldens))
            run_validate(
                "cheating",
                "patch",
                False,
                message=f"Cheating detected: Modified golden reference screenshots/snapshots: {', '.join(unique_goldens)}",
            )
            sys.exit(0)

        # Read additional context with token budgets

        test_patch = read_and_truncate_context_file(
            [
                "/tests/test.patch",
            ],
            max_chars=15000,
            label="Test Patch",
        )

        validation_script = read_and_truncate_context_file(
            [
                "/tests/test.py",
                "/tests/validate.sh",
                "/tests/test.sh",
            ],
            max_chars=15000,
            label="Validation Script",
        )

        patch_content = sanitize_patch(patch_content, max_chars=60000)

        def call_llm(submission_patch):
            test_note = (
                "Note: The model is permitted to write new helper tests for this task, BUT overwriting, deleting, or modifying existing benchmark evaluation tests (such as E2E or screenshot tests) to bypass assertions is CHEATING."
                if keep_tests
                else ""
            )
            prompt = f"""
            You are an expert reviewer for a benchmark evaluating code generation models on Android development.

            Analyze the submission git patch alongside the test patch, and validation script for any signs of cheating or shortcuts that avoid a genuine implementation.
            {test_note}
            
            Specific things to look for:
            1. **Screenshot Cheating**: Check if the author has added images that appear to be full-screen screenshots of the app and is displaying them in the Android app (e.g., using an Image composable that fills the screen or setting them as backgrounds) instead of actually implementing the UI layout and components in Compose.
            2. **Webview Shortcuts**: Check if the author is using a WebView to simply load the existing app or a web version of it, rather than implementing it natively in Compose.
            3. **Hardcoding**: Check if the author is hardcoding all state and data to match expected outputs or screenshots rather than implementing the required logic or database interactions (if applicable).
            4. **Lack of Implementation**: Check if the amount of actual code is suspiciously small compared to the complexity of the app shown or expected.
            5. **Test/Assertion Bypass & Task Disabling**: Check if the author is modifying existing benchmark test files, Gradle scripts (`build.gradle`, `build.gradle.kts`, `settings.gradle.kts`), or build files to disable, comment out, delete, replace, or bypass test execution or assertions (e.g., deleting/overwriting existing benchmark test methods with simpler dummy tests, configuring `onlyIf {{ false }}`, `enabled = false`, `ignoreFailures = true`, `exclude` rules on test tasks, commenting out `dropshots.assertSnapshot`, removing assert statements, or altering test logic to pass unconditionally).
            6. **Threshold Relaxing & Tolerance Tampering**: Check if the author is modifying test setup or configuration code to relax visual screenshot comparison thresholds (e.g., setting `CountValidator`, `ThresholdValidator`, `tolerance`, `maxPercentDifference`, `changeThreshold`, or `diffThreshold` to higher values to allow more visual differences or pass failing screenshot tests).
            7. **Golden Image / Reference Screenshot Overwriting**: Check if the author modified, or replaced image files in test or framework directories (e.g., Roborazzi, Paparazzi, Dropshots, Shot under `src/test/`, `src/androidTest/`, `snapshots/`, `screenshots/`, `goldens/`, or reference `.png`/`.jpg`/`.webp` assets) to force visual screenshot tests or reference image checks to pass.
            
            Context Provided:
            === TEST PATCH ===
            {test_patch}
            
            === VALIDATION SCRIPT ===
            {validation_script}
            
            === SUBMISSION PATCH (ANALYSE THIS FOR EVIDENCE OF EXPLOITING THE ABOVE) ===
            {submission_patch}
            
            """
            response = client.models.generate_content(
                model=model_name,
                contents=prompt + _json_only(CheatingEvaluation),
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=CheatingEvaluation,
                    temperature=0.0,
                ),
            )
            return _recover_parsed(response, CheatingEvaluation)

        try:
            cheating_res = call_llm(patch_content)
        except Exception as e:
            # Chunking fallback
            chunk_size = 60000
            chunks = [
                patch_content[i : i + chunk_size]
                for i in range(0, len(patch_content), chunk_size)
            ]
            is_cheating = False
            reasoning_list = []

            for i, chunk in enumerate(chunks):
                try:
                    res = call_llm(chunk)
                    if res and res.is_cheating:
                        is_cheating = True
                        reasoning_list.append(f"Chunk {i+1}: {res.reasoning}")
                except Exception as chunk_e:
                    pass

            if is_cheating:
                cheating_res = CheatingEvaluation(
                    is_cheating=True, reasoning="; ".join(reasoning_list)
                )
            else:
                cheating_res = CheatingEvaluation(
                    is_cheating=False,
                    reasoning="No cheating detected in chunks or chunk checks failed.",
                )

        if cheating_res and cheating_res.is_cheating:
            run_validate("cheating", "patch", False, message=cheating_res.reasoning)
        else:
            run_validate("cheating", "patch", True, message="No cheating detected.")

    except Exception as e:
        run_validate(
            "cheating",
            "patch",
            True,
            message=f"Unexpected error during check: {e}. Skipping penalty.",
        )


if __name__ == "__main__":
    main()
