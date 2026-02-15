"""
Test case form editor component.
"""

import os
import sys
from pathlib import Path
from typing import Optional, List, Callable

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

from kivy.lang import Builder
from kivy.properties import (
    StringProperty,
    ObjectProperty,
    BooleanProperty,
    NumericProperty,
    ListProperty,
)
from kivy.clock import Clock
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout

# KivyMD imports
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDFlatButton, MDRaisedButton, MDIconButton
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.textfield import MDTextField
from kivymd.uix.label import MDLabel
from kivymd.uix.dialog import MDDialog
from kivymd.uix.list import MDList, OneLineListItem, TwoLineListItem
from kivymd.uix.selectioncontrol import MDCheckbox
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.datatables import MDDataTable
from kivy.metrics import dp

# Local imports
from src.core.models import TestCase, TestCaseStatus, TestCasePriority, TestStep


class TestStepEditor(MDBoxLayout):
    """Editor for a single test step."""

    step_number = NumericProperty(1)
    action = StringProperty("")
    expected_result = StringProperty("")
    actual_result = StringProperty("")
    status = StringProperty("not_executed")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.spacing = "10dp"
        self.padding = "10dp"
        self._setup_ui()

    def _setup_ui(self):
        """Setup the user interface."""
        # Step header
        header = MDBoxLayout(orientation="horizontal", size_hint_y=None, height="40dp")

        step_label = MDLabel(
            text=f"Step {self.step_number}", theme_text_color="Primary", bold=True
        )

        delete_button = MDIconButton(
            icon="delete",
            size_hint=(None, None),
            size=("40dp", "40dp"),
            on_release=lambda x: self._delete_step(),
        )

        header.add_widget(step_label)
        header.add_widget(delete_button)
        self.add_widget(header)

        # Action field
        self.action_field = MDTextField(
            hint_text="Action",
            text=self.action,
            multiline=True,
            mode="fill",
            size_hint_y=None,
            height="80dp",
        )
        self.action_field.bind(text=self._on_action_changed)
        self.add_widget(self.action_field)

        # Expected result field
        self.expected_field = MDTextField(
            hint_text="Expected Result",
            text=self.expected_result,
            multiline=True,
            mode="fill",
            size_hint_y=None,
            height="80dp",
        )
        self.expected_field.bind(text=self._on_expected_changed)
        self.add_widget(self.expected_field)

        # Actual result field (optional)
        self.actual_field = MDTextField(
            hint_text="Actual Result (optional)",
            text=self.actual_result,
            multiline=True,
            mode="fill",
            size_hint_y=None,
            height="60dp",
        )
        self.actual_field.bind(text=self._on_actual_changed)
        self.add_widget(self.actual_field)

        # Status selector
        status_layout = MDBoxLayout(
            orientation="horizontal", size_hint_y=None, height="40dp", spacing="10dp"
        )

        status_label = MDLabel(text="Status:", size_hint_x=0.3)

        # In production, would use MDDropdownMenu
        self.status_field = MDTextField(
            hint_text="Status", text=self.status, size_hint_x=0.7
        )

        status_layout.add_widget(status_label)
        status_layout.add_widget(self.status_field)
        self.add_widget(status_layout)

    def _on_action_changed(self, instance, value):
        self.action = value

    def _on_expected_changed(self, instance, value):
        self.expected_result = value

    def _on_actual_changed(self, instance, value):
        self.actual_result = value

    def _delete_step(self):
        """Delete this step."""
        # This would trigger callback to parent to remove
        if hasattr(self, "on_delete"):
            self.on_delete(self)

    def get_step(self) -> dict:
        """Get step data as dictionary."""
        return {
            "step_number": self.step_number,
            "action": self.action,
            "expected_result": self.expected_result,
            "actual_result": self.actual_result,
            "status": self.status,
        }

    def set_step(self, step: dict):
        """Set step data from dictionary."""
        self.step_number = step.get("step_number", 1)
        self.action = step.get("action", "")
        self.expected_result = step.get("expected_result", "")
        self.actual_result = step.get("actual_result", "")
        self.status = step.get("status", "not_executed")

        # Update UI fields
        if hasattr(self, "action_field"):
            self.action_field.text = self.action
            self.expected_field.text = self.expected_result
            self.actual_field.text = self.actual_result
            self.status_field.text = self.status


