"""
Test case editor screen.
"""

import os
import sys
from pathlib import Path
from typing import Optional

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

from kivy.lang import Builder
from kivy.uix.screenmanager import Screen
from kivy.properties import ObjectProperty, StringProperty

# Local imports
from src.core.models import TestCase, TestCaseStatus, TestCasePriority, TestStep
from src.gui.components.test_case_form import TestCaseForm


class TestCaseEditorScreen(Screen):
    """
    Screen for editing test cases using form editor.
    """

    # Properties
    test_case_id = StringProperty("")
    test_case = ObjectProperty(None, allownone=True)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = "test_case_editor"
        self.app = None  # Will be set by main app
        self._setup_ui()

    def _setup_ui(self):
        """Setup the user interface."""
        from kivymd.uix.boxlayout import MDBoxLayout

        self.layout = MDBoxLayout(orientation="vertical")
        self.add_widget(self.layout)

        # Test case form will be added when loading a test case

    def on_enter(self):
        """Called when screen is entered."""
        # Get reference to main app
        from kivy.app import App

        self.app = App.get_running_app()

    def load_test_case(self, case_id: str):
        """Load a test case for editing."""
        self.test_case_id = case_id

        if not self.app or not hasattr(self.app, "test_case_repo"):
            print("Error: App or test case repository not available")
            return

        # Load test case from repository
        self.test_case = self.app.test_case_repo.get_test_case(case_id)

        if not self.test_case:
            print(f"Error: Test case {case_id} not found")
            return

        # Clear existing widgets
        self.layout.clear_widgets()

        # Create test case form
        self.form = TestCaseForm()
        self.form.load_test_case(self.test_case)
        self.form.on_save = self._save_test_case
        self.form.on_cancel = self._close_editor

        self.layout.add_widget(self.form)

    def create_new_test_case(self):
        """Create a new test case."""
        from datetime import datetime
        import uuid

        # Generate ID
        case_id = f"TC-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8]}"

        # Create empty test case
        self.test_case = TestCase(
            id=case_id,
            name="New Test Case",
            objective="",
            status=TestCaseStatus.DRAFT,
            priority=TestCasePriority.MEDIUM,
            author="",
        )

        self.test_case_id = case_id

        # Clear existing widgets
        self.layout.clear_widgets()

        # Create test case form
        self.form = TestCaseForm()
        self.form.load_test_case(self.test_case)
        self.form.on_save = self._save_test_case
        self.form.on_cancel = self._close_editor

        self.layout.add_widget(self.form)

    def _save_test_case(self, data: dict):
        """Save test case from form data."""
        if not self.app:
            return

        try:
            # Convert form data to TestCase object
            test_case = self._create_test_case_from_data(data)

            # Save to repository
            if self.test_case_id:
                # Update existing
                success = self.app.test_case_repo.update_test_case(test_case)
            else:
                # Create new
                success = self.app.test_case_repo.create_test_case(test_case)

            if success:
                print(f"Test case saved: {test_case.id}")

                # Update Git repository
                if hasattr(self.app, "git_manager") and self.app.git_manager:
                    self.app.git_manager.commit_test_case(
                        test_case, f"Updated test case: {test_case.name}"
                    )

                # Update the stored test case
                self.test_case = test_case
                self.test_case_id = test_case.id
            else:
                print("Error saving test case")

        except Exception as e:
            print(f"Error saving test case: {e}")

    def _create_test_case_from_data(self, data: dict) -> TestCase:
        """Create TestCase object from form data."""
        from datetime import datetime

        # Create test steps
        test_steps = []
        for step_data in data.get("test_steps", []):
            test_steps.append(
                TestStep(
                    step_number=step_data["step_number"],
                    action=step_data["action"],
                    expected_result=step_data["expected_result"],
                    actual_result=step_data.get("actual_result"),
                    status=TestCaseStatus(step_data.get("status", "not_executed")),
                )
            )

        # Create TestCase object
        return TestCase(
            id=data["id"],
            name=data["name"],
            objective=data["objective"],
            module=data["module"],
            submodule=data["submodule"] or None,
            feature=data["feature"] or None,
            status=TestCaseStatus(data["status"]),
            priority=TestCasePriority(data["priority"]),
            author=data["author"],
            preconditions=data.get("preconditions", []),
            postconditions=data.get("postconditions", []),
            test_steps=test_steps,
            expected_result="",  # Could be derived from steps
            actual_result="",
            test_plan_id=self.test_case.test_plan_id if self.test_case else None,
            requirements=data.get("requirements", []),
            dependencies=data.get("dependencies", []),
            tags=[],  # Could add tags field to form
            custom_fields={},
            attachments=data.get("attachments", []),
            notes=data.get("notes", ""),
            modified_date=datetime.now(),
        )

    def _close_editor(self):
        """Close the editor and return to test cases screen."""
        if self.app and hasattr(self.app, "switch_screen"):
            self.app.switch_screen("test_cases")

    def on_leave(self):
        """Called when leaving the screen."""
        # Clean up
        self.layout.clear_widgets()
        self.form = None
