"""
End-to-end workflow tests for Test Plan & Test Case Manager.
"""

import pytest
import tempfile
import os
import json
from pathlib import Path
from unittest.mock import Mock, patch

from src.core.models import (
    TestPlan,
    TestCase,
    TestCaseStatus,
    TestCasePriority,
    TestStep,
)


def test_create_test_plan_and_test_case_workflow(
    test_plan_repository, test_case_repository
):
    """Test complete workflow: create test plan, add test case, save both."""
    # Create a test plan
    test_plan = TestPlan(
        id="TP-E2E-001",
        project_name="E2E Test Project",
        version="1.0",
        description="End-to-end test workflow",
        status="draft",
        author="E2E Tester",
        sections=[],
    )

    # Save test plan
    saved_plan = test_plan_repository.create_test_plan(test_plan)
    assert saved_plan.id == "TP-E2E-001"

    # Create a test case
    test_case = TestCase(
        id="TC-E2E-001",
        name="E2E Test Case",
        objective="Verify end-to-end workflow",
        module="E2E Module",
        status=TestCaseStatus.DRAFT,
        priority=TestCasePriority.HIGH,
        author="E2E Tester",
        preconditions=["System is ready", "Test data loaded"],
        postconditions=["Test completed", "Results recorded"],
        test_steps=[
            TestStep(
                step_number=1,
                action="Navigate to test page",
                expected_result="Page loads successfully",
            ),
            TestStep(
                step_number=2,
                action="Enter test data",
                expected_result="Data is accepted",
            ),
            TestStep(
                step_number=3,
                action="Submit form",
                expected_result="Form submits successfully",
            ),
        ],
        expected_result="Workflow completes without errors",
    )

    # Save test case
    saved_case = test_case_repository.create_test_case(test_case)
    assert saved_case.id == "TC-E2E-001"
    assert len(saved_case.test_steps) == 3

    # Retrieve test plan
    retrieved_plan = test_plan_repository.get_test_plan("TP-E2E-001")
    assert retrieved_plan is not None
    assert retrieved_plan.project_name == "E2E Test Project"

    # Retrieve test case
    retrieved_case = test_case_repository.get_test_case("TC-E2E-001")
    assert retrieved_case is not None
    assert retrieved_case.name == "E2E Test Case"
    assert retrieved_case.objective == "Verify end-to-end workflow"

    # Update test case status
    updated_case = test_case_repository.update_test_case_status(
        "TC-E2E-001", TestCaseStatus.PASSED
    )
    assert updated_case.status == TestCaseStatus.PASSED

    # Search for test cases
    search_results = test_case_repository.search_test_cases("E2E")
    assert len(search_results) > 0
    assert any(case.id == "TC-E2E-001" for case in search_results)

    # Filter test cases by status
    filtered_cases = test_case_repository.list_test_cases(status=TestCaseStatus.PASSED)
    assert any(case.id == "TC-E2E-001" for case in filtered_cases)

    # Count test plans and cases
    plan_count = test_plan_repository.count_test_plans()
    case_count = test_case_repository.count_test_cases()

    assert plan_count >= 1
    assert case_count >= 1


def test_test_plan_export_workflow(test_plan_repository, tmp_path):
    """Test test plan export to Markdown file."""
    # Create a test plan with sections
    test_plan = TestPlan(
        id="TP-EXPORT-001",
        project_name="Export Test Project",
        version="1.0",
        description="Test plan for export testing",
        status="approved",
        author="Export Tester",
    )

    # Save test plan
    saved_plan = test_plan_repository.create_test_plan(test_plan)

    # Export to Markdown
    export_path = tmp_path / "exported_plan.md"

    # Get the markdown content
    markdown_content = saved_plan.to_markdown()
    assert markdown_content is not None
    assert len(markdown_content) > 0

    # Write to file
    export_path.write_text(markdown_content, encoding="utf-8")

    # Verify file was created
    assert export_path.exists()

    # Read back and verify content
    file_content = export_path.read_text(encoding="utf-8")
    assert "Export Test Project" in file_content
    assert "Test plan for export testing" in file_content
    assert "approved" in file_content.lower()


