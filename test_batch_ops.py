#!/usr/bin/env python
"""
Test batch operations for test cases and test plans.
"""

import tempfile
import os
import sys
import logging

# Enable logging
logging.basicConfig(level=logging.DEBUG, format="%(levelname)s - %(message)s")

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from src.storage.sqlite_db import (
    SQLiteDatabase,
    SQLiteTestCaseRepository,
    SQLiteTestPlanRepository,
)
from src.core.models import (
    TestCase,
    TestCaseStatus,
    TestCasePriority,
    TestPlan,
    TestPlanStatus,
)


def test_batch_delete_test_cases():
    """Test bulk deletion of test cases."""
    # Create temporary database
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    try:
        # Initialize database
        db = SQLiteDatabase(db_path)
        db.initialize()

        repo = SQLiteTestCaseRepository(db)

        # Create some test cases
        test_cases = []
        for i in range(5):
            tc = TestCase(
                id=f"TC-{i:03d}",
                name=f"Test Case {i}",
                objective=f"Objective {i}",
                module="Module A",
                status=TestCaseStatus.DRAFT,
                priority=TestCasePriority.MEDIUM,
                author="Tester",
            )
            repo.create_test_case(tc)
            test_cases.append(tc.id)

        # Verify they exist
        all_cases = repo.list_test_cases()
        print(f"Created {len(all_cases)} test cases")

        # Delete 3 of them
        to_delete = test_cases[:3]
        deleted_count = repo.bulk_delete_test_cases(to_delete)
        print(f"Deleted {deleted_count} test cases")

        # Verify deletion
        remaining = repo.list_test_cases()
        print(f"Remaining {len(remaining)} test cases")

        # Check IDs
        remaining_ids = [tc.id for tc in remaining]
        for case_id in to_delete:
            assert case_id not in remaining_ids, (
                f"Case {case_id} should have been deleted"
            )

        for case_id in test_cases[3:]:
            assert case_id in remaining_ids, f"Case {case_id} should still exist"

        print("[OK] Batch deletion test passed")

    finally:
        # Cleanup
        try:
            db.close()
        except:
            pass
        if os.path.exists(db_path):
            os.unlink(db_path)


def test_bulk_update_test_case_status():
    """Test bulk status update for test cases."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    try:
        db = SQLiteDatabase(db_path)
        db.initialize()
        repo = SQLiteTestCaseRepository(db)

        # Create test cases
        test_cases = []
        for i in range(4):
            tc = TestCase(
                id=f"TC-{i:03d}",
                name=f"Test Case {i}",
                objective=f"Objective {i}",
                module="Module A",
                status=TestCaseStatus.DRAFT,
                priority=TestCasePriority.MEDIUM,
                author="Tester",
            )
            repo.create_test_case(tc)
            test_cases.append(tc.id)

        # Update status for first 2 cases
        to_update = test_cases[:2]
        updated_count = repo.bulk_update_test_case_status(
            to_update, TestCaseStatus.APPROVED
        )
        print(f"Updated {updated_count} test cases to APPROVED")

        # Verify updates
        for case_id in to_update:
            tc = repo.get_test_case(case_id)
            assert tc.status == TestCaseStatus.APPROVED, (
                f"Case {case_id} should be APPROVED"
            )

        # Verify others unchanged
        for case_id in test_cases[2:]:
            tc = repo.get_test_case(case_id)
            assert tc.status == TestCaseStatus.DRAFT, (
                f"Case {case_id} should still be DRAFT"
            )

        print("[OK] Bulk status update test passed")

    finally:
        try:
            db.close()
        except:
            pass
        if os.path.exists(db_path):
            os.unlink(db_path)


def test_batch_operations_test_plans():
    """Test batch operations for test plans."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    try:
        db = SQLiteDatabase(db_path)
        db.initialize()
        repo = SQLiteTestPlanRepository(db)

        # Create test plans
        test_plans = []
        for i in range(3):
            tp = TestPlan(
                id=f"TP-{i:03d}",
                project_name=f"Project {i}",
                version="1.0",
                description=f"Description {i}",
                status=TestPlanStatus.DRAFT,
                author="Tester",
            )
            repo.create_test_plan(tp)
            test_plans.append(tp.id)

        # Test bulk deletion
        to_delete = test_plans[:1]
        deleted_count = repo.bulk_delete_test_plans(to_delete)
        print(f"Deleted {deleted_count} test plans")

        # Verify deletion
        remaining = repo.list_test_plans()
        remaining_ids = [tp.id for tp in remaining]
        assert to_delete[0] not in remaining_ids, (
            f"Plan {to_delete[0]} should have been deleted"
        )

        # Test bulk status update
        to_update = test_plans[1:]
        updated_count = repo.bulk_update_test_plan_status(
            to_update, TestPlanStatus.IN_REVIEW
        )
        print(f"Updated {updated_count} test plans to REVIEW")

        for plan_id in to_update:
            tp = repo.get_test_plan(plan_id)
            assert tp.status == TestPlanStatus.REVIEW, (
                f"Plan {plan_id} should be REVIEW"
            )

        print("[OK] Test plan batch operations test passed")

    finally:
        try:
            db.close()
        except:
            pass
        if os.path.exists(db_path):
            os.unlink(db_path)


if __name__ == "__main__":
    print("Testing batch operations...")
    test_batch_delete_test_cases()
    test_bulk_update_test_case_status()
    test_batch_operations_test_plans()
    print("\n[SUCCESS] All batch operation tests passed!")
