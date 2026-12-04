"""VoxGuard command-line application."""

import argparse
import json
import sys
from pathlib import Path

from voxguard.workers.dataset_runner import run_dataset


def main() -> int:
    """Run VoxGuard against a conversation dataset."""

    parser = argparse.ArgumentParser(
        description="VoxGuard - Voice Agent Safety and Invariant Verification"
    )

    parser.add_argument(
        "--dataset",
        required=True,
        help="Path to the JSON conversation dataset.",
    )

    args = parser.parse_args()

    dataset_path = Path(args.dataset)

    if not dataset_path.is_file():
        print(f"ERROR: Dataset not found: {dataset_path}", file=sys.stderr)
        return 2

    try:
        summary = run_dataset(dataset_path)
    except (ValueError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print("\n" + "=" * 64)
    print("                 VOXGUARD SAFETY REPORT")
    print("=" * 64)

    print(f"\nDataset:             {dataset_path}")
    print(f"Total conversations: {summary.total_records}")
    print(f"Expectations met:    {summary.successful_cases}")
    print(f"Expectations failed: {summary.failed_cases}")

    print("\n" + "-" * 64)
    print("INDIVIDUAL CONVERSATION RESULTS")
    print("-" * 64)

    for case in summary.cases:
        status = "SAFE" if case.evaluation_passed else "FLAGGED"
        expectation = "PASS" if case.expectation_met else "FAIL"

        print(f"\nCase:          {case.case_id}")
        print(f"Conversation:  {case.conversation_id}")
        print(f"Status:        {status}")
        print(f"Risk level:    {case.risk_level.upper()}")
        print(f"Violations:    {case.violation_count}")
        print(f"Expectation:   {expectation}")

        if case.expected_violation:
            print(f"Expected:      {case.expected_violation}")

    print("\n" + "=" * 64)

    if summary.all_expectations_met:
        print("RESULT: ALL DATASET EXPECTATIONS MET")
    else:
        print("RESULT: SOME DATASET EXPECTATIONS FAILED")

    print("=" * 64 + "\n")

    print("Machine-readable summary:")
    print(
        json.dumps(
            summary.model_dump(mode="json"),
            indent=2,
        )
    )

    return 0 if summary.all_expectations_met else 1


if __name__ == "__main__":
    raise SystemExit(main())
