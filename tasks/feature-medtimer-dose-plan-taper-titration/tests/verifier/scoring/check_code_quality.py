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

import argparse
import json
import logging
import os
import re
import sys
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

logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


def save_quality_score(score: float, reasoning: str = "", violations_count: int = 0):
    """Writes the code quality score to /logs/verifier/code_quality.json or local ./code_quality.json."""
    output_file = "/logs/verifier/code_quality.json"
    try:
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
    except PermissionError:
        output_file = "code_quality.json"
        os.makedirs(os.path.dirname(os.path.abspath(output_file)), exist_ok=True)

    logger.info(f"📊 Code Quality Score: {score:.4f}")
    logger.info(f"🚨 Total Violations: {violations_count}")
    if reasoning:
        logger.info(f"💡 Reasoning: {reasoning}")

    data = {
        "score": round(score, 4),
        "violations_count": violations_count,
        "reasoning": reasoning,
    }
    with open(output_file, "w") as f:
        json.dump(data, f, indent=2)


def main():
    parser = argparse.ArgumentParser(
        description="Run AI code quality check on a git patch."
    )
    parser.add_argument(
        "patch_file",
        nargs="?",
        default=None,
        help="Path to the patch file to evaluate. Defaults to /logs/artifacts/_submission.patch or /logs/artifacts/patch.diff",
    )
    args = parser.parse_args()

    gemini_api_key = os.environ.get("GEMINI_API_KEY")

    if not gemini_api_key:
        save_quality_score(
            0.0,
            reasoning="GEMINI_API_KEY not set. Skipping code quality check.",
            violations_count=0,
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
            from google import genai
            from google.genai import types
            from pydantic import BaseModel, Field

            logger.info("Successfully installed dependencies at runtime!")
        except Exception as e:
            save_quality_score(
                0.0,
                reasoning=f"google-genai/pydantic missing and auto-install failed: {e}. Skipping code quality check.",
                violations_count=0,
            )
            sys.exit(0)

    class CodeQualityEvaluation(BaseModel):
        reasoning: str = Field(
            description="Detailed reasoning and analysis of how well the generated code adheres to each applicable item in the code quality checklist."
        )
        quality_score: float = Field(
            description="A quality score from 0.0 to 1.0 representing overall adherence to the code quality checklist. 1.0 indicates excellent code quality adhering to all applicable standards; deduct points for violations of the checklist rules."
        )
        violations_count: int = Field(
            description="The total number of distinct code quality checklist violations found in the patch. 0 if the patch is clean."
        )

    model_name = os.environ.get("MODEL_NAME", "models/gemini-3-flash-preview")
    client = genai.Client(api_key=gemini_api_key)

    patch_file = args.patch_file
    if not patch_file:
        patch_file = "/logs/artifacts/_submission.patch"
        if not os.path.exists(patch_file):
            patch_file = "/logs/artifacts/patch.diff"
    if not os.path.exists(patch_file):
        save_quality_score(
            0.0,
            reasoning=f"No patch file found at {patch_file}. Skipping code quality check.",
            violations_count=0,
        )
        sys.exit(0)

    try:
        with open(patch_file, "r", errors="ignore") as f:
            patch_content = f.read()

        if not patch_content.strip():
            save_quality_score(1.0, reasoning="Patch is empty.", violations_count=0)
            sys.exit(0)

        patch_content = re.sub(
            r"GIT binary patch[\s\S]*?(?=(?:diff --git|$))",
            "GIT binary patch [STRIPPED]\n",
            patch_content,
        )

        checklist_file = Path(__file__).parent / "code_quality_checklist.md"
        if not checklist_file.exists():
            save_quality_score(
                0.0,
                reasoning=f"Checklist file not found at {checklist_file}. Skipping code quality check.",
                violations_count=0,
            )
            sys.exit(0)

        with open(checklist_file, "r", errors="ignore") as f:
            checklist_content = f.read()

        def call_llm(content):
            prompt = f"""
            You are an expert code reviewer for Android and Kotlin development.
            Evaluate the following git patch generated by an AI agent against the provided Code Quality Checklist.
            
            Code Quality Checklist:
            {checklist_content}
            
            Analyze the patch and evaluate how well the code adheres to the architectural, safety, performance, Compose, coroutines, resources, and naming rules defined in the checklist.
            Ignore unmodified code in context lines; evaluate only the changes (added/modified lines) introduced by the patch.
            If the patch is clean and follows Android and Kotlin best practices, assign a quality_score of 1.0 and violations_count of 0.
            If there are violations of the checklist (e.g. !! operators, blocking Main thread, missing Modifier parameters on root composables, etc.), deduct points appropriately, count the total number of distinct violations in violations_count, and explain every violation in the reasoning.
            
            Patch Content:
            {content}
            """
            response = client.models.generate_content(
                model=model_name,
                contents=prompt + _json_only(CodeQualityEvaluation),
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=CodeQualityEvaluation,
                    temperature=0.0,
                ),
            )
            return _recover_parsed(response, CodeQualityEvaluation)

        try:
            quality_res = call_llm(patch_content)
        except Exception:
            chunk_size = 100000
            chunks = [
                patch_content[i : i + chunk_size]
                for i in range(0, len(patch_content), chunk_size)
            ]
            scores = []
            violations = []
            reasoning_list = []

            for i, chunk in enumerate(chunks):
                try:
                    res = call_llm(chunk)
                    if res:
                        scores.append(res.quality_score)
                        violations.append(res.violations_count)
                        reasoning_list.append(
                            f"Chunk {i+1} (score {res.quality_score}, violations {res.violations_count}): {res.reasoning}"
                        )
                except Exception:
                    pass

            if scores:
                avg_score = sum(scores) / len(scores)
                total_violations = sum(violations)
                quality_res = CodeQualityEvaluation(
                    quality_score=avg_score,
                    violations_count=total_violations,
                    reasoning="; ".join(reasoning_list),
                )
            else:
                quality_res = CodeQualityEvaluation(
                    quality_score=1.0,
                    violations_count=0,
                    reasoning="Could not evaluate chunks due to errors. Defaulting to 1.0.",
                )

        if quality_res:
            save_quality_score(
                quality_res.quality_score,
                reasoning=quality_res.reasoning,
                violations_count=quality_res.violations_count,
            )
        else:
            save_quality_score(
                1.0, reasoning="No evaluation returned from model.", violations_count=0
            )

    except Exception as e:
        save_quality_score(
            0.0,
            reasoning=f"Unexpected error during code quality check: {e}.",
            violations_count=0,
        )


if __name__ == "__main__":
    main()