def test_test_case_export_workflow(test_case_repository, tmp_path):
    """Test test case export to JSON file."""
    # Create a test case
    test_case = TestCase(
        id="TC-EXPORT-001",
        name="Export Test Case",
        objective="Test export functionality",
        module="Export Module",
        status=TestCaseStatus.READY,
        priority=TestCasePriority.CRITICAL,
        author="Export Tester",
        preconditions=["Export system available"],
        postconditions=["Export completed"],
        test_steps=[
            TestStep(
                step_number=1,
                action="Initiate export",
                expected_result="Export dialog appears",
            )
        ],
        expected_result="Export completes successfully",
    )

    # Save test case
    saved_case = test_case_repository.create_test_case(test_case)

    # Export to JSON
    export_path = tmp_path / "exported_case.json"

    # Get the JSON representation
    json_data = saved_case.to_dict()
    assert json_data is not None

    # Write to file
    with open(export_path, "w", encoding="utf-8") as f:
        json.dump(json_data, f, indent=2, default=str)

    # Verify file was created
    assert export_path.exists()

    # Read back and verify
    with open(export_path, "r", encoding="utf-8") as f:
        loaded_data = json.load(f)

    assert loaded_data["id"] == "TC-EXPORT-001"
    assert loaded_data["name"] == "Export Test Case"
    assert loaded_data["status"] == "ready"
    assert loaded_data["priority"] == "critical"


def test_batch_operations_workflow(test_plan_repository, test_case_repository):
    """Test batch operations on test plans and test cases."""
    # Create multiple test plans
    test_plans = []
    for i in range(1, 6):
        plan = TestPlan(
            id=f"TP-BATCH-{i:03d}",
            project_name=f"Batch Project {i}",
            version="1.0",
            description=f"Batch test plan {i}",
            status="draft",
            author="Batch Tester",
        )
        test_plans.append(plan)
        test_plan_repository.create_test_plan(plan)

    # Create multiple test cases
    test_cases = []
    for i in range(1, 6):
        case = TestCase(
            id=f"TC-BATCH-{i:03d}",
            name=f"Batch Test Case {i}",
            objective=f"Batch test objective {i}",
            module="Batch Module",
            status=TestCaseStatus.DRAFT,
            priority=TestCasePriority.MEDIUM,
            author="Batch Tester",
            preconditions=[f"Precondition {i}"],
            postconditions=[f"Postcondition {i}"],
            test_steps=[],
            expected_result=f"Batch expected result {i}",
        )
        test_cases.append(case)
        test_case_repository.create_test_case(case)

    # Test listing with limit
    listed_plans = test_plan_repository.list_test_plans(limit=3)
    assert len(listed_plans) == 3

    listed_cases = test_case_repository.list_test_cases(limit=3)
    assert len(listed_cases) == 3

    # Test searching
    search_results = test_plan_repository.search_test_plans("Batch")
    assert len(search_results) >= 5

    # Test filtering
    filtered_cases = test_case_repository.list_test_cases(
        status=TestCaseStatus.DRAFT, author="Batch Tester"
    )
    assert len(filtered_cases) >= 5

    # Test counting
    plan_count = test_plan_repository.count_test_plans()
    case_count = test_case_repository.count_test_cases()

    assert plan_count >= 5
    assert case_count >= 5


def test_git_integration_workflow(test_plan_repository, tmp_path):
    """Test Git integration with test plan operations."""
    # Create a test plan
    test_plan = TestPlan(
        id="TP-GIT-001",
        project_name="Git Test Project",
        version="1.0",
        description="Test plan for Git integration",
        status="draft",
        author="Git Tester",
    )

    # Save test plan
    saved_plan = test_plan_repository.create_test_plan(test_plan)

    # Mock Git manager (since we don't want to actually initialize Git in tests)
    with patch("src.storage.sqlite_db.GitManager") as MockGitManager:
        mock_git = Mock()
        mock_git.initialize.return_value = True
        mock_git.commit.return_value = True
        mock_git.get_status.return_value = {"modified": [], "untracked": []}
        mock_git.get_history.return_value = []

        MockGitManager.return_value = mock_git

        # Update test plan (would trigger Git commit in real scenario)
        updated_plan = test_plan_repository.update_test_plan_description(
            "TP-GIT-001", "Updated description for Git testing"
        )

        # Verify update
        assert updated_plan.description == "Updated description for Git testing"

        # In a real scenario, Git commit would be called here
        # We can verify the mock was instantiated
        MockGitManager.assert_called()


