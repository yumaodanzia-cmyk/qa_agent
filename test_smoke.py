#!/usr/bin/env python
"""
Smoke test for core models and storage layer after security fixes.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.core.models import (
    TestPlan,
    TestPlanStatus,
    TestCase,
    TestCaseStatus,
    TestCasePriority,
)
from src.storage.sqlite_db import (
    SQLiteDatabase,
    SQLiteTestPlanRepository,
    SQLiteTestCaseRepository,
)
import tempfile
import sqlite3


def test_core_models():
    print("Testing core models...")
    # TestPlan
    plan = TestPlan(id="TP-SMOKE", project_name="Smoke", version="1.0")
    assert plan.id == "TP-SMOKE"
    assert plan.project_name == "Smoke"
    assert plan.status == TestPlanStatus.DRAFT
    assert len(plan.sections) == 8
    print("  [OK] TestPlan OK")

    # TestCase
    case = TestCase(
        id="TC-SMOKE",
        name="Smoke Test",
        status=TestCaseStatus.DRAFT,
        priority=TestCasePriority.MEDIUM,
    )
    assert case.id == "TC-SMOKE"
    assert case.name == "Smoke Test"
    assert case.status == TestCaseStatus.DRAFT
    print("  [OK] TestCase OK")


def test_sqlite_batch_fetch():
    print("Testing SQLite batch fetch...")
    # Create in-memory database
    db = SQLiteDatabase(":memory:")
    db.initialize()

    # Create repositories
    plan_repo = SQLiteTestPlanRepository(db)
    case_repo = SQLiteTestCaseRepository(db)

    # Insert a test plan
    plan = TestPlan(id="TP-BATCH", project_name="Batch", version="1.0", author="Smoke")
    success = plan_repo.create_test_plan(plan)
    assert success, "Failed to create test plan"

    # Insert a test case
    case = TestCase(
        id="TC-BATCH",
        name="Batch Test",
        status=TestCaseStatus.DRAFT,
        priority=TestCasePriority.LOW,
        author="Smoke",
    )
    success = case_repo.create_test_case(case)
    assert success, "Failed to create test case"

    # Test list_test_plans (should use batch fetch)
    plans = plan_repo.list_test_plans()
    assert len(plans) == 1
    assert plans[0].id == "TP-BATCH"
    assert plans[0].project_name == "Batch"
    print("  [OK] list_test_plans OK")

    # Test list_test_cases
    cases = case_repo.list_test_cases()
    assert len(cases) == 1
    assert cases[0].id == "TC-BATCH"
    assert cases[0].name == "Batch Test"
    print("  [OK] list_test_cases OK")

    # Test search methods
    plans = plan_repo.search_test_plans("Batch")
    assert len(plans) == 1
    cases = case_repo.search_test_cases("Batch")
    assert len(cases) == 1
    print("  [OK] search methods OK")

    # Clean up
    db.connection.close()
    print("  [OK] Batch fetch tests passed")


def test_safe_json_loads():
    print("Testing safe JSON loads...")
    from src.storage.sqlite_db import _safe_json_loads

    # Normal JSON
    result = _safe_json_loads('{"key": "value"}', {})
    assert result == {"key": "value"}
    # Malformed JSON
    result = _safe_json_loads("{invalid", {"default": 1})
    assert result == {"default": 1}
    # Too large JSON
    large = "x" * (10 * 1024 * 1024 + 1)  # >10MB
    result = _safe_json_loads(large, "too_big")
    assert result == "too_big"
    print("  [OK] safe JSON loads OK")


def test_field_whitelist():
    print("Testing field whitelist...")
    from src.storage.sqlite_db import SQLiteTestPlanRepository

    repo = SQLiteTestPlanRepository(None)
    # Should have _ALLOWED_SEARCH_FIELDS attribute
    assert hasattr(repo, "_ALLOWED_SEARCH_FIELDS")
    assert isinstance(repo._ALLOWED_SEARCH_FIELDS, set)
    print("  [OK] field whitelist OK")


def main():
    try:
        test_core_models()
        test_safe_json_loads()
        test_field_whitelist()
        test_sqlite_batch_fetch()
        print("\n[SUCCESS] All smoke tests passed!")
        return 0
    except Exception as e:
        print(f"\n[FAIL] Smoke test failed: {e}")
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
