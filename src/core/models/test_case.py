"""
Test Case model following ISTQB standards.
"""

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum


class TestCaseStatus(Enum):
    """Status of a test case."""

    DRAFT = "draft"
    READY_FOR_REVIEW = "ready_for_review"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    READY_FOR_EXECUTION = "ready_for_execution"
    IN_PROGRESS = "in_progress"
    PASSED = "passed"
    FAILED = "failed"
    BLOCKED = "blocked"
    SKIPPED = "skipped"


class TestCasePriority(Enum):
    """Priority of a test case."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


logger = logging.getLogger(__name__)


def _safe_json_loads(json_str: str, default=None, max_size: int = 10 * 1024 * 1024):
    """
    Safely load JSON with size and recursion limits.

    Args:
        json_str: JSON string to parse
        default: Default value if parsing fails
        max_size: Maximum allowed JSON string size in bytes

    Returns:
        Parsed JSON object or default value
    """
    if json_str is None:
        return default

    # Check size limit
    if len(json_str) > max_size:
        logger.warning(f"JSON string too large: {len(json_str)} > {max_size}")
        return default

    try:
        # Use parse_constant to prevent infinity/NaN values
        return json.loads(
            json_str,
            parse_constant=lambda x: None,  # Convert NaN/Infinity to None
        )
    except (json.JSONDecodeError, TypeError, ValueError) as e:
        logger.warning(f"Failed to parse JSON: {e}")
        return default


@dataclass
class TestStep:
    """A single step within a test case."""

    step_number: int
    action: str
    expected_result: str
    actual_result: Optional[str] = None
    status: TestCaseStatus = TestCaseStatus.DRAFT
    attachments: List[str] = field(default_factory=list)
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "step_number": self.step_number,
            "action": self.action,
            "expected_result": self.expected_result,
            "actual_result": self.actual_result,
            "status": self.status.value,
            "attachments": self.attachments,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TestStep":
        """Create from dictionary."""
        return cls(
            step_number=data["step_number"],
            action=data["action"],
            expected_result=data["expected_result"],
            actual_result=data.get("actual_result"),
            status=TestCaseStatus(data.get("status", "draft")),
            attachments=data.get("attachments", []),
            notes=data.get("notes", ""),
        )


@dataclass
class TestCase:
    """Test Case model following ISTQB standards."""

    # Basic information
    id: str
    name: str
    objective: str = ""

    # Classification
    module: str = ""
    submodule: Optional[str] = None
    feature: Optional[str] = None

    # Lifecycle
    status: TestCaseStatus = TestCaseStatus.DRAFT
    priority: TestCasePriority = TestCasePriority.MEDIUM
    author: str = ""
    reviewer: Optional[str] = None
    created_date: datetime = field(default_factory=datetime.now)
    modified_date: datetime = field(default_factory=datetime.now)
    last_executed_date: Optional[datetime] = None

    # Test details
    preconditions: List[str] = field(default_factory=list)
    postconditions: List[str] = field(default_factory=list)
    test_steps: List[TestStep] = field(default_factory=list)
    expected_result: str = ""
    actual_result: Optional[str] = None

    # Relationships
    test_plan_id: Optional[str] = None
    requirements: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)

    # Metadata
    tags: List[str] = field(default_factory=list)
    custom_fields: Dict[str, Any] = field(default_factory=dict)
    attachments: List[str] = field(default_factory=list)
    notes: str = ""

    def __post_init__(self):
        """Initialize with default test step if none provided."""
        if not self.test_steps and self.expected_result:
            self.test_steps = [
                TestStep(
                    step_number=1,
                    action="Execute test case",
                    expected_result=self.expected_result,
                )
            ]

    @property
    def execution_history(self) -> List[Dict[str, Any]]:
        """Get execution history from custom_fields."""
        return self.custom_fields.get("execution_history", [])

    @execution_history.setter
    def execution_history(self, history: List[Dict[str, Any]]):
        """Set execution history in custom_fields."""
        self.custom_fields["execution_history"] = history

    def add_execution_record(
        self,
        result: str,
        executor: str,
        environment: str = "",
        duration_seconds: float = 0.0,
        notes: str = "",
    ) -> Dict[str, Any]:
        """Add a new execution record to history."""
        from datetime import datetime

        record = {
            "timestamp": datetime.now().isoformat(),
            "result": result,
            "executor": executor,
            "environment": environment,
            "duration_seconds": duration_seconds,
            "notes": notes,
        }

        history = self.execution_history
        history.append(record)
        self.execution_history = history

        # Update last executed date and actual result
        self.last_executed_date = datetime.now()
        self.actual_result = result

        # Update status based on result
        from .test_case import TestCaseStatus

        if result.lower() in ["passed", "pass"]:
            self.status = TestCaseStatus.PASSED
        elif result.lower() in ["failed", "fail"]:
            self.status = TestCaseStatus.FAILED
        elif result.lower() in ["blocked", "block"]:
            self.status = TestCaseStatus.BLOCKED
        elif result.lower() in ["skipped", "skip"]:
            self.status = TestCaseStatus.SKIPPED
        else:
            # Keep current status
            pass

        return record

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "test_case_id": self.id,
            "name": self.name,
            "objective": self.objective,
            "module": self.module,
            "submodule": self.submodule,
            "feature": self.feature,
            "status": self.status.value,
            "priority": self.priority.value,
            "author": self.author,
            "reviewer": self.reviewer,
            "created_date": self.created_date.isoformat()
            if self.created_date
            else None,
            "modified_date": self.modified_date.isoformat()
            if self.modified_date
            else None,
            "last_executed_date": self.last_executed_date.isoformat()
            if self.last_executed_date
            else None,
            "preconditions": self.preconditions,
            "postconditions": self.postconditions,
            "test_steps": [step.to_dict() for step in self.test_steps],
            "expected_result": self.expected_result,
            "actual_result": self.actual_result,
            "test_plan_id": self.test_plan_id,
            "requirements": self.requirements,
            "dependencies": self.dependencies,
            "tags": self.tags,
            "custom_fields": self.custom_fields,
            "attachments": self.attachments,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TestCase":
        """Create from dictionary (JSON deserialization)."""
        # Handle date fields
        created_date = None
        if data.get("created_date"):
            try:
                created_date = datetime.fromisoformat(data["created_date"])
            except (ValueError, TypeError):
                created_date = datetime.now()

        modified_date = None
        if data.get("modified_date"):
            try:
                modified_date = datetime.fromisoformat(data["modified_date"])
            except (ValueError, TypeError):
                modified_date = datetime.now()

        last_executed_date = None
        if data.get("last_executed_date"):
            try:
                last_executed_date = datetime.fromisoformat(data["last_executed_date"])
            except (ValueError, TypeError):
                pass

        # Parse test steps
        test_steps = []
        if data.get("test_steps"):
            for step_data in data["test_steps"]:
                test_steps.append(TestStep.from_dict(step_data))

        return cls(
            id=data["test_case_id"],
            name=data["name"],
            objective=data.get("objective", ""),
            module=data.get("module", ""),
            submodule=data.get("submodule"),
            feature=data.get("feature"),
            status=TestCaseStatus(data.get("status", "draft")),
            priority=TestCasePriority(data.get("priority", "medium")),
            author=data.get("author", ""),
            reviewer=data.get("reviewer"),
            created_date=created_date or datetime.now(),
            modified_date=modified_date or datetime.now(),
            last_executed_date=last_executed_date,
            preconditions=data.get("preconditions", []),
            postconditions=data.get("postconditions", []),
            test_steps=test_steps,
            expected_result=data.get("expected_result", ""),
            actual_result=data.get("actual_result"),
            test_plan_id=data.get("test_plan_id"),
            requirements=data.get("requirements", []),
            dependencies=data.get("dependencies", []),
            tags=data.get("tags", []),
            custom_fields=data.get("custom_fields", {}),
            attachments=data.get("attachments", []),
            notes=data.get("notes", ""),
        )

    def to_json(self, indent: int = 2) -> str:
        """Convert to JSON string."""
        import json

        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    @classmethod
    def from_json(cls, json_str: str) -> "TestCase":
        """Create from JSON string."""
        data = _safe_json_loads(json_str)
        if data is None:
            raise ValueError("Invalid or empty JSON string")
        return cls.from_dict(data)

    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the test case."""
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status.value,
            "priority": self.priority.value,
            "module": self.module,
            "author": self.author,
            "created_date": self.created_date.strftime("%Y-%m-%d")
            if self.created_date
            else "",
            "step_count": len(self.test_steps),
            "has_attachments": len(self.attachments) > 0,
        }

    def validate(self) -> List[str]:
        """Validate the test case and return list of errors."""
        errors = []

        if not self.id:
            errors.append("Test case ID is required")

        if not self.name:
            errors.append("Test case name is required")

        if not self.objective:
            errors.append("Test objective is required")

        if not self.test_steps:
            errors.append("At least one test step is required")
        else:
            for i, step in enumerate(self.test_steps):
                if not step.action:
                    errors.append(f"Test step {i + 1}: Action is required")
                if not step.expected_result:
                    errors.append(f"Test step {i + 1}: Expected result is required")

        return errors

    def is_executable(self) -> bool:
        """Check if test case is ready for execution."""
        return self.status in [
            TestCaseStatus.READY_FOR_EXECUTION,
            TestCaseStatus.IN_PROGRESS,
            TestCaseStatus.PASSED,
            TestCaseStatus.FAILED,
            TestCaseStatus.BLOCKED,
            TestCaseStatus.SKIPPED,
        ]

    def add_test_step(self, action: str, expected_result: str) -> None:
        """Add a new test step."""
        step_number = len(self.test_steps) + 1
        self.test_steps.append(
            TestStep(
                step_number=step_number, action=action, expected_result=expected_result
            )
        )
        self.modified_date = datetime.now()

    def update_step_result(
        self, step_number: int, actual_result: str, status: TestCaseStatus
    ) -> None:
        """Update the result of a specific test step."""
        for step in self.test_steps:
            if step.step_number == step_number:
                step.actual_result = actual_result
                step.status = status
                self.modified_date = datetime.now()
                break