def test_error_handling_workflow(test_plan_repository, test_case_repository):
    """Test error handling in various scenarios."""
    # Test getting non-existent test plan
    non_existent_plan = test_plan_repository.get_test_plan("NON-EXISTENT-001")
    assert non_existent_plan is None

    # Test getting non-existent test case
    non_existent_case = test_case_repository.get_test_case("NON-EXISTENT-001")
    assert non_existent_case is None

    # Test updating non-existent test plan
    updated_plan = test_plan_repository.update_test_plan_status(
        "NON-EXISTENT-001", "approved"
    )
    assert updated_plan is None

    # Test updating non-existent test case
    updated_case = test_case_repository.update_test_case_status(
        "NON-EXISTENT-001", TestCaseStatus.PASSED
    )
    assert updated_case is None

    # Test deleting non-existent items
    delete_result = test_plan_repository.delete_test_plan("NON-EXISTENT-001")
    assert delete_result is False

    delete_result = test_case_repository.delete_test_case("NON-EXISTENT-001")
    assert delete_result is False

    # Create then delete to test successful deletion
    test_plan = TestPlan(
        id="TP-DELETE-001",
        project_name="Delete Test",
        version="1.0",
        description="Test delete functionality",
        status="draft",
        author="Delete Tester",
    )

    saved_plan = test_plan_repository.create_test_plan(test_plan)
    assert saved_plan is not None

    # Delete it
    delete_result = test_plan_repository.delete_test_plan("TP-DELETE-001")
    assert delete_result is True

    # Verify it's gone
    deleted_plan = test_plan_repository.get_test_plan("TP-DELETE-001")
    assert deleted_plan is None


def test_search_and_filter_comprehensive_workflow(
    test_plan_repository, test_case_repository
):
    """Test comprehensive search and filter capabilities."""
    # Create test data with varied attributes
    test_data = [
        {
            "type": "plan",
            "id": "TP-SEARCH-001",
            "name": "Web Application Test Plan",
            "status": "draft",
            "author": "Alice",
        },
        {
            "type": "plan",
            "id": "TP-SEARCH-002",
            "name": "Mobile App Test Plan",
            "status": "approved",
            "author": "Bob",
        },
        {
            "type": "case",
            "id": "TC-SEARCH-001",
            "name": "Login Test Case",
            "status": "ready",
            "priority": "high",
            "module": "Authentication",
            "author": "Alice",
        },
        {
            "type": "case",
            "id": "TC-SEARCH-002",
            "name": "Payment Test Case",
            "status": "in_progress",
            "priority": "critical",
            "module": "Payment",
            "author": "Bob",
        },
        {
            "type": "case",
            "id": "TC-SEARCH-003",
            "name": "Search Functionality Test",
            "status": "passed",
            "priority": "medium",
            "module": "Search",
            "author": "Charlie",
        },
    ]

    # Create the test data
    for item in test_data:
        if item["type"] == "plan":
            plan = TestPlan(
                id=item["id"],
                project_name=item["name"],
                version="1.0",
                description=f"Description for {item['name']}",
                status=item["status"],
                author=item["author"],
            )
            test_plan_repository.create_test_plan(plan)
        else:
            case = TestCase(
                id=item["id"],
                name=item["name"],
                objective=f"Objective for {item['name']}",
                module=item["module"],
                status=TestCaseStatus(item["status"]),
                priority=TestCasePriority(item["priority"]),
                author=item["author"],
                preconditions=[],
                postconditions=[],
                test_steps=[],
                expected_result=f"Expected result for {item['name']}",
            )
            test_case_repository.create_test_case(case)

    # Test search functionality
    web_results = test_plan_repository.search_test_plans("Web")
    assert len(web_results) >= 1
    assert any("Web" in plan.project_name for plan in web_results)

    login_results = test_case_repository.search_test_cases("Login")
    assert len(login_results) >= 1
    assert any("Login" in case.name for case in login_results)

    # Test filtering by status
    draft_plans = test_plan_repository.list_test_plans(status="draft")
    assert len(draft_plans) >= 1
    assert all(plan.status.value == "draft" for plan in draft_plans)

    ready_cases = test_case_repository.list_test_cases(status=TestCaseStatus.READY)
    assert len(ready_cases) >= 1
    assert all(case.status == TestCaseStatus.READY for case in ready_cases)

    # Test filtering by author
    alice_plans = test_plan_repository.list_test_plans(author="Alice")
    assert len(alice_plans) >= 1
    assert all(plan.author == "Alice" for plan in alice_plans)

    bob_cases = test_case_repository.list_test_cases(author="Bob")
    assert len(bob_cases) >= 1
    assert all(case.author == "Bob" for case in bob_cases)

    # Test filtering by multiple criteria
    critical_payment_cases = test_case_repository.list_test_cases(
        status=TestCaseStatus.IN_PROGRESS,
        priority=TestCasePriority.CRITICAL,
        module="Payment",
    )
    assert len(critical_payment_cases) >= 1
    case = critical_payment_cases[0]
    assert case.name == "Payment Test Case"
    assert case.status == TestCaseStatus.IN_PROGRESS
    assert case.priority == TestCasePriority.CRITICAL
    assert case.module == "Payment"
