import os
import sys
import json
import argparse
import time
from PIL import Image
from pydantic import BaseModel, Field
from google import genai
from google.genai import types


class VisualEvaluation(BaseModel):
    reasoning: str = Field(
        description="Detailed technical reasoning for the comparison. Distinguish between minor rendering noise and semantic UI failures."
    )
    matches: bool = Field(
        description="True if the Actual UI semantically matches the Reference UI. False if there are missing elements, wrong text, or broken layouts."
    )
    score: float = Field(
        description="A float between 0.0 and 1.0 representing the visual fidelity. 1.0 is perfect, 0.0 is completely wrong."
    )


def evaluate_ui_vision(client, image_list, model="gemini-2.0-flash"):
    """
    Evaluates UI screenshots using an LLM.

    Args:
        client: The genai.Client instance.
        image_list: A list of PIL.Image objects (1 for composite, 2 for Ref/Actual).
        model: The Gemini model name to use.

    Returns:
        VisualEvaluation: The parsed LLM response.
    """
    # Base prompt with criteria and grading examples
    base_prompt = """
    You are an expert UI Quality Assurance Engineer. 
    Analyze the provided UI screenshots to determine if the Actual UI matches the Reference (Expected) UI functionally and semantically.
    
    EVALUATION CRITERIA:
    1. Structural Layout: Are headers, buttons, lists, and navigation elements in the correct positions?
    2. Content Fidelity: Does the text content, including labels and values, match exactly?
    3. Visual Consistency: Are the colors, icons, and overall theme consistent with the original?
    4. State Representation: Does the screen represent the same application state (e.g., empty state vs. populated)?

    GRADING EXAMPLES:
    - 1.0: Semantic match (PASS). If the app UI content matches, score as 1.0. Minor status bar differences do not lower the score.
    - 0.9: Near perfect, minor layout placement differences.
    - 0.8: Good match, some minor differences.
    - 0.6: Okay match, some noticeable differences.
    - 0.4: Poor match, significant differences.
    - 0.2: Very poor match, major differences.
    - 0.0: No match, screenshots are of different apps.

    GUIDELINES:
    - Ignore "Noise": Minor anti-aliasing, 1-2px shifts, slight color rendering differences, and OS status bar elements at the top of the screen (time, battery, signal icons, system status bar overlays) are non-semantic noise. If the app UI content matches, score as PASS (1.0).
    - Flag "Semantic Failures": Missing text, wrong icons, incorrect layout structure, or missing components are hard FAILS.
    """

    if len(image_list) == 1:
        # Composite mode (Ref | Diff | Actual)
        mode_instruction = """
        I have provided a single composite image with three panes:
        1. LEFT: Reference (Expected UI)
        2. MIDDLE: Diff (Visual highlight of differences)
        3. RIGHT: Actual (Generated UI)

        Use the Diff pane to pinpoint discrepancies, then look at the Actual pane to decide if they represent a functional or semantic mismatch.
        """
    else:
        # Separate mode (Ref, Actual)
        mode_instruction = """
        I have provided two separate images:
        1. FIRST IMAGE: Reference (Expected UI)
        2. SECOND IMAGE: Actual (Generated UI)

        Compare the two images directly to identify any functional or semantic mismatches.
        """

    final_prompt = (
        base_prompt
        + mode_instruction
        + "\nRespond with your detailed technical reasoning, a boolean match status, and a fidelity score (0.0 to 1.0)."
    )

    max_retries = 3
    backoff_factor = 2

    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=model,
                contents=image_list + [final_prompt],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=VisualEvaluation,
                    temperature=0.0,
                ),
            )
            return response.parsed
        except Exception as e:
            error_str = str(e).lower()
            is_transient = any(
                keyword in error_str
                for keyword in [
                    "503",
                    "429",
                    "500",
                    "overloaded",
                    "rate limit",
                    "resource exhausted",
                    "unavailable",
                ]
            )
            if is_transient and attempt < max_retries - 1:
                sleep_time = backoff_factor ** (attempt + 1)
                print(
                    f"⚠️ LLM evaluation transient error ({e}). "
                    f"Retrying in {sleep_time}s (Attempt {attempt + 1}/{max_retries})...",
                    file=sys.stderr,
                )
                time.sleep(sleep_time)
            else:
                raise e


def main():
    parser = argparse.ArgumentParser(
        description="LLM-as-a-Judge for UI comparison. Supports composite diff images or separate Ref/Actual pairs."
    )
    parser.add_argument(
        "image_paths",
        nargs="+",
        help="Path to the Dropshots diff image (Ref | Diff | Actual) OR two paths: [reference_image, actual_image]",
    )
    parser.add_argument(
        "--model", default="gemini-2.0-flash", help="Gemini model to use"
    )

    args = parser.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY environment variable not set.")
        sys.exit(1)

    if len(args.image_paths) > 2:
        print(
            "ERROR: Too many image paths provided. Provide either 1 (composite) or 2 (ref, actual)."
        )
        sys.exit(1)

    image_list = []
    for path in args.image_paths:
        if not os.path.exists(path):
            print(f"ERROR: Image not found at {path}")
            sys.exit(1)
        try:
            image_list.append(Image.open(path))
        except Exception as e:
            print(f"ERROR: Failed to open image at {path}: {e}")
            sys.exit(1)

    client = genai.Client(api_key=api_key)

    try:
        res = evaluate_ui_vision(client, image_list, model=args.model)
        if res:
            # Output the result in a clean format for scripts to parse
            # Format: <status> <score> <reasoning>
            status = "true" if res.matches else "false"
            score = 1.0 if res.matches else res.score
            print(f"{status} {score:.2f} {res.reasoning}")
        else:
            print("false 0.00 Failed to parse LLM response")

    except Exception as e:
        print(f"false 0.00 Error during LLM evaluation: {str(e)}")


if __name__ == "__main__":
    main()
