"""
Pytest fixtures for test plan and test case manager.
"""

import pytest
import tempfile
import os
from pathlib import Path
import sqlite3

from src.storage.sqlite_db import (
    SQLiteDatabase,
    SQLiteTestPlanRepository,
    SQLiteTestCaseRepository,
)
from src.core.models import (
    TestPlan,
    TestPlanStatus,
    TestCase,
    TestCaseStatus,
    TestCasePriority,
)


@pytest.fixture
def temp_db_path():
    """Create a temporary database file."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    yield db_path
    # Cleanup
    if os.path.exists(db_path):
        os.unlink(db_path)


@pytest.fixture
def sqlite_database(temp_db_path):
    """SQLiteDatabase instance with temporary file."""
    db = SQLiteDatabase(temp_db_path)
    db.initialize()
    yield db
    # Database connection closed automatically via context manager


@pytest.fixture
def test_plan_repository(sqlite_database):
    """Test plan repository with initialized database."""
    repo = SQLiteTestPlanRepository(sqlite_database)
    # Ensure tables exist
    sqlite_database.initialize()
    yield repo


@pytest.fixture
def test_case_repository(sqlite_database):
    """Test case repository with initialized database."""
    repo = SQLiteTestCaseRepository(sqlite_database)
    sqlite_database.initialize()
    yield repo


@pytest.fixture
def sample_test_plan():
    """Create a sample test plan for testing."""
    return TestPlan(
        id="TP-001",
        project_name="Sample Project",
        version="1.0",
        description="Sample test plan description",
        status=TestPlanStatus.DRAFT,
        author="Test Author",
        sections=[],  # Will be populated by default sections
    )


@pytest.fixture
def sample_test_case():
    """Create a sample test case for testing."""
    return TestCase(
        id="TC-001",
        name="Sample Test Case",
        objective="Verify sample functionality",
        module="Module A",
        status=TestCaseStatus.DRAFT,
        priority=TestCasePriority.MEDIUM,
        author="Test Author",
        preconditions=["System is running"],
        postconditions=["Test completed"],
        test_steps=[],
        expected_result="Function works as expected",
    )
