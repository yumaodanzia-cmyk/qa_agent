"""
Repository interfaces for test plans and test cases.
Defines abstract base classes for data access operations.
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum
import uuid

from src.core.models import (
    TestPlan,
    TestPlanStatus,
    TestCase,
    TestCaseStatus,
    TestCasePriority,
)


class Repository(ABC):
    """Base repository interface."""

    @abstractmethod
    def initialize(self) -> bool:
        """Initialize the repository (create tables, etc.)."""
        pass

    @abstractmethod
    def close(self) -> None:
        """Close the repository and release resources."""
        pass

    @abstractmethod
    def is_initialized(self) -> bool:
        """Check if repository is initialized."""
        pass


class TestPlanRepository(Repository):
    """Repository interface for test plans."""

    @abstractmethod
    def create_test_plan(self, test_plan: TestPlan) -> str:
        """Create a new test plan and return its ID."""
        pass

    @abstractmethod
    def get_test_plan(self, plan_id: str) -> Optional[TestPlan]:
        """Retrieve a test plan by ID."""
        pass

    @abstractmethod
    def update_test_plan(self, test_plan: TestPlan) -> bool:
        """Update an existing test plan."""
        pass

    @abstractmethod
    def delete_test_plan(self, plan_id: str) -> bool:
        """Delete a test plan by ID."""
        pass

    @abstractmethod
    def list_test_plans(
        self,
        status: Optional[TestPlanStatus] = None,
        author: Optional[str] = None,
        project_name: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[TestPlan]:
        """List test plans with optional filtering."""
        pass

    @abstractmethod
    def search_test_plans(
        self, query: str, fields: List[str] = None, limit: int = 50, offset: int = 0
    ) -> List[TestPlan]:
        """Search test plans by text query."""
        pass

    @abstractmethod
    def count_test_plans(self, status: Optional[TestPlanStatus] = None) -> int:
        """Count test plans, optionally filtered by status."""
        pass

    @abstractmethod
    def get_test_plan_statistics(self) -> Dict[str, Any]:
        """Get statistics about test plans."""
        pass

    @abstractmethod
    def export_test_plan(self, plan_id: str, format: str = "markdown") -> str:
        """Export a test plan to specified format."""
        pass

    @abstractmethod
    def import_test_plan(self, content: str, format: str = "markdown") -> str:
        """Import a test plan from specified format."""
        pass

    @abstractmethod
    def bulk_delete_test_plans(self, plan_ids: List[str]) -> int:
        """Delete multiple test plans by IDs.

        Returns:
            Number of successfully deleted plans.
        """
        pass

    @abstractmethod
    def bulk_update_test_plan_status(
        self, plan_ids: List[str], status: TestPlanStatus
    ) -> int:
        """Update status of multiple test plans.

        Returns:
            Number of successfully updated plans.
        """
        pass

    @abstractmethod
    def bulk_import_test_plans(self, plans: List[TestPlan]) -> List[str]:
        """Import multiple test plans at once.

        Returns:
            List of IDs of successfully imported plans.
        """
        pass


class TestCaseRepository(Repository):
    """Repository interface for test cases."""

    @abstractmethod
    def create_test_case(self, test_case: TestCase) -> str:
        """Create a new test case and return its ID."""
        pass

    @abstractmethod
    def get_test_case(self, case_id: str) -> Optional[TestCase]:
        """Retrieve a test case by ID."""
        pass

    @abstractmethod
    def update_test_case(self, test_case: TestCase) -> bool:
        """Update an existing test case."""
        pass

    @abstractmethod
    def delete_test_case(self, case_id: str) -> bool:
        """Delete a test case by ID."""
        pass

    @abstractmethod
    def list_test_cases(
        self,
        test_plan_id: Optional[str] = None,
        status: Optional[TestCaseStatus] = None,
        priority: Optional[TestCasePriority] = None,
        module: Optional[str] = None,
        author: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[TestCase]:
        """List test cases with optional filtering."""
        pass

    @abstractmethod
    def search_test_cases(
        self, query: str, fields: List[str] = None, limit: int = 50, offset: int = 0
    ) -> List[TestCase]:
        """Search test cases by text query."""
        pass

    @abstractmethod
    def count_test_cases(
        self,
        test_plan_id: Optional[str] = None,
        status: Optional[TestCaseStatus] = None,
    ) -> int:
        """Count test cases, optionally filtered."""
        pass

    @abstractmethod
    def get_test_case_statistics(
        self, test_plan_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get statistics about test cases."""
        pass

    @abstractmethod
    def export_test_case(self, case_id: str, format: str = "json") -> str:
        """Export a test case to specified format."""
        pass

    @abstractmethod
    def import_test_case(self, content: str, format: str = "json") -> str:
        """Import a test case from specified format."""
        pass

    @abstractmethod
    def bulk_import_test_cases(self, cases: List[TestCase]) -> List[str]:
        """Import multiple test cases at once."""
        pass

    @abstractmethod
    def get_test_cases_by_plan(self, plan_id: str) -> List[TestCase]:
        """Get all test cases associated with a test plan."""
        pass

    @abstractmethod
    def update_test_case_status(self, case_id: str, status: TestCaseStatus) -> bool:
        """Update only the status of a test case."""
        pass

    @abstractmethod
    def add_test_case_to_plan(self, case_id: str, plan_id: str) -> bool:
        """Associate a test case with a test plan."""
        pass

    @abstractmethod
    def remove_test_case_from_plan(self, case_id: str, plan_id: str) -> bool:
        """Remove association between test case and test plan."""
        pass

    @abstractmethod
    def bulk_delete_test_cases(self, case_ids: List[str]) -> int:
        """Delete multiple test cases by IDs.

        Returns:
            Number of successfully deleted cases.
        """
        pass

    @abstractmethod
    def bulk_update_test_case_status(
        self, case_ids: List[str], status: TestCaseStatus
    ) -> int:
        """Update status of multiple test cases.

        Returns:
            Number of successfully updated cases.
        """
        pass


class CompositeRepository(Repository):
    """Composite repository that combines test plan and test case repositories."""

    def __init__(
        self, test_plan_repo: TestPlanRepository, test_case_repo: TestCaseRepository
    ):
        self.test_plan_repo = test_plan_repo
        self.test_case_repo = test_case_repo

    def initialize(self) -> bool:
        """Initialize both repositories."""
        return self.test_plan_repo.initialize() and self.test_case_repo.initialize()

    def close(self) -> None:
        """Close both repositories."""
        self.test_plan_repo.close()
        self.test_case_repo.close()

    def is_initialized(self) -> bool:
        """Check if both repositories are initialized."""
        return (
            self.test_plan_repo.is_initialized()
            and self.test_case_repo.is_initialized()
        )

    # Delegate methods to appropriate repositories
    def create_test_plan(self, test_plan: TestPlan) -> str:
        return self.test_plan_repo.create_test_plan(test_plan)

    def get_test_plan(self, plan_id: str) -> Optional[TestPlan]:
        return self.test_plan_repo.get_test_plan(plan_id)

    # ... other delegate methods would follow the same pattern

    def get_comprehensive_statistics(self) -> Dict[str, Any]:
        """Get comprehensive statistics combining both test plans and test cases."""
        plan_stats = self.test_plan_repo.get_test_plan_statistics()
        case_stats = self.test_case_repo.get_test_case_statistics()

        return {
            "test_plans": plan_stats,
            "test_cases": case_stats,
            "total_items": plan_stats.get("total", 0) + case_stats.get("total", 0),
            "last_updated": datetime.now().isoformat(),
        }
