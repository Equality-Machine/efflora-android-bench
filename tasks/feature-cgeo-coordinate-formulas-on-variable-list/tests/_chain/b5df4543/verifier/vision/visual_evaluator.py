import os
import glob
import subprocess
import sys
import json
import re
import argparse
from benchmark import STATUS_DESCRIPTIONS, Status


def get_passed_tests_from_log(log_file, test_classes, test_cases):
    """Reads evaluator log to count which dropshots tests passed natively."""
    passed_tests = set()
    if not os.path.exists(log_file):
        print(f"Warning: Evaluator log not found at {log_file}")
        return passed_tests

    test_cases_set = set(test_cases)

    try:
        with open(log_file, "r", encoding="utf-8") as f:
            lines = f.readlines()

            in_passed_section = False
            for line in lines:
                if "--- Passed Tests" in line:
                    in_passed_section = True
                    continue
                elif "--- Failed Tests" in line or "--- Metrics" in line:
                    in_passed_section = False
                    continue

                if in_passed_section:
                    # 1. Match by class
                    matched = False
                    for test_class in test_classes:
                        if test_class in line:
                            # Match pattern like: Test some_method(com.example.SomeClass)
                            match = re.search(
                                r"Test\s+([a-zA-Z0-9_]+)\("
                                + re.escape(test_class)
                                + r"\)",
                                line,
                            )
                            if match:
                                test_method = match.group(1)
                                passed_tests.add(f"{test_class}#{test_method}")
                                matched = True
                                break
                    if matched:
                        continue

                    # 2. Match by exact test case
                    for tc in test_cases_set:
                        if "#" in tc:
                            tc_class, tc_method = tc.split("#", 1)
                            if tc_class in line and f"Test {tc_method}(" in line:
                                passed_tests.add(tc)
                                break
                        else:
                            # Match just by method name
                            match = re.search(
                                r"Test\s+" + re.escape(tc) + r"\((.*?)\)", line
                            )
                            if match:
                                tc_class = match.group(1)
                                passed_tests.add(f"{tc_class}#{tc}")
                                break
    except Exception as e:
        print(f"Warning: Failed to parse evaluator log: {e}")

    return passed_tests


