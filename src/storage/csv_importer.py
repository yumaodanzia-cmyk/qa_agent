"""
CSV import/export utilities for test cases and test plans.

Provides functions to convert between TestCase/TestPlan objects and CSV format,
as well as import/export from/to CSV files.

Requirements:
- pandas>=1.5.0
- openpyxl>=3.1.0 (for Excel support)
"""

import os
import csv
import logging
from datetime import datetime
from typing import List, Optional, Dict, Any, Union, Tuple
from pathlib import Path

import pandas as pd

from src.core.models.test_case import (
    TestCase,
    TestCaseStatus,
    TestCasePriority,
    TestStep,
)
from src.core.models.test_plan import TestPlan, TestPlanStatus

logger = logging.getLogger(__name__)


class CSVImportExport:
    """CSV import/export utilities for test management data."""

    # Default CSV encoding
    DEFAULT_ENCODING = "utf-8"

    # CSV dialect settings
    CSV_DIALECT = "excel"

    @staticmethod
    def test_cases_to_dataframe(test_cases: List[TestCase]) -> pd.DataFrame:
        """Convert a list of TestCase objects to pandas DataFrame.

        Args:
            test_cases: List of TestCase objects

        Returns:
            pandas DataFrame with test case data
        """
        if not test_cases:
            return pd.DataFrame()

        data = []
        for case in test_cases:
            # Flatten test case data for CSV
            row = {
                "id": case.id,
                "name": case.name,
                "objective": case.objective,
                "module": case.module,
                "submodule": case.submodule or "",
                "feature": case.feature or "",
                "status": case.status.value,
                "priority": case.priority.value,
                "author": case.author,
                "reviewer": case.reviewer or "",
                "created_date": case.created_date.isoformat()
                if case.created_date
                else "",
                "modified_date": case.modified_date.isoformat()
                if case.modified_date
                else "",
                "last_executed_date": case.last_executed_date.isoformat()
                if case.last_executed_date
                else "",
                "preconditions": "; ".join(case.preconditions)
                if case.preconditions
                else "",
                "postconditions": "; ".join(case.postconditions)
                if case.postconditions
                else "",
                "expected_result": case.expected_result,
                "actual_result": case.actual_result or "",
                "test_plan_id": case.test_plan_id or "",
                "requirements": "; ".join(case.requirements)
                if case.requirements
                else "",
                "dependencies": "; ".join(case.dependencies)
                if case.dependencies
                else "",
                "tags": "; ".join(case.tags) if case.tags else "",
                "notes": case.notes,
                # Test steps are stored as JSON string (could be expanded to multiple columns)
                "test_steps": CSVImportExport._test_steps_to_json(case.test_steps),
            }
            data.append(row)

        return pd.DataFrame(data)

    @staticmethod
    def dataframe_to_test_cases(df: pd.DataFrame) -> List[TestCase]:
        """Convert pandas DataFrame to list of TestCase objects.

        Args:
            df: pandas DataFrame with test case data

        Returns:
            List of TestCase objects

        Raises:
            ValueError: If required columns are missing or data is invalid
        """
        test_cases = []

        # Check required columns
        required_columns = ["id", "name"]
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            raise ValueError(f"Missing required columns: {missing_columns}")

        for _, row in df.iterrows():
            try:
                # Parse test steps from JSON
                test_steps = []
                test_steps_json = row.get("test_steps", "[]")
                if test_steps_json and test_steps_json != "":
                    test_steps = CSVImportExport._json_to_test_steps(test_steps_json)

                # Parse dates
                created_date = None
                if (
                    pd.notna(row.get("created_date"))
                    and row.get("created_date", "").strip()
                ):
                    try:
                        created_date = datetime.fromisoformat(
                            str(row["created_date"]).replace("Z", "+00:00")
                        )
                    except (ValueError, TypeError):
                        created_date = datetime.now()

                modified_date = None
                if (
                    pd.notna(row.get("modified_date"))
                    and row.get("modified_date", "").strip()
                ):
                    try:
                        modified_date = datetime.fromisoformat(
                            str(row["modified_date"]).replace("Z", "+00:00")
                        )
                    except (ValueError, TypeError):
                        modified_date = datetime.now()

                last_executed_date = None
                if (
                    pd.notna(row.get("last_executed_date"))
                    and row.get("last_executed_date", "").strip()
                ):
                    try:
                        last_executed_date = datetime.fromisoformat(
                            str(row["last_executed_date"]).replace("Z", "+00:00")
                        )
                    except (ValueError, TypeError):
                        pass

                # Parse list fields (semicolon-separated)
                preconditions = []
                if (
                    pd.notna(row.get("preconditions"))
                    and row.get("preconditions", "").strip()
                ):
                    preconditions = [
                        s.strip()
                        for s in str(row["preconditions"]).split(";")
                        if s.strip()
                    ]

                postconditions = []
                if (
                    pd.notna(row.get("postconditions"))
                    and row.get("postconditions", "").strip()
                ):
                    postconditions = [
                        s.strip()
                        for s in str(row["postconditions"]).split(";")
                        if s.strip()
                    ]

                requirements = []
                if (
                    pd.notna(row.get("requirements"))
                    and row.get("requirements", "").strip()
                ):
                    requirements = [
                        s.strip()
                        for s in str(row["requirements"]).split(";")
                        if s.strip()
                    ]

                dependencies = []
                if (
                    pd.notna(row.get("dependencies"))
                    and row.get("dependencies", "").strip()
                ):
                    dependencies = [
                        s.strip()
                        for s in str(row["dependencies"]).split(";")
                        if s.strip()
                    ]

                tags = []
                if pd.notna(row.get("tags")) and row.get("tags", "").strip():
                    tags = [s.strip() for s in str(row["tags"]).split(";") if s.strip()]

                # Create TestCase object
                test_case = TestCase(
                    id=str(row["id"]),
                    name=str(row["name"]),
                    objective=str(row.get("objective", "")),
                    module=str(row.get("module", "")),
                    submodule=str(row.get("submodule", ""))
                    if pd.notna(row.get("submodule"))
                    else None,
                    feature=str(row.get("feature", ""))
                    if pd.notna(row.get("feature"))
                    else None,
                    status=TestCaseStatus(str(row.get("status", "draft")).lower()),
                    priority=TestCasePriority(
                        str(row.get("priority", "medium")).lower()
                    ),
                    author=str(row.get("author", "")),
                    reviewer=str(row.get("reviewer", ""))
                    if pd.notna(row.get("reviewer"))
                    else None,
                    created_date=created_date or datetime.now(),
                    modified_date=modified_date or datetime.now(),
                    last_executed_date=last_executed_date,
                    preconditions=preconditions,
                    postconditions=postconditions,
                    test_steps=test_steps,
                    expected_result=str(row.get("expected_result", "")),
                    actual_result=str(row.get("actual_result", ""))
                    if pd.notna(row.get("actual_result"))
                    else None,
                    test_plan_id=str(row.get("test_plan_id", ""))
                    if pd.notna(row.get("test_plan_id"))
                    else None,
                    requirements=requirements,
                    dependencies=dependencies,
                    tags=tags,
                    notes=str(row.get("notes", "")),
                )

                test_cases.append(test_case)

            except Exception as e:
                logger.error(f"Failed to parse test case from row {_}: {e}")
                # Continue with next row
                continue

        return test_cases

    @staticmethod
    def export_test_cases_to_csv(
        test_cases: List[TestCase],
        file_path: Union[str, Path],
        encoding: str = DEFAULT_ENCODING,
    ) -> bool:
        """Export test cases to CSV file.

        Args:
            test_cases: List of TestCase objects
            file_path: Path to output CSV file
            encoding: File encoding

        Returns:
            True if successful, False otherwise
        """
        try:
            df = CSVImportExport.test_cases_to_dataframe(test_cases)

            # Ensure directory exists
            output_path = Path(file_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            # Write to CSV
            df.to_csv(file_path, index=False, encoding=encoding)
            logger.info(f"Exported {len(test_cases)} test cases to {file_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to export test cases to CSV: {e}")
            return False

    @staticmethod
    def export_test_cases_to_excel(
        test_cases: List[TestCase],
        file_path: Union[str, Path],
        sheet_name: str = "Test Cases",
    ) -> bool:
        """Export test cases to Excel file.

        Args:
            test_cases: List of TestCase objects
            file_path: Path to output Excel file
            sheet_name: Name of the Excel sheet

        Returns:
            True if successful, False otherwise
        """
        try:
            df = CSVImportExport.test_cases_to_dataframe(test_cases)

            # Ensure directory exists
            output_path = Path(file_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            # Write to Excel
            with pd.ExcelWriter(file_path, engine="openpyxl") as writer:
                df.to_excel(writer, sheet_name=sheet_name, index=False)

            logger.info(f"Exported {len(test_cases)} test cases to {file_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to export test cases to Excel: {e}")
            return False

    @staticmethod
    def import_test_cases_from_csv(
        file_path: Union[str, Path], encoding: str = DEFAULT_ENCODING
    ) -> Tuple[List[TestCase], List[str]]:
        """Import test cases from CSV file.

        Args:
            file_path: Path to input CSV file
            encoding: File encoding

        Returns:
            Tuple of (list of TestCase objects, list of error messages)
        """
        errors = []

        try:
            # Read CSV file
            df = pd.read_csv(file_path, encoding=encoding, dtype=str)

            # Convert DataFrame to test cases
            test_cases = CSVImportExport.dataframe_to_test_cases(df)

            logger.info(f"Imported {len(test_cases)} test cases from {file_path}")
            return test_cases, errors

        except Exception as e:
            error_msg = f"Failed to import test cases from CSV: {e}"
            logger.error(error_msg)
            errors.append(error_msg)
            return [], errors

    @staticmethod
    def import_test_cases_from_excel(
        file_path: Union[str, Path],
        sheet_name: str = "Test Cases",
        encoding: str = DEFAULT_ENCODING,
    ) -> Tuple[List[TestCase], List[str]]:
        """Import test cases from Excel file.

        Args:
            file_path: Path to input Excel file
            sheet_name: Name of the Excel sheet
            encoding: File encoding

        Returns:
            Tuple of (list of TestCase objects, list of error messages)
        """
        errors = []

        try:
            # Read Excel file
            df = pd.read_excel(file_path, sheet_name=sheet_name, dtype=str)

            # Convert DataFrame to test cases
            test_cases = CSVImportExport.dataframe_to_test_cases(df)

            logger.info(f"Imported {len(test_cases)} test cases from {file_path}")
            return test_cases, errors

        except Exception as e:
            error_msg = f"Failed to import test cases from Excel: {e}"
            logger.error(error_msg)
            errors.append(error_msg)
            return [], errors

    @staticmethod
    def create_csv_template(file_path: Union[str, Path]) -> bool:
        """Create a CSV template with column headers for test cases.

        Args:
            file_path: Path to output CSV template file

        Returns:
            True if successful, False otherwise
        """
        try:
            # Create template DataFrame with column descriptions
            columns = [
                ("id", "Test Case ID (required, unique)"),
                ("name", "Test Case Name (required)"),
                ("objective", "Test Objective"),
                ("module", "Module/Component"),
                ("submodule", "Sub-module"),
                ("feature", "Feature/Function"),
                (
                    "status",
                    "Status: draft, ready_for_review, in_review, approved, ready_for_execution, in_progress, passed, failed, blocked, skipped",
                ),
                ("priority", "Priority: critical, high, medium, low"),
                ("author", "Author"),
                ("reviewer", "Reviewer"),
                ("created_date", "Creation date (ISO format)"),
                ("modified_date", "Last modification date (ISO format)"),
                ("last_executed_date", "Last execution date (ISO format)"),
                ("preconditions", "Preconditions (semicolon-separated)"),
                ("postconditions", "Postconditions (semicolon-separated)"),
                ("expected_result", "Expected Result"),
                ("actual_result", "Actual Result"),
                ("test_plan_id", "Associated Test Plan ID"),
                ("requirements", "Requirements (semicolon-separated)"),
                ("dependencies", "Dependencies (semicolon-separated)"),
                ("tags", "Tags (semicolon-separated)"),
                ("notes", "Notes"),
                ("test_steps", "Test Steps (JSON format, use template if needed)"),
            ]

            # Create DataFrame with empty row
            df = pd.DataFrame(columns=[col[0] for col in columns])

            # Add description row
            description_row = {col[0]: col[1] for col in columns}
            df = pd.concat([df, pd.DataFrame([description_row])], ignore_index=True)

            # Write to CSV
            output_path = Path(file_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            df.to_csv(file_path, index=False, encoding=CSVImportExport.DEFAULT_ENCODING)
            logger.info(f"Created CSV template at {file_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to create CSV template: {e}")
            return False

    @staticmethod
    def _test_steps_to_json(test_steps: List[TestStep]) -> str:
        """Convert test steps to JSON string.

        Args:
            test_steps: List of TestStep objects

        Returns:
            JSON string representation
        """
        import json

        try:
            steps_data = [step.to_dict() for step in test_steps]
            return json.dumps(steps_data, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Failed to convert test steps to JSON: {e}")
            return "[]"

    @staticmethod
    def _json_to_test_steps(json_str: str) -> List[TestStep]:
        """Convert JSON string to test steps.

        Args:
            json_str: JSON string representation of test steps

        Returns:
            List of TestStep objects
        """
        import json

        try:
            if not json_str or json_str.strip() == "":
                return []

            steps_data = json.loads(json_str)
            return [TestStep.from_dict(step) for step in steps_data]
        except Exception as e:
            logger.error(f"Failed to parse test steps from JSON: {e}")
            return []


# Convenience functions
def export_test_cases_csv(
    test_cases: List[TestCase], file_path: Union[str, Path]
) -> bool:
    """Convenience function to export test cases to CSV."""
    return CSVImportExport.export_test_cases_to_csv(test_cases, file_path)


def import_test_cases_csv(
    file_path: Union[str, Path],
) -> Tuple[List[TestCase], List[str]]:
    """Convenience function to import test cases from CSV."""
    return CSVImportExport.import_test_cases_from_csv(file_path)


def create_csv_template(file_path: Union[str, Path]) -> bool:
    """Convenience function to create CSV template."""
    return CSVImportExport.create_csv_template(file_path)
