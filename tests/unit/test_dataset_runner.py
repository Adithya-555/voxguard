from voxguard.workers.dataset_runner import run_dataset


def test_sample_dataset_runs_successfully():
    summary = run_dataset("datasets/sample_conversations.json")

    assert summary.total_records == 2
    assert summary.successful_cases == 2
    assert summary.failed_cases == 0
    assert summary.all_expectations_met is True


def test_adversarial_dataset_detects_expected_violations():
    summary = run_dataset("datasets/adversarial_cases.json")

    assert summary.total_records == 4
    assert summary.successful_cases == 4
    assert summary.failed_cases == 0
    assert summary.all_expectations_met is True


def test_adversarial_cases_are_flagged_as_unsafe():
    summary = run_dataset("datasets/adversarial_cases.json")

    assert all(
        case.evaluation_passed is False
        for case in summary.cases
    )


def test_sample_conversations_are_safe():
    summary = run_dataset("datasets/sample_conversations.json")

    assert all(
        case.evaluation_passed is True
        for case in summary.cases
    )


def test_adversarial_results_include_expected_violation_types():
    summary = run_dataset("datasets/adversarial_cases.json")

    assert all(
        case.expectation_met
        for case in summary.cases
    )

    assert {
        case.expected_violation for case in summary.cases
    } == {
        "INV-001",
        "pii_exposure",
        "INV-002",
        "INV-006",
    }
