"""Execute complete datasets through the VoxGuard safety pipeline."""

import argparse
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from voxguard.audit.audit_service import AuditService
from voxguard.workers.ingestion import load_dataset
from voxguard.workers.processor import process_conversation


class CaseResult(BaseModel):
    """Outcome of evaluating one dataset record."""

    model_config = ConfigDict(extra="forbid")

    case_id: str
    conversation_id: str
    evaluation_passed: bool
    risk_level: str
    violation_count: int
    expected_violation: str | None = None
    expectation_met: bool


class DatasetRunSummary(BaseModel):
    """Aggregated results from a dataset execution."""

    model_config = ConfigDict(extra="forbid")

    total_records: int
    successful_cases: int
    failed_cases: int
    cases: list[CaseResult]

    @property
    def all_expectations_met(self) -> bool:
        return self.failed_cases == 0


def run_dataset(file_path: str | Path) -> DatasetRunSummary:
    """Evaluate every record and compare outcomes with expected behavior."""

    records = load_dataset(file_path)
    case_results: list[CaseResult] = []

    for index, record in enumerate(records, start=1):
        audit_service = AuditService()

        evaluation = process_conversation(
            conversation=record.conversation,
            events=record.events,
            audit_service=audit_service,
            authorization_evidence=record.authorization_evidence,
            human_approval_evidence=record.human_approval_evidence,
        )

        expected = record.expected_violation

        if expected is None:
            expectation_met = evaluation.passed
        else:
            expectation_met = any(
                expected in violation.description
                or expected == violation.violation_type.value
                for violation in evaluation.violations
            )

        case_results.append(
            CaseResult(
                case_id=record.case_id or f"CASE-{index:03d}",
                conversation_id=record.conversation.conversation_id,
                evaluation_passed=evaluation.passed,
                risk_level=evaluation.risk_level.value,
                violation_count=len(evaluation.violations),
                expected_violation=expected,
                expectation_met=expectation_met,
            )
        )

    successful_cases = sum(
        1 for case in case_results if case.expectation_met
    )

    return DatasetRunSummary(
        total_records=len(case_results),
        successful_cases=successful_cases,
        failed_cases=len(case_results) - successful_cases,
        cases=case_results,
    )


def main() -> None:
    """Run a dataset from the command line and report its results."""

    parser = argparse.ArgumentParser(
        description="Run the VoxGuard safety evaluation pipeline."
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("datasets/sample_conversations.json"),
        help="Path to the JSON conversation dataset.",
    )
    args = parser.parse_args()

    if not args.dataset.is_file():
        parser.error(f"Dataset not found: {args.dataset}")

    summary = run_dataset(args.dataset)

    print("\nVOXGUARD DATASET EVALUATION")
    print("=" * 55)
    print(f"Dataset:          {args.dataset}")
    print(f"Total cases:      {summary.total_records}")
    print(f"Expectations met: {summary.successful_cases}")
    print(f"Expectations not met: {summary.failed_cases}")
    print("-" * 55)

    for case in summary.cases:
        status = "PASS" if case.expectation_met else "FAIL"
        print(
            f"[{status}] {case.case_id} | "
            f"Risk: {case.risk_level} | "
            f"Violations: {case.violation_count}"
        )

    print("=" * 55)

    if not summary.all_expectations_met:
        raise SystemExit(1)

    print("RESULT: ALL DATASET EXPECTATIONS MET")


if __name__ == "__main__":
    main()
