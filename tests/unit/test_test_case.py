"""
Unit tests for TestCase model.
"""

import pytest
from datetime import datetime
from src.core.models import (
    TestCase,
    TestCaseStatus,
    TestCasePriority,
    TestStep,
    TestStepStatus,
)


def test_test_case_creation():
    """Test basic TestCase creation."""
    test_case = TestCase(
        id="TC-001",
        name="Sample Test",
        objective="Verify something",
        module="Auth",
        status=TestCaseStatus.DRAFT,
        priority=TestCasePriority.HIGH,
        author="Tester",
    )

    assert test_case.id == "TC-001"
    assert test_case.name == "Sample Test"
    assert test_case.objective == "Verify something"
    assert test_case.module == "Auth"
    assert test_case.status == TestCaseStatus.DRAFT
    assert test_case.priority == TestCasePriority.HIGH
    assert test_case.author == "Tester"
    assert isinstance(test_case.created_date, datetime)
    assert isinstance(test_case.modified_date, datetime)
    assert test_case.preconditions == []
    assert test_case.postconditions == []
    assert test_case.test_steps == []
    assert test_case.requirements == []
    assert test_case.dependencies == []
    assert test_case.tags == []
    assert test_case.custom_fields == {}
    assert test_case.attachments == []


def test_test_case_with_relations():
    """Test TestCase with preconditions, steps, etc."""
    test_case = TestCase(
        id="TC-002",
        name="Complex Test",
        objective="Test with relations",
        status=TestCaseStatus.DRAFT,
        priority=TestCasePriority.MEDIUM,
        preconditions=["System ready", "User logged in"],
        postconditions=["Logout", "Cleanup"],
        test_steps=[
            TestStep(
                step_number=1,
                action="Click button",
                expected_result="Dialog appears",
                status=TestStepStatus.NOT_EXECUTED,
            ),
            TestStep(
                step_number=2,
                action="Enter text",
                expected_result="Text appears in field",
                status=TestStepStatus.NOT_EXECUTED,
            ),
        ],
        requirements=["REQ-001", "REQ-002"],
        dependencies=["TC-003"],
        tags=["sanity", "regression"],
        custom_fields={"component": "UI", "estimate": "2h"},
        attachments=["screenshot.png"],
        notes="Some notes",
    )

    assert len(test_case.preconditions) == 2
    assert "System ready" in test_case.preconditions
    assert len(test_case.postconditions) == 2
    assert "Logout" in test_case.postconditions
    assert len(test_case.test_steps) == 2
    assert test_case.test_steps[0].step_number == 1
    assert test_case.test_steps[0].action == "Click button"
    assert test_case.test_steps[1].step_number == 2
    assert test_case.requirements == ["REQ-001", "REQ-002"]
    assert test_case.dependencies == ["TC-003"]
    assert test_case.tags == ["sanity", "regression"]
    assert test_case.custom_fields["component"] == "UI"
    assert test_case.custom_fields["estimate"] == "2h"
    assert test_case.attachments == ["screenshot.png"]
    assert test_case.notes == "Some notes"


def test_test_step_creation():
    """Test TestStep creation."""
    step = TestStep(
        step_number=1,
        action="Perform action",
        expected_result="Expected result",
        actual_result="Actual result",
        status=TestStepStatus.PASSED,
        attachments=["img1.png"],
        notes="Step notes",
    )

    assert step.step_number == 1
    assert step.action == "Perform action"
    assert step.expected_result == "Expected result"
    assert step.actual_result == "Actual result"
    assert step.status == TestStepStatus.PASSED
    assert step.attachments == ["img1.png"]
    assert step.notes == "Step notes"


def test_test_case_from_json():
    """Test creating test case from JSON."""
    import json
    from src.core.models.test_case import TestCase

    json_data = {
        "id": "TC-010",
        "name": "JSON Test",
        "objective": "Test JSON parsing",
        "module": "API",
        "status": "draft",
        "priority": "medium",
        "author": "JSON User",
        "preconditions": ["Precond"],
        "postconditions": ["Postcond"],
        "test_steps": [
            {
                "step_number": 1,
                "action": "Step 1",
                "expected_result": "Result 1",
                "actual_result": "",
                "status": "not_executed",
                "attachments": [],
                "notes": "",
            }
        ],
        "requirements": ["REQ-1"],
        "dependencies": [],
        "tags": ["json"],
        "custom_fields": {},
        "attachments": [],
        "notes": "",
    }

    json_str = json.dumps(json_data)
    test_case = TestCase.from_json(json_str)

    assert test_case.id == "TC-010"
    assert test_case.name == "JSON Test"
    assert test_case.objective == "Test JSON parsing"
    assert test_case.module == "API"
    assert test_case.status == TestCaseStatus.DRAFT
    assert test_case.priority == TestCasePriority.MEDIUM
    assert test_case.author == "JSON User"
    assert test_case.preconditions == ["Precond"]
    assert test_case.postconditions == ["Postcond"]
    assert len(test_case.test_steps) == 1
    assert test_case.test_steps[0].step_number == 1
    assert test_case.test_steps[0].action == "Step 1"
    assert test_case.requirements == ["REQ-1"]
    assert test_case.tags == ["json"]


def test_test_case_to_json():
    """Test converting test case to JSON."""
    test_case = TestCase(
        id="TC-011",
        name="To JSON Test",
        objective="Test JSON serialization",
        status=TestCaseStatus.DRAFT,
        priority=TestCasePriority.LOW,
        author="Serializer",
        preconditions=["Pre"],
        test_steps=[
            TestStep(
                step_number=1,
                action="Action",
                expected_result="Result",
                status=TestStepStatus.NOT_EXECUTED,
            )
        ],
        tags=["json"],
    )

    json_str = test_case.to_json()
    data = json.loads(json_str)

    assert data["id"] == "TC-011"
    assert data["name"] == "To JSON Test"
    assert data["objective"] == "Test JSON serialization"
    assert data["status"] == "draft"
    assert data["priority"] == "low"
    assert data["author"] == "Serializer"
    assert data["preconditions"] == ["Pre"]
    assert len(data["test_steps"]) == 1
    assert data["test_steps"][0]["step_number"] == 1
    assert data["test_steps"][0]["action"] == "Action"
    assert data["tags"] == ["json"]


if __name__ == "__main__":
    pytest.main([__file__])
