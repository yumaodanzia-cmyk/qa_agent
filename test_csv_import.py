#!/usr/bin/env python
"""
Test CSV import/export functionality.
"""

import tempfile
import os
import sys
import pandas as pd
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from src.storage.csv_importer import CSVImportExport
from src.core.models import TestCase, TestCaseStatus, TestCasePriority, TestStep


def test_test_cases_to_dataframe():
    """Test conversion of test cases to DataFrame."""
    # Create sample test cases
    test_cases = [
        TestCase(
            id="TC-001",
            name="Test Case 1",
            objective="Verify feature A",
            module="Module A",
            status=TestCaseStatus.DRAFT,
            priority=TestCasePriority.HIGH,
            author="Tester A",
            preconditions=["System ready"],
            postconditions=["Test completed"],
            expected_result="Feature works",
            test_steps=[
                TestStep(step_number=1, action="Open app", expected_result="App opens"),
                TestStep(
                    step_number=2,
                    action="Click button",
                    expected_result="Button clicks",
                ),
            ],
            tags=["smoke", "regression"],
            notes="Important test",
        ),
        TestCase(
            id="TC-002",
            name="Test Case 2",
            objective="Verify feature B",
            module="Module B",
            status=TestCaseStatus.APPROVED,
            priority=TestCasePriority.MEDIUM,
            author="Tester B",
            preconditions=[],
            postconditions=[],
            expected_result="Feature B works",
            test_steps=[],
            tags=[],
            notes="",
        ),
    ]

    # Convert to DataFrame
    df = CSVImportExport.test_cases_to_dataframe(test_cases)

    # Verify DataFrame structure
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 2
    assert "id" in df.columns
    assert "name" in df.columns
    assert "status" in df.columns
    assert "priority" in df.columns

    # Verify data
    row1 = df[df["id"] == "TC-001"].iloc[0]
    assert row1["name"] == "Test Case 1"
    assert row1["status"] == "draft"
    assert row1["priority"] == "high"
    assert "smoke" in row1["tags"]
    assert "System ready" in row1["preconditions"]

    print("[OK] test_cases_to_dataframe test passed")


def test_dataframe_to_test_cases():
    """Test conversion of DataFrame to test cases."""
    # Create a sample DataFrame
    data = {
        "id": ["TC-101", "TC-102"],
        "name": ["Test A", "Test B"],
        "objective": ["Objective A", "Objective B"],
        "module": ["Module X", "Module Y"],
        "status": ["draft", "approved"],
        "priority": ["high", "medium"],
        "author": ["Author1", "Author2"],
        "preconditions": ["Precond A", ""],
        "postconditions": ["Postcond A", ""],
        "expected_result": ["Result A", "Result B"],
        "tags": ["tag1;tag2", ""],
    }
    df = pd.DataFrame(data)

    # Convert to test cases
    test_cases = CSVImportExport.dataframe_to_test_cases(df)

    # Verify conversion
    assert len(test_cases) == 2
    assert test_cases[0].id == "TC-101"
    assert test_cases[0].name == "Test A"
    assert test_cases[0].status == TestCaseStatus.DRAFT
    assert test_cases[0].priority == TestCasePriority.HIGH
    assert test_cases[0].author == "Author1"
    assert test_cases[0].preconditions == ["Precond A"]
    assert test_cases[0].tags == ["tag1", "tag2"]

    assert test_cases[1].status == TestCaseStatus.APPROVED
    assert test_cases[1].priority == TestCasePriority.MEDIUM

    print("[OK] dataframe_to_test_cases test passed")


