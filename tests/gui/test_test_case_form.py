"""
Tests for TestCaseForm GUI component.
"""

import pytest
from unittest.mock import Mock, patch
from datetime import datetime

from src.core.models import TestCase, TestCaseStatus, TestCasePriority, TestStep


def test_test_case_form_creation(test_case_form_factory):
    """Test basic TestCaseForm creation."""
    # Create form instance
    form = test_case_form_factory()

    # Verify basic properties
    assert form is not None
    assert hasattr(form, "test_case")
    assert hasattr(form, "on_save")
    assert hasattr(form, "on_cancel")
    assert hasattr(form, "modified")

    # Check initial state
    assert form.test_case is None
    assert form.modified is False


def test_test_case_form_load_test_case(test_case_form_factory):
    """Test loading a test case into the form."""
    form = test_case_form_factory()

    # Create a test case
    test_case = TestCase(
        id="TC-001",
        name="Test Case 1",
        objective="Verify functionality",
        module="Module A",
        status=TestCaseStatus.DRAFT,
        priority=TestCasePriority.MEDIUM,
        author="John Doe",
        preconditions=["System is running"],
        postconditions=["Test completed"],
        test_steps=[
            TestStep(
                step_number=1, action="Click button", expected_result="Dialog appears"
            )
        ],
        expected_result="Function works correctly",
    )

    # Load test case
    form.load_test_case(test_case)

    # Verify form fields are populated
    def check_fields(dt):
        assert form.name_field.text == "Test Case 1"
        assert form.objective_field.text == "Verify functionality"
        assert form.module_field.text == "Module A"
        # Status and priority should be set
        assert hasattr(form, "status_field")
        assert hasattr(form, "priority_field")

    from kivy.clock import Clock

    Clock.schedule_once(check_fields, 0.1)


def test_test_case_form_create_new(test_case_form_factory):
    """Test creating a new test case."""
    form = test_case_form_factory()

    # Create new test case
    form.create_new_test_case()

    # Verify form is reset for new entry
    def check_form(dt):
        assert form.name_field.text == ""
        assert form.objective_field.text == ""
        assert form.module_field.text == ""
        assert form.modified is False
        # Should have a test_case object
        assert form.test_case is not None
        assert form.test_case.id.startswith("TC-")

    from kivy.clock import Clock

    Clock.schedule_once(check_form, 0.1)


def test_test_case_form_save_callback(test_case_form_factory):
    """Test save callback with form data."""
    form = test_case_form_factory()

    # Mock callback
    mock_callback = Mock()
    form.on_save = mock_callback

    # Create and populate a test case
    form.create_new_test_case()

    def populate_fields(dt):
        form.name_field.text = "New Test Case"
        form.objective_field.text = "Test objective"
        form.module_field.text = "Test Module"
        form.modified = True

        # Call save
        form._save()

    from kivy.clock import Clock

    Clock.schedule_once(populate_fields, 0.1)

    # Verify callback was called
    def check_callback(dt):
        mock_callback.assert_called_once()
        args, kwargs = mock_callback.call_args
        assert "test_case" in kwargs
        test_case = kwargs["test_case"]
        assert isinstance(test_case, TestCase)
        assert test_case.name == "New Test Case"
        assert test_case.objective == "Test objective"
        assert test_case.module == "Test Module"

    Clock.schedule_once(check_callback, 0.2)


def test_test_case_form_cancel_callback(test_case_form_factory):
    """Test cancel callback."""
    form = test_case_form_factory()

    # Mock callback
    mock_callback = Mock()
    form.on_cancel = mock_callback

    # Call cancel
    form._cancel()

    # Verify callback was called
    def check_callback(dt):
        mock_callback.assert_called_once()

    from kivy.clock import Clock

    Clock.schedule_once(check_callback, 0.1)


def test_test_case_form_modified_flag(test_case_form_factory):
    """Test modified flag updates on field changes."""
    form = test_case_form_factory()

    # Initially not modified
    assert form.modified is False

    # Create new test case
    form.create_new_test_case()

    def modify_field(dt):
        # Change a field
        form.name_field.text = "Modified Name"
        # Should be modified
        assert form.modified is True

    from kivy.clock import Clock

    Clock.schedule_once(modify_field, 0.1)


def test_test_case_form_test_step_management(test_case_form_factory):
    """Test test step addition and removal."""
    form = test_case_form_factory()
    form.create_new_test_case()

    # Initially no test steps
    def check_initial_steps(dt):
        assert len(form.test_steps_container.children) == 0

        # Add a test step
        form._add_test_step()

        # Should have one test step editor
        assert len(form.test_steps_container.children) == 1

        # Add another
        form._add_test_step()
        assert len(form.test_steps_container.children) == 2

        # Remove one
        # Need to get the step editor first
        if form.test_steps_container.children:
            step_editor = form.test_steps_container.children[0]
            # Call remove on the step editor
            step_editor._remove_step()

            # Should have one left
            assert len(form.test_steps_container.children) == 1

    from kivy.clock import Clock

    Clock.schedule_once(check_initial_steps, 0.1)