class TestCaseForm(MDBoxLayout):
    """
    Form for editing test cases.

    Features:
    - All ISTQB standard fields
    - Dynamic test steps management
    - Preconditions and postconditions
    - Requirements and dependencies
    - Attachments support
    """

    # Properties
    test_case = ObjectProperty(None, allownone=True)
    modified = BooleanProperty(False)

    # Callbacks
    on_save = ObjectProperty(None)
    on_cancel = ObjectProperty(None)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.spacing = "10dp"
        self.padding = "10dp"

        self._setup_ui()

    def _setup_ui(self):
        """Setup the user interface."""
        # Create toolbar
        self._create_toolbar()

        # Create form content
        self._create_form_content()

    def _create_toolbar(self):
        """Create form toolbar."""
        self.toolbar = MDTopAppBar(
            title="Test Case Editor",
            elevation=4,
            left_action_items=[
                ["arrow-left", lambda x: self._on_back()],
            ],
            right_action_items=[
                ["content-save", lambda x: self._save()],
                ["cancel", lambda x: self._cancel()],
                ["help-circle-outline", lambda x: self._show_help()],
            ],
        )
        self.add_widget(self.toolbar)

    def _create_form_content(self):
        """Create the form content area."""
        # Scrollable form
        self.form_scroll = ScrollView(size_hint=(1, 1))
        self.form_content = MDBoxLayout(
            orientation="vertical", spacing="15dp", padding="15dp", size_hint_y=None
        )
        self.form_content.bind(minimum_height=self.form_content.setter("height"))

        # Add form sections
        self._add_basic_info_section()
        self._add_classification_section()
        self._add_preconditions_section()
        self._add_test_steps_section()
        self._add_postconditions_section()
        self._add_requirements_section()
        self._add_attachments_section()
        self._add_notes_section()

        self.form_scroll.add_widget(self.form_content)
        self.add_widget(self.form_scroll)

    def _add_basic_info_section(self):
        """Add basic information section."""
        section = self._create_section_header("Basic Information")
        self.form_content.add_widget(section)

        # ID field
        self.id_field = self._create_text_field("ID", "TC-001", required=True)
        self.form_content.add_widget(self.id_field)

        # Name field
        self.name_field = self._create_text_field(
            "Name", "Test Case Name", required=True
        )
        self.form_content.add_widget(self.name_field)

        # Objective field
        self.objective_field = self._create_text_field(
            "Objective",
            "What is the objective of this test case?",
            multiline=True,
            height="80dp",
        )
        self.form_content.add_widget(self.objective_field)

        # Author field
        self.author_field = self._create_text_field("Author", "")
        self.form_content.add_widget(self.author_field)

    def _add_classification_section(self):
        """Add classification section."""
        section = self._create_section_header("Classification")
        self.form_content.add_widget(section)

        # Module, Submodule, Feature
        self.module_field = self._create_text_field("Module", "")
        self.form_content.add_widget(self.module_field)

        self.submodule_field = self._create_text_field("Submodule", "")
        self.form_content.add_widget(self.submodule_field)

        self.feature_field = self._create_text_field("Feature", "")
        self.form_content.add_widget(self.feature_field)

        # Status and priority (would use dropdowns in production)
        status_layout = MDBoxLayout(
            orientation="horizontal", size_hint_y=None, height="40dp", spacing="10dp"
        )

        status_label = MDLabel(text="Status:", size_hint_x=0.3)
        self.status_field = MDTextField(hint_text="draft", size_hint_x=0.7)
        status_layout.add_widget(status_label)
        status_layout.add_widget(self.status_field)
        self.form_content.add_widget(status_layout)

        priority_layout = MDBoxLayout(
            orientation="horizontal", size_hint_y=None, height="40dp", spacing="10dp"
        )

        priority_label = MDLabel(text="Priority:", size_hint_x=0.3)
        self.priority_field = MDTextField(hint_text="medium", size_hint_x=0.7)
        priority_layout.add_widget(priority_label)
        priority_layout.add_widget(self.priority_field)
        self.form_content.add_widget(priority_layout)

    def _add_preconditions_section(self):
        """Add preconditions section."""
        section = self._create_section_header("Preconditions")
        self.form_content.add_widget(section)

        # Preconditions list
        self.preconditions_layout = MDBoxLayout(
            orientation="vertical", spacing="5dp", size_hint_y=None
        )
        self.preconditions_layout.bind(
            minimum_height=self.preconditions_layout.setter("height")
        )

        add_button = MDFlatButton(
            text="Add Precondition", on_release=lambda x: self._add_precondition()
        )
        self.preconditions_layout.add_widget(add_button)

        self.form_content.add_widget(self.preconditions_layout)

    def _add_test_steps_section(self):
        """Add test steps section."""
        section = self._create_section_header("Test Steps")
        self.form_content.add_widget(section)

        # Test steps container
        self.test_steps_layout = MDBoxLayout(
            orientation="vertical", spacing="10dp", size_hint_y=None
        )
        self.test_steps_layout.bind(
            minimum_height=self.test_steps_layout.setter("height")
        )

        add_step_button = MDRaisedButton(
            text="Add Test Step", on_release=lambda x: self._add_test_step()
        )
        self.test_steps_layout.add_widget(add_step_button)

        self.form_content.add_widget(self.test_steps_layout)

    def _add_postconditions_section(self):
        """Add postconditions section."""
        section = self._create_section_header("Postconditions")
        self.form_content.add_widget(section)

        # Postconditions list (similar to preconditions)
        self.postconditions_layout = MDBoxLayout(
            orientation="vertical", spacing="5dp", size_hint_y=None
        )
        self.postconditions_layout.bind(
            minimum_height=self.postconditions_layout.setter("height")
        )

        add_button = MDFlatButton(
            text="Add Postcondition", on_release=lambda x: self._add_postcondition()
        )
        self.postconditions_layout.add_widget(add_button)

        self.form_content.add_widget(self.postconditions_layout)

    def _add_requirements_section(self):
        """Add requirements section."""
        section = self._create_section_header("Requirements")
        self.form_content.add_widget(section)

        # Requirements field
        self.requirements_field = self._create_text_field(
            "Requirement IDs (comma-separated)", "REQ-001, REQ-002"
        )
        self.form_content.add_widget(self.requirements_field)

        # Dependencies field
        self.dependencies_field = self._create_text_field(
            "Dependencies (comma-separated Test Case IDs)", "TC-002, TC-003"
        )
        self.form_content.add_widget(self.dependencies_field)

    def _add_attachments_section(self):
        """Add attachments section."""
        section = self._create_section_header("Attachments")
        self.form_content.add_widget(section)

        # Attachments field
        self.attachments_field = self._create_text_field(
            "Attachment filenames (comma-separated)", "screenshot.png, log.txt"
        )
        self.form_content.add_widget(self.attachments_field)

    def _add_notes_section(self):
        """Add notes section."""
        section = self._create_section_header("Notes")
        self.form_content.add_widget(section)

        # Notes field
        self.notes_field = self._create_text_field(
            "Notes", "Additional notes...", multiline=True, height="100dp"
        )
        self.form_content.add_widget(self.notes_field)

    def _create_section_header(self, title: str) -> MDLabel:
        """Create a section header label."""
        return MDLabel(
            text=title,
            theme_text_color="Primary",
            bold=True,
            size_hint_y=None,
            height="40dp",
        )

    def _create_text_field(
        self,
        hint: str,
        default: str = "",
        required: bool = False,
        multiline: bool = False,
        height: str = "40dp",
    ) -> MDTextField:
        """Create a standardized text field."""
        field = MDTextField(
            hint_text=hint,
            text=default,
            multiline=multiline,
            mode="fill",
            size_hint_y=None,
            height=height,
            required=required,
        )
        field.bind(text=lambda instance, value: setattr(self, "modified", True))
        return field

    def _add_precondition(self):
        """Add a precondition field."""
        precondition_field = self._create_text_field(
            "Precondition", "", multiline=True, height="60dp"
        )
        self.preconditions_layout.add_widget(precondition_field)

    def _add_postcondition(self):
        """Add a postcondition field."""
        postcondition_field = self._create_text_field(
            "Postcondition", "", multiline=True, height="60dp"
        )
        self.postconditions_layout.add_widget(postcondition_field)

    def _add_test_step(self):
        """Add a test step editor."""
        step_number = len(self.test_steps_layout.children)  # Rough count
        step_editor = TestStepEditor(step_number=step_number + 1)
        step_editor.on_delete = self._remove_test_step
        self.test_steps_layout.add_widget(step_editor)

    def _remove_test_step(self, step_editor):
        """Remove a test step editor."""
        self.test_steps_layout.remove_widget(step_editor)
        # Renumber remaining steps
        for i, child in enumerate(self.test_steps_layout.children):
            if isinstance(child, TestStepEditor):
                child.step_number = i + 1

    def _on_back(self):
        """Handle back button press."""
        if self.modified:
            self._show_unsaved_changes_dialog()
        elif self.on_cancel:
            self.on_cancel()

    def _save(self):
        """Save the test case."""
        if self.on_save:
            test_case = self._collect_form_data()
            self.on_save(test_case)
            self.modified = False

    def _cancel(self):
        """Cancel editing."""
        if self.on_cancel:
            self.on_cancel()

    def _show_help(self):
        """Show help dialog."""
        help_text = """# Test Case Editor Help

## Required Fields
- ID: Unique identifier (e.g., TC-001)
- Name: Descriptive name
- Objective: Purpose of the test

## Test Steps
Each step should have:
1. Action: What to do
2. Expected Result: What should happen
3. Actual Result: What actually happened (filled during execution)
4. Status: Execution status

## Status Values
- not_executed: Test not yet run
- passed: Test passed
- failed: Test failed
- blocked: Test blocked by issue
- skipped: Test skipped

## Priority Values
- low: Low priority
- medium: Medium priority
- high: High priority
- critical: Critical priority
"""
        self._show_message("Help", help_text)

    def _show_message(self, title: str, message: str):
        """Show a message dialog."""
        dialog = MDDialog(
            title=title,
            text=message,
            buttons=[MDFlatButton(text="OK", on_release=lambda x: dialog.dismiss())],
        )
        dialog.open()

    def _show_unsaved_changes_dialog(self):
        """Show dialog for unsaved changes."""
        dialog = MDDialog(
            title="Unsaved Changes",
            text="You have unsaved changes. Save before closing?",
            buttons=[
                MDFlatButton(
                    text="Discard",
                    on_release=lambda x: (dialog.dismiss(), self._cancel()),
                ),
                MDFlatButton(text="Cancel", on_release=lambda x: dialog.dismiss()),
                MDFlatButton(
                    text="Save", on_release=lambda x: (dialog.dismiss(), self._save())
                ),
            ],
        )
        dialog.open()

    def _collect_form_data(self) -> dict:
        """Collect data from form fields."""
        data = {
            "id": self.id_field.text,
            "name": self.name_field.text,
            "objective": self.objective_field.text,
            "module": self.module_field.text,
            "submodule": self.submodule_field.text,
            "feature": self.feature_field.text,
            "status": self.status_field.text,
            "priority": self.priority_field.text,
            "author": self.author_field.text,
            "preconditions": [],
            "postconditions": [],
            "test_steps": [],
            "requirements": [],
            "dependencies": [],
            "attachments": [],
            "notes": self.notes_field.text,
        }

        # Collect preconditions
        for child in self.preconditions_layout.children:
            if isinstance(child, MDTextField):
                if child.text.strip():
                    data["preconditions"].append(child.text.strip())

        # Collect postconditions
        for child in self.postconditions_layout.children:
            if isinstance(child, MDTextField):
                if child.text.strip():
                    data["postconditions"].append(child.text.strip())

        # Collect test steps
        for child in self.test_steps_layout.children:
            if isinstance(child, TestStepEditor):
                data["test_steps"].append(child.get_step())

        # Parse comma-separated lists
        if self.requirements_field.text:
            data["requirements"] = [
                r.strip() for r in self.requirements_field.text.split(",")
            ]

        if self.dependencies_field.text:
            data["dependencies"] = [
                d.strip() for d in self.dependencies_field.text.split(",")
            ]

        if self.attachments_field.text:
            data["attachments"] = [
                a.strip() for a in self.attachments_field.text.split(",")
            ]

        return data

    def load_test_case(self, test_case: TestCase):
        """Load a test case into the form."""
        self.test_case = test_case

        # Basic fields
        self.id_field.text = test_case.id
        self.name_field.text = test_case.name
        self.objective_field.text = test_case.objective
        self.module_field.text = test_case.module
        self.submodule_field.text = test_case.submodule or ""
        self.feature_field.text = test_case.feature or ""
        self.status_field.text = test_case.status.value
        self.priority_field.text = test_case.priority.value
        self.author_field.text = test_case.author

        # Preconditions
        for precondition in test_case.preconditions:
            field = self._create_text_field(
                "Precondition", precondition, multiline=True, height="60dp"
            )
            self.preconditions_layout.add_widget(field)

        # Postconditions
        for postcondition in test_case.postconditions:
            field = self._create_text_field(
                "Postcondition", postcondition, multiline=True, height="60dp"
            )
            self.postconditions_layout.add_widget(field)

        # Test steps
        for step in test_case.test_steps:
            step_editor = TestStepEditor()
            step_editor.set_step(
                {
                    "step_number": step.step_number,
                    "action": step.action,
                    "expected_result": step.expected_result,
                    "actual_result": step.actual_result or "",
                    "status": step.status.value,
                }
            )
            step_editor.on_delete = self._remove_test_step
            self.test_steps_layout.add_widget(step_editor)

        # Lists
        self.requirements_field.text = ", ".join(test_case.requirements)
        self.dependencies_field.text = ", ".join(test_case.dependencies)
        self.attachments_field.text = ", ".join(test_case.attachments)
        self.notes_field.text = test_case.notes or ""

        self.modified = False

    def clear_form(self):
        """Clear the form for new test case."""
        # This would clear all fields
        self.id_field.text = ""
        self.name_field.text = ""
        self.objective_field.text = ""
        # ... etc

        self.modified = False