def test_export_import_csv():
    """Test export to CSV and import from CSV."""
    # Create sample test cases
    test_cases = [
        TestCase(
            id="TC-201",
            name="Export Test 1",
            objective="Test export",
            module="Export Module",
            status=TestCaseStatus.DRAFT,
            priority=TestCasePriority.LOW,
            author="Exporter",
            preconditions=["Pre 1", "Pre 2"],
            postconditions=["Post 1"],
            expected_result="Export works",
            tags=["export", "test"],
        ),
        TestCase(
            id="TC-202",
            name="Export Test 2",
            objective="Test import",
            module="Import Module",
            status=TestCaseStatus.APPROVED,
            priority=TestCasePriority.HIGH,
            author="Importer",
            expected_result="Import works",
            tags=["import"],
        ),
    ]

    # Export to CSV
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w") as f:
        csv_path = f.name

    try:
        # Export
        CSVImportExport.export_test_cases_to_csv(test_cases, csv_path)

        # Verify file exists and has content
        assert os.path.exists(csv_path)
        with open(csv_path, "r", encoding="utf-8") as f:
            content = f.read()
            assert "TC-201" in content
            assert "Export Test 1" in content

        # Import back
        imported_cases, errors = CSVImportExport.import_test_cases_from_csv(csv_path)
        assert len(errors) == 0, f"Import errors: {errors}"

        # Verify import
        assert len(imported_cases) == 2
        imported_ids = {case.id for case in imported_cases}
        assert "TC-201" in imported_ids
        assert "TC-202" in imported_ids

        # Find TC-201 and verify details
        for case in imported_cases:
            if case.id == "TC-201":
                assert case.name == "Export Test 1"
                assert case.status == TestCaseStatus.DRAFT
                assert case.priority == TestCasePriority.LOW
                assert case.author == "Exporter"
                assert len(case.preconditions) == 2
                assert "Pre 1" in case.preconditions
                assert "export" in case.tags
                break

        print("[OK] CSV export/import roundtrip test passed")

    finally:
        if os.path.exists(csv_path):
            os.unlink(csv_path)


def test_create_template():
    """Test creation of CSV template."""
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w") as f:
        template_path = f.name

    try:
        # Create template
        CSVImportExport.create_csv_template(template_path)

        # Verify template exists and has headers
        assert os.path.exists(template_path)
        with open(template_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            assert len(lines) > 0
            headers = lines[0].strip().split(",")
            expected_headers = [
                "id",
                "name",
                "objective",
                "module",
                "status",
                "priority",
                "author",
            ]
            for header in expected_headers:
                assert header in headers

        # Try to import empty template (should produce empty list)
        cases, errors = CSVImportExport.import_test_cases_from_csv(template_path)
        assert len(errors) == 0, f"Import errors: {errors}"
        # Should have 0 or 1 row (header only)
        assert len(cases) == 0 or len(cases) == 1

        print("[OK] CSV template creation test passed")

    finally:
        if os.path.exists(template_path):
            os.unlink(template_path)


def test_excel_export():
    """Test Excel export (if pandas supports it)."""
    try:
        import openpyxl
    except ImportError:
        print("[SKIP] openpyxl not installed, skipping Excel test")
        return

    test_cases = [
        TestCase(
            id="TC-301",
            name="Excel Test",
            objective="Test Excel export",
            module="Excel Module",
            status=TestCaseStatus.DRAFT,
            priority=TestCasePriority.MEDIUM,
            author="Excel User",
        ),
    ]

    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        excel_path = f.name

    try:
        # Export to Excel
        CSVImportExport.export_test_cases_to_excel(test_cases, excel_path)

        # Verify file exists
        assert os.path.exists(excel_path)

        # Read back with pandas
        df = pd.read_excel(excel_path)
        assert len(df) == 1
        assert df.iloc[0]["id"] == "TC-301"

        print("[OK] Excel export test passed")

    finally:
        if os.path.exists(excel_path):
            os.unlink(excel_path)


if __name__ == "__main__":
    print("Testing CSV import/export functionality...")
    test_test_cases_to_dataframe()
    test_dataframe_to_test_cases()
    test_export_import_csv()
    test_create_template()
    test_excel_export()
    print("\n[SUCCESS] All CSV import/export tests passed!")