def main():
    parser = argparse.ArgumentParser(
        description="Evaluates visual test results using LLM Judge."
    )
    parser.add_argument(
        "--expected-count",
        type=int,
        default=None,
        help="Total number of screens expected to pass. Defaults to total screens found.",
    )
    parser.add_argument(
        "--test-class",
        type=str,
        nargs="+",
        default=[],
        help="Full class name(s) of the visual tests.",
    )
    parser.add_argument(
        "--test-case",
        type=str,
        nargs="+",
        default=[],
        help="Specific test cases to count as native passes.",
    )
    parser.add_argument(
        "--image-name",
        type=str,
        nargs="+",
        default=[],
        help="Expected screenshot image names (without extension) corresponding to the test cases.",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=os.environ.get("MODEL_NAME", "gemini-3.5-flash"),
        help="Model to use for judging.",
    )
    parser.add_argument(
        "--diff-dir",
        type=str,
        default=os.environ.get("AGENT_DIFF_DIR"),
        help="Directory containing Dropshots diffs.",
    )
    parser.add_argument(
        "--ref-dir",
        type=str,
        default=os.environ.get("REFERENCE_IMAGE_DIR"),
        help="Directory containing reference (expected) images.",
    )
    parser.add_argument(
        "--actual-dir",
        type=str,
        default=os.environ.get("ACTUAL_IMAGE_DIR"),
        help="Directory containing actual (generated) images.",
    )
    parser.add_argument(
        "--log-file",
        type=str,
        default=os.environ.get("EVALUATOR_LOG", "/logs/verifier/test-stdout.txt"),
        help="Path to the test evaluator log.",
    )
    parser.add_argument(
        "--llm-judge-script",
        type=str,
        default=os.environ.get(
            "LLM_JUDGE_SCRIPT", "/tests/verifier/vision/llm_visual_judge.py"
        ),
        help="Path to the LLM judge script.",
    )
    parser.add_argument(
        "--reward-dir",
        type=str,
        default=os.environ.get("REWARD_DIR", "/logs/verifier"),
        help="Path to reward directory.",
    )
    parser.add_argument(
        "--artifacts-dir",
        type=str,
        default="/logs/artifacts",
        help="Path to artifacts directory.",
    )
    parser.add_argument(
        "--validate-results-file",
        type=str,
        default=None,
        help="Path of the file where results will be added.",
    )

    args = parser.parse_args()

    # 1. Get native passed count from the logs
    native_passed_tests = set()
    native_passed_count = 0
    if args.test_class or args.test_case:
        native_passed_tests = get_passed_tests_from_log(
            args.log_file, args.test_class, args.test_case
        )
        native_passed_count = len(native_passed_tests)
        print(f"Found {native_passed_count} natively passed tests in log.")
    else:
        print("No test-class or test-case provided, skipping native log parsing.")

    # 2. Get list of images to evaluate
    eval_tasks = []  # List of lists: [[path1], [path1, path2], ...]

    # Case A: Separate Ref and Actual directories provided
    if (
        args.ref_dir
        and args.actual_dir
        and os.path.exists(args.ref_dir)
        and os.path.exists(args.actual_dir)
    ):
        print(
            f"Using separate directories for evaluation: Ref={args.ref_dir}, Actual={args.actual_dir}"
        )
        actual_images = glob.glob(os.path.join(args.actual_dir, "*.png"))
        for actual_path in actual_images:
            filename = os.path.basename(actual_path)
            ref_path = os.path.join(args.ref_dir, filename)
            if os.path.exists(ref_path):
                eval_tasks.append([ref_path, actual_path])
            else:
                print(
                    f"Warning: Reference image not found for {filename} in {args.ref_dir}"
                )

    # Case B: Fallback to diff-dir (composite images)
    elif args.diff_dir and os.path.exists(args.diff_dir):
        print(f"Using composite diff directory for evaluation: {args.diff_dir}")
        diff_images = glob.glob(os.path.join(args.diff_dir, "*.png"))
        for diff_path in diff_images:
            filename = os.path.basename(diff_path)
            image_key = os.path.splitext(filename)[0]

            is_match = False
            if not args.image_name:
                is_match = True
            elif image_key in args.image_name:
                is_match = True

            if is_match:
                eval_tasks.append([diff_path])

    print(f"Found {len(eval_tasks)} visual tasks to evaluate using LLM Judge...")

    # 3. Handle expected count
    expected_count = args.expected_count
    if expected_count is None:
        expected_count = len(eval_tasks) + native_passed_count
        print(f"Expected count not provided, defaulting to {expected_count}")

    # 4. Run LLM judge on images
    llm_passed_count = 0
    total_fidelity_score = float(native_passed_count)  # Native passes get full fidelity
    results_detail = []

    for task_paths in eval_tasks:
        image_name = os.path.basename(task_paths[-1])  # Use actual or diff filename

        result = subprocess.run(
            ["python3", args.llm_judge_script] + task_paths + ["--model", args.model],
            capture_output=True,
            text=True,
        )

        if result.returncode != 0:
            error_msg = result.stderr.strip() or result.stdout.strip()
            print(
                f"FAIL: {image_name} (LLM Judge script failed with exit code {result.returncode}: {error_msg})"
            )
            results_detail.append(
                {
                    "image": image_name,
                    "status": "fail",
                    "method": "llm_error",
                    "score": 0.0,
                }
            )
            continue

        output_parts = result.stdout.strip().split(maxsplit=2)
        if len(output_parts) < 2:
            print(
                f"FAIL: {image_name} (LLM Judge script returned malformed output: {result.stdout.strip()})"
            )
            results_detail.append(
                {
                    "image": image_name,
                    "status": "fail",
                    "method": "llm_error",
                    "score": 0.0,
                }
            )
            continue

        status = output_parts[0]
        try:
            score = float(output_parts[1])
        except ValueError:
            print(
                f"FAIL: {image_name} (LLM Judge returned invalid score: {output_parts[1]})"
            )
            results_detail.append(
                {
                    "image": image_name,
                    "status": "fail",
                    "method": "llm_error",
                    "score": 0.0,
                }
            )
            continue

        reasoning = (
            output_parts[2] if len(output_parts) > 2 else "No reasoning provided."
        )

        total_fidelity_score += score

        if status == "true":
            print(f"PASS: {image_name} (LLM Score: {score:.2f})")
            llm_passed_count += 1
            results_detail.append(
                {
                    "image": image_name,
                    "status": "pass",
                    "method": "llm",
                    "score": score,
                    "reasoning": reasoning,
                }
            )
        else:
            print(f"FAIL: {image_name} (LLM Score: {score:.2f})")
            print(f"      Reasoning: {reasoning}")
            results_detail.append(
                {
                    "image": image_name,
                    "status": "fail",
                    "method": "llm",
                    "score": score,
                    "reasoning": reasoning,
                }
            )

    total_successes = native_passed_count + llm_passed_count

    # In case there were more tests run or diffs found than expected, cap the percentages
    effective_total = max(expected_count, total_successes)

    binary_score_percentage = (
        (total_successes / expected_count) * 100 if expected_count > 0 else 0
    )
    fidelity_score_percentage = (
        (total_fidelity_score / effective_total) * 100 if effective_total > 0 else 0
    )

    print("\n" + "=" * 50)
    print(f"EXPECTED SCREENS: {expected_count}")
    print(f"NATIVE PASSES: {native_passed_count}")
    print(f"LLM PASSES: {llm_passed_count}")
    print(
        f"TOTAL VISUAL PASS RATE: {total_successes}/{expected_count} ({binary_score_percentage:.2f}%)"
    )
    print(f"AVG FIDELITY SCORE: {fidelity_score_percentage:.2f}%")
    print("=" * 50 + "\n")

    # Save results
    results_data = {
        "visual_passed": total_successes,
        "visual_total": expected_count,
        "binary_score_percentage": binary_score_percentage,
        "fidelity_score_percentage": fidelity_score_percentage,
        "details": results_detail,
    }

    os.makedirs(args.reward_dir, exist_ok=True)

    with open(os.path.join(args.reward_dir, "visual_score.json"), "w") as f:
        json.dump(results_data, f, indent=2)

    # Finalize global results based on expected count
    visual_passed = total_successes >= expected_count

    if args.validate_results_file:
        try:
            # Ensure directory exists
            os.makedirs(
                os.path.dirname(os.path.abspath(args.validate_results_file)),
                exist_ok=True,
            )
            with open(args.validate_results_file, "a") as f:
                written_entries = 0

                # 1. Write native passes (score is 1.0)
                for test_name in native_passed_tests:
                    key = test_name.replace("#", "_")
                    f.write(f"visual#{key}: 1.0\n")
                    written_entries += 1

                # 2. Write LLM evaluated (use raw float score)
                for detail in results_detail:
                    key = os.path.splitext(detail["image"])[0]
                    f.write(f"visual#{key}: {detail['score']:.2f}\n")
                    written_entries += 1

                # 3. Write missing if any (score is 0.0)
                if expected_count > written_entries:
                    missing_count = expected_count - written_entries
                    for i in range(1, missing_count + 1):
                        f.write(f"visual#missing_screenshot_{i}: 0.0\n")

            print(f"Wrote detailed visual status to {args.validate_results_file}")
        except Exception as e:
            print(f"Warning: Could not write to {args.validate_results_file}: {e}")

    if visual_passed:
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
