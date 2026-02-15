#!/usr/bin/env python3
"""Test imports and basic functionality after security fixes."""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))


def test_imports():
    """Test importing key modules."""
    print("Testing imports...")

    try:
        from core.models import TestCase, TestPlan, TestStep

        print("✓ core.models imported successfully")

        from storage import (
            SQLiteDatabase,
            SQLiteTestPlanRepository,
            SQLiteTestCaseRepository,
        )

        print("✓ storage modules imported successfully")

        from storage.git_manager import GitManager

        print("✓ GitManager imported successfully")

        # Test basic model creation
        test_case = TestCase(
            id="TC-TEST-001",
            name="Test Import",
            objective="Test model creation",
            author="Tester",
        )
        print("✓ TestCase instance created")

        test_plan = TestPlan(
            id="TP-TEST-001",
            project_name="Test Project",
            version="1.0",
            author="Tester",
        )
        print("✓ TestPlan instance created")

        # Test safe JSON loading
        from core.models.test_case import _safe_json_loads

        result = _safe_json_loads('{"test": "data"}')
        assert result == {"test": "data"}
        print("✓ _safe_json_loads works")

        # Test GitManager validation methods
        from storage.git_manager import GitManager

        gm = GitManager(".", auto_init=False)
        assert gm._validate_git_ref("abc1234") == True  # short hash
        assert gm._validate_git_ref("abc123def456") == True  # longer hash
        assert gm._validate_git_ref("main") == True  # branch name
        assert gm._validate_git_ref("feature/test") == True  # branch with slash
        assert gm._validate_git_ref("invalid!") == False  # invalid chars
        print("✓ GitManager validation works")

        print("\nAll imports and basic functionality tests passed!")
        return True

    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_imports()
    sys.exit(0 if success else 1)