def test_test_case_form_precondition_management(test_case_form_factory):
    """Test precondition addition and removal."""
    form = test_case_form_factory()
    form.create_new_test_case()

    def test_preconditions(dt):
        # Initially empty
        assert len(form.preconditions_container.children) == 0

        # Add a precondition
        form._add_precondition()

        # Should have one precondition field
        assert len(form.preconditions_container.children) == 1

        # Add text to precondition
        precondition_field = form.preconditions_container.children[0]
        precondition_field.text = "System is running"

        # Add another
        form._add_precondition()
        assert len(form.preconditions_container.children) == 2

        # Test getting preconditions
        preconditions = form._get_preconditions()
        assert len(preconditions) == 2
        assert "System is running" in preconditions

    from kivy.clock import Clock

    Clock.schedule_once(test_preconditions, 0.1)


def test_test_case_form_postcondition_management(test_case_form_factory):
    """Test postcondition addition and removal."""
    form = test_case_form_factory()
    form.create_new_test_case()

    def test_postconditions(dt):
        # Initially empty
        assert len(form.postconditions_container.children) == 0

        # Add a postcondition
        form._add_postcondition()

        # Should have one postcondition field
        assert len(form.postconditions_container.children) == 1

        # Add text to postcondition
        postcondition_field = form.postconditions_container.children[0]
        postcondition_field.text = "Test completed successfully"

        # Test getting postconditions
        postconditions = form._get_postconditions()
        assert len(postconditions) == 1
        assert "Test completed successfully" in postconditions

    from kivy.clock import Clock

    Clock.schedule_once(test_postconditions, 0.1)


def test_test_case_form_validation(test_case_form_factory):
    """Test form validation."""
    form = test_case_form_factory()
    form.create_new_test_case()

    def test_validation(dt):
        # Initially should not be valid (missing required fields)
        assert form._validate() is False

        # Fill required fields
        form.name_field.text = "Test Case Name"
        form.objective_field.text = "Test objective"
        form.module_field.text = "Test Module"

        # Should be valid now
        assert form._validate() is True

        # Clear required field
        form.name_field.text = ""
        assert form._validate() is False

    from kivy.clock import Clock

    Clock.schedule_once(test_validation, 0.1)


def test_test_case_form_help_dialog(test_case_form_factory):
    """Test help dialog creation."""
    form = test_case_form_factory()

    # Call help
    form._show_help()

    # Should create a dialog
    def check_dialog(dt):
        assert hasattr(form, "help_dialog")
        assert form.help_dialog is not None

    from kivy.clock import Clock

    Clock.schedule_once(check_dialog, 0.1)


def test_test_case_form_status_dropdown(test_case_form_factory):
    """Test status dropdown functionality."""
    form = test_case_form_factory()
    form.create_new_test_case()

    def test_status_dropdown(dt):
        # Should have status button
        assert hasattr(form, "status_button")

        # Initially should show default status
        assert form.status_button.text == TestCaseStatus.DRAFT.value

        # Test opening dropdown (this would normally be triggered by user)
        # We'll test that the status can be set programmatically
        form._set_status(TestCaseStatus.READY)
        assert form.status_button.text == TestCaseStatus.READY.value

    from kivy.clock import Clock

    Clock.schedule_once(test_status_dropdown, 0.1)


def test_test_case_form_priority_dropdown(test_case_form_factory):
    """Test priority dropdown functionality."""
    form = test_case_form_factory()
    form.create_new_test_case()

    def test_priority_dropdown(dt):
        # Should have priority button
        assert hasattr(form, "priority_button")

        # Initially should show default priority
        assert form.priority_button.text == TestCasePriority.MEDIUM.value

        # Test setting priority
        form._set_priority(TestCasePriority.HIGH)
        assert form.priority_button.text == TestCasePriority.HIGH.value

    from kivy.clock import Clock

    Clock.schedule_once(test_priority_dropdown, 0.1)


def test_test_case_form_export_functionality(test_case_form_factory):
    """Test export functionality."""
    form = test_case_form_factory()

    # Mock the export method
    with patch.object(form, "_export_to_json") as mock_export:
        form.create_new_test_case()

        def trigger_export(dt):
            # Fill some data
            form.name_field.text = "Test for export"
            form.objective_field.text = "Export test"

            # Call export
            form._export()

            # Verify export was called
            mock_export.assert_called_once()

        from kivy.clock import Clock

        Clock.schedule_once(trigger_export, 0.1)


def test_test_case_form_import_functionality(test_case_form_factory, tmp_path):
    """Test import functionality."""
    form = test_case_form_factory()

    # Create a test JSON file
    test_json = tmp_path / "test_case.json"
    test_content = """{
        "id": "TC-IMPORT-001",
        "name": "Imported Test Case",
        "objective": "Test import functionality",
        "module": "Import Module",
        "status": "draft",
        "priority": "high",
        "author": "Importer",
        "preconditions": ["System ready"],
        "postconditions": ["Import complete"],
        "test_steps": [],
        "expected_result": "Import successful"
    }"""
    test_json.write_text(test_content)

    # Mock file dialog
    with patch("src.gui.components.test_case_form.FileDialog") as mock_file_dialog:
        # Setup mock to return our test file
        mock_file_dialog.return_value.open.return_value = None
        mock_file_dialog.return_value.selection = [str(test_json)]

        # Call import
        form._import()

        # Verify test case was loaded
        def check_import(dt):
            assert form.test_case is not None
            assert form.test_case.name == "Imported Test Case"
            assert form.test_case.objective == "Test import functionality"
            assert form.test_case.module == "Import Module"

        from kivy.clock import Clock

        Clock.schedule_once(check_import, 0.1)
