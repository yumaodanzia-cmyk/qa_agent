"""
Main window for Test Plan & Test Case Manager.
"""

import os
import sys
from pathlib import Path
from typing import Optional

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from kivy.lang import Builder
from kivy.core.window import Window
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.metrics import dp
from kivy.properties import ObjectProperty, StringProperty, NumericProperty
from kivy.clock import Clock

# KivyMD imports
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.navigationdrawer import MDNavigationDrawer
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.list import MDList, OneLineListItem, OneLineIconListItem
from kivymd.uix.dialog import MDDialog
from kivymd.uix.button import MDFlatButton, MDIconButton
from kivymd.uix.label import MDLabel
from kivymd.uix.textfield import MDTextField
from kivymd.icon_definitions import md_icons

# Local imports
from src.core.models import TestPlan, TestCase
from src.core.error_handler import (
    ErrorHandler,
    AppError,
    ErrorCode,
    ErrorSeverity,
    ErrorCategory,
    ErrorContext,
)
from src.gui.screens.test_plan_editor import TestPlanEditorScreen
from src.gui.screens.test_case_editor import TestCaseEditorScreen
from storage import (
    SQLiteDatabase,
    SQLiteTestPlanRepository,
    SQLiteTestCaseRepository,
    GitManager,
)


# Load KV language files (if any)
# Builder.load_file(os.path.join(os.path.dirname(__file__), 'main_window.kv'))


class DashboardScreen(Screen):
    """Dashboard screen showing overview and statistics."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = "dashboard"

    def on_enter(self):
        """Called when screen is entered."""
        # Update dashboard statistics
        if hasattr(self.manager, "app"):
            app = self.manager.app
            if hasattr(app, "update_dashboard"):
                app.update_dashboard()


class TestPlansScreen(Screen):
    """Screen for managing test plans."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = "test_plans"
        self.app = None
        self.current_search_query = ""
        self.current_filters = {
            "status": None,
            "author": None,
            "project_name": None,
        }
        self._setup_ui()

    def _setup_ui(self):
        """Setup the user interface."""
        from kivymd.uix.boxlayout import MDBoxLayout
        from kivymd.uix.toolbar import MDTopAppBar
        from kivymd.uix.list import MDList, OneLineListItem, OneLineIconListItem
        from kivymd.uix.scrollview import ScrollView
        from kivymd.uix.button import MDFloatingActionButton

        # Main layout
        self.layout = MDBoxLayout(orientation="vertical")

        # Toolbar
        toolbar = MDTopAppBar(
            title="Test Plans",
            elevation=4,
            left_action_items=[["arrow-left", lambda x: self._go_back()]],
            right_action_items=[
                ["magnify", lambda x: self._search()],
                ["filter", lambda x: self._filter()],
                ["dots-vertical", lambda x: self._show_menu()],
            ],
        )
        self.layout.add_widget(toolbar)

        # Content area
        content = MDBoxLayout(orientation="vertical", spacing="10dp", padding="10dp")

        # Search bar (optional, could be hidden by default)
        # For now, just add a label
        from kivymd.uix.label import MDLabel

        info_label = MDLabel(
            text="Manage your test plans. Click on a plan to edit, or create a new one.",
            theme_text_color="Secondary",
            size_hint_y=None,
            height="30dp",
        )
        content.add_widget(info_label)

        # Status label for search/filter feedback
        self.status_label = MDLabel(
            text="All test plans",
            theme_text_color="Primary",
            size_hint_y=None,
            height="25dp",
        )
        content.add_widget(self.status_label)

        # Test plans data table
        from src.gui.components.data_table import DataTableComponent
        from kivy.metrics import dp

        # Define columns for test plans
        self.table_columns = [
            {"text": "ID", "type": "string", "width": dp(100)},
            {"text": "Project Name", "type": "string", "width": dp(200)},
            {"text": "Version", "type": "string", "width": dp(100)},
            {"text": "Status", "type": "string", "width": dp(120)},
            {"text": "Author", "type": "string", "width": dp(150)},
            {"text": "Created", "type": "string", "width": dp(150)},
        ]

        # Create data table component
        self.data_table = DataTableComponent(
            columns=self.table_columns,
            rows=[],  # Will be populated in _load_test_plans
            row_height=dp(50),
            allow_selection=True,
            allow_multiple_selection=True,
            show_pagination=True,
            show_search=True,
            show_actions=True,
            on_row_press=self._on_table_row_press,
            on_selection_change=self._on_table_selection_change,
            on_bulk_delete=self._on_bulk_delete_plans,
            on_bulk_update_status=self._on_bulk_update_plan_status,
        )
        content.add_widget(self.data_table)

        # Add content to main layout
        self.layout.add_widget(content)

        # Floating action button for creating new test plan
        fab = MDFloatingActionButton(
            icon="plus",
            pos_hint={"right": 0.9, "bottom": 0.1},
            on_release=lambda x: self._create_new_test_plan(),
        )
        self.layout.add_widget(fab)

        self.add_widget(self.layout)

    def on_enter(self):
        """Called when screen is entered."""
        # Get reference to main app
        from kivy.app import App

        self.app = App.get_running_app()

        # Load test plans
        self._load_test_plans()

    def on_leave(self):
        """Called when leaving the screen."""
        # Clear selection in data table if it exists
        if hasattr(self, "data_table"):
            self.data_table.clear_selection()

    def _load_test_plans(self):
        """Load and display test plans with optional search and filtering."""
        if not self.app or not hasattr(self.app, "test_plan_repo"):
            print("Error: App or test plan repository not available")
            return

        try:
            # Determine which repository method to use
            if self.current_search_query:
                # Use search with current query
                test_plans = self.app.test_plan_repo.search_test_plans(
                    self.current_search_query, limit=50
                )
                status_text = f"Search results for: '{self.current_search_query}'"
            else:
                # Use filtered list
                test_plans = self.app.test_plan_repo.list_test_plans(
                    status=self.current_filters["status"],
                    author=self.current_filters["author"],
                    project_name=self.current_filters["project_name"],
                    limit=50,
                )

                # Build status text based on active filters
                active_filters = []
                if self.current_filters["status"]:
                    active_filters.append(
                        f"Status: {self.current_filters['status'].value}"
                    )
                if self.current_filters["author"]:
                    active_filters.append(f"Author: {self.current_filters['author']}")
                if self.current_filters["project_name"]:
                    active_filters.append(
                        f"Project: {self.current_filters['project_name']}"
                    )

                if active_filters:
                    status_text = f"Filtered by: {', '.join(active_filters)}"
                else:
                    status_text = "All test plans"

            # Update status label if it exists
            if hasattr(self, "status_label"):
                self.status_label.text = status_text

            # Convert test plans to table rows
            table_rows = []
            for plan in test_plans:
                # Format dates if available
                created_date = (
                    plan.created_at.strftime("%Y-%m-%d") if plan.created_at else ""
                )
                updated_date = (
                    plan.updated_at.strftime("%Y-%m-%d") if plan.updated_at else ""
                )

                row = [
                    plan.id,  # Full ID (display will be truncated by column width)
                    plan.project_name,
                    f"v{plan.version}",
                    plan.status.value,
                    plan.author,
                    created_date,
                ]
                table_rows.append(row)

            # Update data table
            if hasattr(self, "data_table"):
                self.data_table.set_data(table_rows)

            # If no test plans, data table will show empty state automatically

        except Exception as e:
            # Log error using error handler if available
            if self.app and hasattr(self.app, "error_handler"):
                from src.core.error_handler import ErrorContext

                context = ErrorContext(
                    operation="load_test_plans",
                    component="TestPlansScreen",
                    details={
                        "current_search_query": self.current_search_query,
                        "filters": self.current_filters,
                    },
                )
                self.app.error_handler.handle_error(e, context=context)
            else:
                print(f"Error loading test plans: {e}")

    def _go_back(self):
        """Go back to dashboard."""
        if self.app and hasattr(self.app, "switch_screen"):
            self.app.switch_screen("dashboard")

    def _search(self):
        """Open search dialog."""
        if not self.app:
            return

        # Create search input field
        self.search_field = MDTextField(
            hint_text="Search test plans...",
            text=self.current_search_query,
            size_hint_x=0.9,
            mode="rectangle",
            font_size="16sp",
        )

        # Create dialog
        self.search_dialog = MDDialog(
            title="Search Test Plans",
            type="custom",
            content_cls=MDBoxLayout(
                orientation="vertical",
                spacing="10dp",
                size_hint_y=None,
                height="100dp",
            ),
            buttons=[
                MDFlatButton(
                    text="CANCEL", on_release=lambda x: self.search_dialog.dismiss()
                ),
                MDFlatButton(text="CLEAR", on_release=lambda x: self._clear_search()),
                MDFlatButton(
                    text="SEARCH", on_release=lambda x: self._perform_search()
                ),
            ],
        )

        # Add search field to dialog content
        self.search_dialog.content_cls.add_widget(self.search_field)

        # Open dialog
        self.search_dialog.open()

    def _clear_search(self):
        """Clear search query and reload."""
        self.current_search_query = ""
        self.search_dialog.dismiss()
        self._load_test_plans()

    def _perform_search(self):
        """Perform search with current query."""
        query = self.search_field.text.strip()
        self.current_search_query = query
        self.search_dialog.dismiss()
        self._load_test_plans()

    # TestPlansScreen filter
    def _filter(self):
        """Open filter dialog."""
        if not self.app:
            return

        # Create filter input fields
        from kivymd.uix.textfield import MDTextField
        from kivymd.uix.boxlayout import MDBoxLayout
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.button import MDFlatButton

        # Status field with hint about valid values
        self.filter_status_field = MDTextField(
            hint_text="Status (draft, in_review, approved, active, completed, archived)",
            text=self.current_filters["status"].value
            if self.current_filters["status"]
            else "",
            size_hint_x=0.9,
            mode="rectangle",
            font_size="14sp",
        )

        # Author field
        self.filter_author_field = MDTextField(
            hint_text="Author (partial match)",
            text=self.current_filters["author"] or "",
            size_hint_x=0.9,
            mode="rectangle",
            font_size="14sp",
        )

        # Project name field
        self.filter_project_field = MDTextField(
            hint_text="Project name (partial match)",
            text=self.current_filters["project_name"] or "",
            size_hint_x=0.9,
            mode="rectangle",
            font_size="14sp",
        )

        # Create dialog
        self.filter_dialog = MDDialog(
            title="Filter Test Plans",
            type="custom",
            content_cls=MDBoxLayout(
                orientation="vertical",
                spacing="15dp",
                size_hint_y=None,
                height="220dp",
                padding="10dp",
            ),
            buttons=[
                MDFlatButton(
                    text="CANCEL", on_release=lambda x: self.filter_dialog.dismiss()
                ),
                MDFlatButton(text="CLEAR", on_release=lambda x: self._clear_filters()),
                MDFlatButton(text="APPLY", on_release=lambda x: self._apply_filters()),
            ],
        )

        # Add fields to dialog content
        self.filter_dialog.content_cls.add_widget(self.filter_status_field)
        self.filter_dialog.content_cls.add_widget(self.filter_author_field)
        self.filter_dialog.content_cls.add_widget(self.filter_project_field)

        # Open dialog
        self.filter_dialog.open()

    def _clear_filters(self):
        """Clear all filters and reload."""
        self.current_filters = {
            "status": None,
            "author": None,
            "project_name": None,
        }
        self.current_search_query = ""
        self.filter_dialog.dismiss()
        self._load_test_plans()

    def _apply_filters(self):
        """Apply filters from dialog fields."""
        # Get values from fields
        status_text = self.filter_status_field.text.strip()
        author_text = self.filter_author_field.text.strip()
        project_text = self.filter_project_field.text.strip()

        # Parse status
        status = None
        if status_text:
            from src.core.models import TestPlanStatus

            try:
                # Map lowercase to enum
                status = TestPlanStatus(status_text.lower())
            except ValueError:
                # If invalid, show error and keep dialog open
                if self.app and hasattr(self.app, "error_handler"):
                    from src.core.error_handler import (
                        AppError,
                        ErrorCode,
                        ErrorSeverity,
                        ErrorCategory,
                    )

                    error = AppError(
                        message=f"Invalid test plan status: {status_text}",
                        code=ErrorCode.VALIDATION_FAILED,
                        severity=ErrorSeverity.WARNING,
                        category=ErrorCategory.VALIDATION,
                        user_message=f"Invalid status value. Valid status values: {[s.value for s in TestPlanStatus]}",
                        recovery_suggestion="Please enter one of the valid status values.",
                    )
                    error_info = self.app.error_handler.handle_error(
                        error, show_to_user=False
                    )
                    # Show dialog directly using the error information
                    dialog = MDDialog(
                        title="Invalid Status",
                        text=error_info["message"],
                        buttons=[
                            MDFlatButton(
                                text="OK", on_release=lambda x: dialog.dismiss()
                            )
                        ],
                    )
                    dialog.open()
                return

        # Update filters
        self.current_filters = {
            "status": status,
            "author": author_text if author_text else None,
            "project_name": project_text if project_text else None,
        }
        self.current_search_query = ""

        # Close dialog and reload
        self.filter_dialog.dismiss()
        self._load_test_plans()

    def _show_menu(self):
        """Show options menu."""
        if self.app and hasattr(self.app, "error_handler"):
            from src.core.error_handler import (
                AppError,
                ErrorCode,
                ErrorSeverity,
                ErrorCategory,
            )

            error = AppError(
                message="Menu functionality not implemented yet",
                code=ErrorCode.OPERATION_FAILED,
                severity=ErrorSeverity.INFO,
                category=ErrorCategory.UNKNOWN,
                user_message="Menu functionality not implemented yet",
                recovery_suggestion="This feature is planned for a future release.",
            )
            error_info = self.app.error_handler.handle_error(error, show_to_user=False)
            # Show dialog directly using the error information
            dialog = MDDialog(
                title="Menu",
                text=error_info["message"],
                buttons=[
                    MDFlatButton(text="OK", on_release=lambda x: dialog.dismiss())
                ],
            )
            dialog.open()

    def _create_new_test_plan(self):
        """Create a new test plan."""
        if self.app and hasattr(self.app, "open_test_plan_editor"):
            self.app.open_test_plan_editor()

    def _edit_test_plan(self, plan_id: str):
        """Edit an existing test plan."""
        if self.app and hasattr(self.app, "open_test_plan_editor"):
            self.app.open_test_plan_editor(plan_id)

    def _on_table_row_press(self, row_data, row_index):
        """Handle table row press event."""
        # Extract plan ID from row data (first column)
        if row_data and len(row_data) > 0:
            plan_id = row_data[0]  # Full ID
            self._edit_test_plan(plan_id)

    def _on_table_selection_change(self, selected_rows, selected_indices):
        """Handle table selection change event."""
        # Store selection for batch operations
        self.selected_plan_rows = selected_rows
        self.selected_plan_indices = selected_indices
        print(f"Selected {len(selected_rows)} test plan(s)")

    def _on_bulk_delete_plans(self, selected_rows, selected_indices):
        """Handle bulk delete of selected test plans."""
        if not self.app or not hasattr(self.app, "test_plan_repo"):
            return

        # Extract plan IDs from selected rows (first column)
        plan_ids = []
        for row in selected_rows:
            if row and len(row) > 0:
                plan_ids.append(row[0])

        if not plan_ids:
            return

        # Confirm deletion
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.button import MDFlatButton, MDRaisedButton

        def confirm_delete(dialog):
            # Perform bulk delete
            deleted_count = self.app.test_plan_repo.bulk_delete_test_plans(plan_ids)

            # Show result
            from kivymd.uix.snackbar import Snackbar

            if deleted_count > 0:
                Snackbar(
                    text=f"Successfully deleted {deleted_count} test plan(s)"
                ).open()
                # Refresh the table
                self._load_test_plans()
                # Clear selection
                if hasattr(self, "data_table"):
                    self.data_table.clear_selection()
            else:
                Snackbar(text="Failed to delete test plans").open()

            dialog.dismiss()

        dialog = MDDialog(
            title="Confirm Delete",
            text=f"Are you sure you want to delete {len(plan_ids)} test plan(s)? This action cannot be undone.",
            buttons=[
                MDFlatButton(text="CANCEL", on_release=lambda x: dialog.dismiss()),
                MDRaisedButton(
                    text="DELETE", on_release=lambda x: confirm_delete(dialog)
                ),
            ],
        )
        dialog.open()

    def _on_bulk_update_plan_status(
        self, status_value, selected_rows, selected_indices
    ):
        """Handle bulk update of test plan status."""
        if not self.app or not hasattr(self.app, "test_plan_repo"):
            return

        # Extract plan IDs from selected rows (first column)
        plan_ids = []
        for row in selected_rows:
            if row and len(row) > 0:
                plan_ids.append(row[0])

        if not plan_ids:
            return

        # Convert status value to TestPlanStatus enum
        from src.core.models import TestPlanStatus

        try:
            status_enum = TestPlanStatus(status_value)
        except ValueError:
            # Show error
            from kivymd.uix.snackbar import Snackbar

            Snackbar(text=f"Invalid status value: {status_value}").open()
            return

        # Perform bulk update
        updated_count = self.app.test_plan_repo.bulk_update_test_plan_status(
            plan_ids, status_enum
        )

        # Show result
        from kivymd.uix.snackbar import Snackbar

        if updated_count > 0:
            Snackbar(
                text=f"Successfully updated {updated_count} test plan(s) to {status_value}"
            ).open()
            # Refresh the table
            self._load_test_plans()
            # Clear selection
            if hasattr(self, "data_table"):
                self.data_table.clear_selection()
        else:
            Snackbar(text="Failed to update test plan status").open()


class TestCasesScreen(Screen):
    """Screen for managing test cases."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = "test_cases"
        self.app = None
        self.current_search_query = ""
        self.current_filters = {
            "status": None,
            "priority": None,
            "module": None,
            "author": None,
        }
        # Selection storage for batch operations
        self.selected_case_rows = []
        self.selected_case_indices = []
        self._setup_ui()

    def _setup_ui(self):
        """Setup the user interface."""
        from kivymd.uix.boxlayout import MDBoxLayout
        from kivymd.uix.toolbar import MDTopAppBar
        from kivymd.uix.list import MDList, OneLineListItem, OneLineIconListItem
        from kivymd.uix.scrollview import ScrollView
        from kivymd.uix.button import MDFloatingActionButton

        # Main layout
        self.layout = MDBoxLayout(orientation="vertical")

        # Toolbar
        toolbar = MDTopAppBar(
            title="Test Cases",
            elevation=4,
            left_action_items=[["arrow-left", lambda x: self._go_back()]],
            right_action_items=[
                ["magnify", lambda x: self._search()],
                ["filter", lambda x: self._filter()],
                ["dots-vertical", lambda x: self._show_menu()],
            ],
        )
        self.layout.add_widget(toolbar)

        # Content area
        content = MDBoxLayout(orientation="vertical", spacing="10dp", padding="10dp")

        # Search bar (optional, could be hidden by default)
        # For now, just add a label
        from kivymd.uix.label import MDLabel

        info_label = MDLabel(
            text="Manage your test cases. Click on a test case to edit, or create a new one.",
            theme_text_color="Secondary",
            size_hint_y=None,
            height="30dp",
        )
        content.add_widget(info_label)

        # Status label for search/filter feedback
        self.status_label = MDLabel(
            text="All test cases",
            theme_text_color="Primary",
            size_hint_y=None,
            height="25dp",
        )
        content.add_widget(self.status_label)

        # Test cases data table
        from src.gui.components.data_table import DataTableComponent
        from kivy.metrics import dp

        # Define columns for test cases
        self.table_columns = [
            {"text": "ID", "type": "string", "width": dp(100)},
            {"text": "Name", "type": "string", "width": dp(200)},
            {"text": "Status", "type": "string", "width": dp(120)},
            {"text": "Priority", "type": "string", "width": dp(100)},
            {"text": "Module", "type": "string", "width": dp(150)},
            {"text": "Author", "type": "string", "width": dp(150)},
            {"text": "Created", "type": "string", "width": dp(150)},
        ]

        # Create data table component
        self.data_table = DataTableComponent(
            columns=self.table_columns,
            rows=[],  # Will be populated in _load_test_cases
            row_height=dp(50),
            allow_selection=True,
            allow_multiple_selection=True,
            show_pagination=True,
            show_search=True,
            show_actions=True,
            on_row_press=self._on_table_row_press,
            on_selection_change=self._on_table_selection_change,
            on_bulk_delete=self._on_bulk_delete_cases,
            on_bulk_update_status=self._on_bulk_update_case_status,
        )
        content.add_widget(self.data_table)

        # Add content to main layout
        self.layout.add_widget(content)

        # Floating action button for creating new test case
        fab = MDFloatingActionButton(
            icon="plus",
            pos_hint={"right": 0.9, "bottom": 0.1},
            on_release=lambda x: self._create_new_test_case(),
        )
        self.layout.add_widget(fab)

        self.add_widget(self.layout)

    def on_enter(self):
        """Called when screen is entered."""
        # Get reference to main app
        from kivy.app import App

        self.app = App.get_running_app()

        # Load test cases
        self._load_test_cases()

    def on_leave(self):
        """Called when leaving the screen."""
        # Clear table selection to avoid duplicates
        if hasattr(self, "data_table"):
            self.data_table.clear_selection()

    def _load_test_cases(self):
        """Load and display test cases with optional search and filtering."""
        if not self.app or not hasattr(self.app, "test_case_repo"):
            print("Error: App or test case repository not available")
            return

        try:
            # Determine which repository method to use
            if self.current_search_query:
                # Use search with current query
                test_cases = self.app.test_case_repo.search_test_cases(
                    self.current_search_query, limit=50
                )
                status_text = f"Search results for: '{self.current_search_query}'"
            else:
                # Use filtered list
                test_cases = self.app.test_case_repo.list_test_cases(
                    status=self.current_filters["status"],
                    priority=self.current_filters["priority"],
                    module=self.current_filters["module"],
                    author=self.current_filters["author"],
                    limit=50,
                )

                # Build status text based on active filters
                active_filters = []
                if self.current_filters["status"]:
                    active_filters.append(
                        f"Status: {self.current_filters['status'].value}"
                    )
                if self.current_filters["priority"]:
                    active_filters.append(
                        f"Priority: {self.current_filters['priority'].value}"
                    )
                if self.current_filters["module"]:
                    active_filters.append(f"Module: {self.current_filters['module']}")
                if self.current_filters["author"]:
                    active_filters.append(f"Author: {self.current_filters['author']}")

                if active_filters:
                    status_text = f"Filtered by: {', '.join(active_filters)}"
                else:
                    status_text = "All test cases"

            # Update status label if it exists
            if hasattr(self, "status_label"):
                self.status_label.text = status_text

            # Convert test cases to table rows
            table_rows = []
            for case in test_cases:
                # Format dates if available
                created_date = (
                    case.created_at.strftime("%Y-%m-%d") if case.created_at else ""
                )

                row = [
                    case.id,
                    case.name,
                    case.status.value,
                    case.priority.value,
                    case.module,
                    case.author,
                    created_date,
                ]
                table_rows.append(row)

            # Update data table
            if hasattr(self, "data_table"):
                self.data_table.set_data(table_rows)

            # If no test cases, data table will show empty state automatically

        except Exception as e:
            # Log error using error handler if available
            if self.app and hasattr(self.app, "error_handler"):
                from src.core.error_handler import ErrorContext

                context = ErrorContext(
                    operation="load_test_cases",
                    component="TestCasesScreen",
                    details={
                        "current_search_query": self.current_search_query,
                        "filters": self.current_filters,
                    },
                )
                self.app.error_handler.handle_error(e, context=context)
            else:
                print(f"Error loading test cases: {e}")

    def _on_table_row_press(self, row_data, row_index):
        """Handle table row press event."""
        # Extract case ID from row data (first column)
        if row_data and len(row_data) > 0:
            case_id = row_data[0]  # Full ID
            self._edit_test_case(case_id)

    def _on_table_selection_change(self, selected_rows, selected_indices):
        """Handle table selection change event."""
        # Store selection for batch operations
        self.selected_case_rows = selected_rows
        self.selected_case_indices = selected_indices
        print(f"Selected {len(selected_rows)} test case(s)")

    def _on_bulk_delete_cases(self, selected_rows, selected_indices):
        """Handle bulk delete of selected test cases."""
        if not self.app or not hasattr(self.app, "test_case_repo"):
            return

        # Extract case IDs from selected rows (first column)
        case_ids = []
        for row in selected_rows:
            if row and len(row) > 0:
                case_ids.append(row[0])

        if not case_ids:
            return

        # Confirm deletion
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.button import MDFlatButton, MDRaisedButton

        def confirm_delete(dialog):
            # Perform bulk delete
            deleted_count = self.app.test_case_repo.bulk_delete_test_cases(case_ids)

            # Show result
            from kivymd.uix.snackbar import Snackbar

            if deleted_count > 0:
                Snackbar(
                    text=f"Successfully deleted {deleted_count} test case(s)"
                ).open()
                # Refresh the table
                self._load_test_cases()
                # Clear selection
                if hasattr(self, "data_table"):
                    self.data_table.clear_selection()
            else:
                Snackbar(text="Failed to delete test cases").open()

            dialog.dismiss()

        dialog = MDDialog(
            title="Confirm Delete",
            text=f"Are you sure you want to delete {len(case_ids)} test case(s)? This action cannot be undone.",
            buttons=[
                MDFlatButton(text="CANCEL", on_release=lambda x: dialog.dismiss()),
                MDRaisedButton(
                    text="DELETE", on_release=lambda x: confirm_delete(dialog)
                ),
            ],
        )
        dialog.open()

    def _on_bulk_update_case_status(
        self, status_value, selected_rows, selected_indices
    ):
        """Handle bulk update of test case status."""
        if not self.app or not hasattr(self.app, "test_case_repo"):
            return

        # Extract case IDs from selected rows (first column)
        case_ids = []
        for row in selected_rows:
            if row and len(row) > 0:
                case_ids.append(row[0])

        if not case_ids:
            return

        # Convert status value to TestCaseStatus enum
        from src.core.models import TestCaseStatus

        try:
            status_enum = TestCaseStatus(status_value)
        except ValueError:
            # Show error
            from kivymd.uix.snackbar import Snackbar

            Snackbar(text=f"Invalid status value: {status_value}").open()
            return

        # Perform bulk update
        updated_count = self.app.test_case_repo.bulk_update_test_case_status(
            case_ids, status_enum
        )

        # Show result
        from kivymd.uix.snackbar import Snackbar

        if updated_count > 0:
            Snackbar(
                text=f"Successfully updated {updated_count} test case(s) to {status_value}"
            ).open()
            # Refresh the table
            self._load_test_cases()
            # Clear selection
            if hasattr(self, "data_table"):
                self.data_table.clear_selection()
        else:
            Snackbar(text="Failed to update test case status").open()

    def _go_back(self):
        """Go back to dashboard."""
        if self.app and hasattr(self.app, "switch_screen"):
            self.app.switch_screen("dashboard")

    def _search(self):
        """Open search dialog."""
        if not self.app:
            return

        # Create search input field
        self.search_field = MDTextField(
            hint_text="Search test cases...",
            text=self.current_search_query,
            size_hint_x=0.9,
            mode="rectangle",
            font_size="16sp",
        )

        # Create dialog
        self.search_dialog = MDDialog(
            title="Search Test Cases",
            type="custom",
            content_cls=MDBoxLayout(
                orientation="vertical",
                spacing="10dp",
                size_hint_y=None,
                height="100dp",
            ),
            buttons=[
                MDFlatButton(
                    text="CANCEL", on_release=lambda x: self.search_dialog.dismiss()
                ),
                MDFlatButton(text="CLEAR", on_release=lambda x: self._clear_search()),
                MDFlatButton(
                    text="SEARCH", on_release=lambda x: self._perform_search()
                ),
            ],
        )

        # Add search field to dialog content
        self.search_dialog.content_cls.add_widget(self.search_field)

        # Open dialog
        self.search_dialog.open()

    def _clear_search(self):
        """Clear search query and reload."""
        self.current_search_query = ""
        self.search_dialog.dismiss()
        self._load_test_cases()

    def _perform_search(self):
        """Perform search with current query."""
        query = self.search_field.text.strip()
        self.current_search_query = query
        self.search_dialog.dismiss()
        self._load_test_cases()

    def _filter(self):
        """Open filter dialog."""
        if not self.app:
            return

        # Create filter input fields
        from kivymd.uix.textfield import MDTextField
        from kivymd.uix.boxlayout import MDBoxLayout
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.button import MDFlatButton

        # Status field with hint about valid values
        self.filter_status_field = MDTextField(
            hint_text="Status (draft, ready, in_progress, passed, failed, blocked, skipped)",
            text=self.current_filters["status"].value
            if self.current_filters["status"]
            else "",
            size_hint_x=0.9,
            mode="rectangle",
            font_size="14sp",
        )

        # Priority field
        self.filter_priority_field = MDTextField(
            hint_text="Priority (critical, high, medium, low)",
            text=self.current_filters["priority"].value
            if self.current_filters["priority"]
            else "",
            size_hint_x=0.9,
            mode="rectangle",
            font_size="14sp",
        )

        # Module field
        self.filter_module_field = MDTextField(
            hint_text="Module (partial match)",
            text=self.current_filters["module"] or "",
            size_hint_x=0.9,
            mode="rectangle",
            font_size="14sp",
        )

        # Author field
        self.filter_author_field = MDTextField(
            hint_text="Author (partial match)",
            text=self.current_filters["author"] or "",
            size_hint_x=0.9,
            mode="rectangle",
            font_size="14sp",
        )

        # Create dialog
        self.filter_dialog = MDDialog(
            title="Filter Test Cases",
            type="custom",
            content_cls=MDBoxLayout(
                orientation="vertical",
                spacing="15dp",
                size_hint_y=None,
                height="280dp",
                padding="10dp",
            ),
            buttons=[
                MDFlatButton(
                    text="CANCEL", on_release=lambda x: self.filter_dialog.dismiss()
                ),
                MDFlatButton(text="CLEAR", on_release=lambda x: self._clear_filters()),
                MDFlatButton(text="APPLY", on_release=lambda x: self._apply_filters()),
            ],
        )

        # Add fields to dialog content
        self.filter_dialog.content_cls.add_widget(self.filter_status_field)
        self.filter_dialog.content_cls.add_widget(self.filter_priority_field)
        self.filter_dialog.content_cls.add_widget(self.filter_module_field)
        self.filter_dialog.content_cls.add_widget(self.filter_author_field)

        # Open dialog
        self.filter_dialog.open()

    def _clear_filters(self):
        """Clear all filters and reload."""
        self.current_filters = {
            "status": None,
            "priority": None,
            "module": None,
            "author": None,
        }
        self.current_search_query = ""
        self.filter_dialog.dismiss()
        self._load_test_cases()

    def _apply_filters(self):
        """Apply filters from dialog fields."""
        # Get values from fields
        status_text = self.filter_status_field.text.strip()
        priority_text = self.filter_priority_field.text.strip()
        module_text = self.filter_module_field.text.strip()
        author_text = self.filter_author_field.text.strip()

        # Parse status
        status = None
        if status_text:
            from src.core.models import TestCaseStatus

            try:
                # Map lowercase to enum
                status = TestCaseStatus(status_text.lower())
            except ValueError:
                # If invalid, show error and keep dialog open
                if self.app and hasattr(self.app, "error_handler"):
                    from src.core.error_handler import (
                        AppError,
                        ErrorCode,
                        ErrorSeverity,
                        ErrorCategory,
                    )

                    error = AppError(
                        message=f"Invalid test case status: {status_text}",
                        code=ErrorCode.VALIDATION_FAILED,
                        severity=ErrorSeverity.WARNING,
                        category=ErrorCategory.VALIDATION,
                        user_message=f"Invalid status value. Valid status values: {[s.value for s in TestCaseStatus]}",
                        recovery_suggestion="Please enter one of the valid status values.",
                    )
                    error_info = self.app.error_handler.handle_error(
                        error, show_to_user=False
                    )
                    # Show dialog directly using the error information
                    dialog = MDDialog(
                        title="Invalid Status",
                        text=error_info["message"],
                        buttons=[
                            MDFlatButton(
                                text="OK", on_release=lambda x: dialog.dismiss()
                            )
                        ],
                    )
                    dialog.open()
                return

        # Parse priority
        priority = None
        if priority_text:
            from src.core.models import TestCasePriority

            try:
                priority = TestCasePriority(priority_text.lower())
            except ValueError:
                if self.app and hasattr(self.app, "error_handler"):
                    from src.core.error_handler import (
                        AppError,
                        ErrorCode,
                        ErrorSeverity,
                        ErrorCategory,
                    )

                    error = AppError(
                        message=f"Invalid test case priority: {priority_text}",
                        code=ErrorCode.VALIDATION_FAILED,
                        severity=ErrorSeverity.WARNING,
                        category=ErrorCategory.VALIDATION,
                        user_message=f"Invalid priority value. Valid priority values: {[p.value for p in TestCasePriority]}",
                        recovery_suggestion="Please enter one of the valid priority values.",
                    )
                    error_info = self.app.error_handler.handle_error(
                        error, show_to_user=False
                    )
                    # Show dialog directly using the error information
                    dialog = MDDialog(
                        title="Invalid Priority",
                        text=error_info["message"],
                        buttons=[
                            MDFlatButton(
                                text="OK", on_release=lambda x: dialog.dismiss()
                            )
                        ],
                    )
                    dialog.open()
                return

        # Update filters
        self.current_filters = {
            "status": status,
            "priority": priority,
            "module": module_text if module_text else None,
            "author": author_text if author_text else None,
        }
        self.current_search_query = ""

        # Close dialog and reload
        self.filter_dialog.dismiss()
        self._load_test_cases()

    def _show_menu(self):
        """Show options menu."""
        if self.app and hasattr(self.app, "error_handler"):
            from src.core.error_handler import (
                AppError,
                ErrorCode,
                ErrorSeverity,
                ErrorCategory,
            )

            error = AppError(
                message="Menu functionality not implemented yet",
                code=ErrorCode.OPERATION_FAILED,
                severity=ErrorSeverity.INFO,
                category=ErrorCategory.UNKNOWN,
                user_message="Menu functionality not implemented yet",
                recovery_suggestion="This feature is planned for a future release.",
            )
            error_info = self.app.error_handler.handle_error(error, show_to_user=False)
            # Show dialog directly using the error information
            dialog = MDDialog(
                title="Menu",
                text=error_info["message"],
                buttons=[
                    MDFlatButton(text="OK", on_release=lambda x: dialog.dismiss())
                ],
            )
            dialog.open()

    def _create_new_test_case(self):
        """Create a new test case."""
        if self.app and hasattr(self.app, "open_test_case_editor"):
            self.app.open_test_case_editor()

    def _edit_test_case(self, case_id: str):
        """Edit an existing test case."""
        if self.app and hasattr(self.app, "open_test_case_editor"):
            self.app.open_test_case_editor(case_id)


class ImportExportScreen(Screen):
    """Screen for import/export operations."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = "import_export"
        self.app = None
        self._setup_ui()

    def on_enter(self):
        """Called when screen is entered."""
        from kivy.app import App

        self.app = App.get_running_app()

    def _setup_ui(self):
        """Setup the user interface."""
        from kivymd.uix.boxlayout import MDBoxLayout
        from kivymd.uix.toolbar import MDTopAppBar
        from kivymd.uix.button import MDRaisedButton, MDFlatButton
        from kivymd.uix.label import MDLabel
        from kivymd.uix.card import MDCard

        # Main layout
        self.layout = MDBoxLayout(orientation="vertical")

        # Toolbar
        toolbar = MDTopAppBar(
            title="Import/Export",
            elevation=4,
            left_action_items=[["arrow-left", lambda x: self._go_back()]],
        )
        self.layout.add_widget(toolbar)

        # Content area
        content = MDBoxLayout(orientation="vertical", spacing="20dp", padding="20dp")

        # Import section
        import_card = MDCard(
            orientation="vertical",
            size_hint=(1, None),
            height="200dp",
            padding="20dp",
            spacing="10dp",
        )

        import_title = MDLabel(
            text="Import Test Cases",
            theme_text_color="Primary",
            font_style="H6",
            size_hint_y=None,
            height="30dp",
        )
        import_card.add_widget(import_title)

        import_desc = MDLabel(
            text="Import test cases from CSV or Excel files.",
            theme_text_color="Secondary",
            size_hint_y=None,
            height="30dp",
        )
        import_card.add_widget(import_desc)

        import_btn = MDRaisedButton(
            text="Import CSV",
            size_hint=(None, None),
            size=("150dp", "50dp"),
            pos_hint={"center_x": 0.5},
            on_release=lambda x: self._import_csv(),
        )
        import_card.add_widget(import_btn)

        content.add_widget(import_card)

        # Export section
        export_card = MDCard(
            orientation="vertical",
            size_hint=(1, None),
            height="200dp",
            padding="20dp",
            spacing="10dp",
        )

        export_title = MDLabel(
            text="Export Test Cases",
            theme_text_color="Primary",
            font_style="H6",
            size_hint_y=None,
            height="30dp",
        )
        export_card.add_widget(export_title)

        export_desc = MDLabel(
            text="Export test cases to CSV or Excel format.",
            theme_text_color="Secondary",
            size_hint_y=None,
            height="30dp",
        )
        export_card.add_widget(export_desc)

        export_btn = MDRaisedButton(
            text="Export CSV",
            size_hint=(None, None),
            size=("150dp", "50dp"),
            pos_hint={"center_x": 0.5},
            on_release=lambda x: self._export_csv(),
        )
        export_card.add_widget(export_btn)

        content.add_widget(export_card)

        # Add content to main layout
        self.layout.add_widget(content)

        self.add_widget(self.layout)

    def _go_back(self):
        """Go back to dashboard."""
        if self.app and hasattr(self.app, "switch_screen"):
            self.app.switch_screen("dashboard")

    def _import_csv(self):
        """Import test cases from CSV file."""
        if not self.app or not hasattr(self.app, "test_case_repo"):
            return

        # Show file chooser dialog
        self._show_import_file_chooser()

    def _export_csv(self):
        """Export test cases to CSV file."""
        if not self.app or not hasattr(self.app, "test_case_repo"):
            return

        # Show file chooser dialog for export
        self._show_export_file_chooser()

    def _show_import_file_chooser(self):
        """Show file chooser dialog for import."""
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.boxlayout import MDBoxLayout
        from kivymd.uix.button import MDFlatButton, MDRaisedButton
        from kivy.uix.filechooser import FileChooserListView
        from kivy.uix.boxlayout import BoxLayout as KivyBoxLayout

        # Create file chooser
        file_chooser = FileChooserListView(
            filters=["*.csv", "*.xlsx", "*.xls"],
            path=os.path.expanduser("~"),
            size_hint=(1, 1),
        )

        # Create dialog content
        content = KivyBoxLayout(orientation="vertical", size_hint=(1, 1))
        content.add_widget(file_chooser)

        def import_selected(dialog):
            if file_chooser.selection:
                selected_file = file_chooser.selection[0]
                dialog.dismiss()
                # Perform import on main thread
                from kivy.clock import Clock

                Clock.schedule_once(lambda dt: self._perform_import(selected_file), 0)

        # Create dialog
        dialog = MDDialog(
            title="Select CSV or Excel File to Import",
            type="custom",
            content_cls=content,
            size_hint=(0.9, 0.8),
            buttons=[
                MDFlatButton(text="CANCEL", on_release=lambda x: dialog.dismiss()),
                MDRaisedButton(
                    text="IMPORT", on_release=lambda x: import_selected(dialog)
                ),
            ],
        )

        self._import_dialog = dialog
        dialog.open()

    def _show_export_file_chooser(self):
        """Show file chooser dialog for export."""
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.boxlayout import MDBoxLayout
        from kivymd.uix.button import MDFlatButton, MDRaisedButton
        from kivy.uix.filechooser import FileChooserListView
        from kivy.uix.boxlayout import BoxLayout as KivyBoxLayout
        from kivy.uix.textinput import TextInput

        # Create layout for file chooser and filename input
        content = KivyBoxLayout(orientation="vertical", size_hint=(1, 1), spacing=10)

        # Filename input
        filename_layout = KivyBoxLayout(
            orientation="horizontal", size_hint_y=None, height=dp(40)
        )
        filename_label = TextInput(
            text="test_cases_export.csv",
            multiline=False,
            size_hint=(0.7, 1),
        )
        filename_layout.add_widget(filename_label)
        content.add_widget(filename_layout)

        # File chooser for directory selection
        file_chooser = FileChooserListView(
            path=os.path.expanduser("~"),
            dirselect=True,  # Allow directory selection
            size_hint=(1, 0.9),
        )
        content.add_widget(file_chooser)

        def export_selected(dialog):
            if file_chooser.path:
                # Build full file path
                filename = filename_label.text.strip()
                if not filename:
                    filename = "test_cases_export.csv"

                # Ensure .csv extension
                if not filename.lower().endswith(".csv"):
                    filename += ".csv"

                export_path = os.path.join(file_chooser.path, filename)
                dialog.dismiss()
                # Perform export on main thread
                from kivy.clock import Clock

                Clock.schedule_once(lambda dt: self._perform_export(export_path), 0)

        # Create dialog
        dialog = MDDialog(
            title="Select Export Location and Filename",
            type="custom",
            content_cls=content,
            size_hint=(0.9, 0.8),
            buttons=[
                MDFlatButton(text="CANCEL", on_release=lambda x: dialog.dismiss()),
                MDRaisedButton(
                    text="EXPORT", on_release=lambda x: export_selected(dialog)
                ),
            ],
        )

        self._export_dialog = dialog
        dialog.open()

    def _perform_import(self, file_path: str):
        """Perform actual import of test cases from file."""
        if not self.app or not hasattr(self.app, "test_case_repo"):
            return

        from src.storage.csv_importer import CSVImportExport
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.button import MDFlatButton
        from kivymd.uix.snackbar import Snackbar

        try:
            # Determine file type and import accordingly
            file_ext = os.path.splitext(file_path)[1].lower()

            if file_ext == ".csv":
                test_cases, errors = CSVImportExport.import_test_cases_from_csv(
                    file_path
                )
            elif file_ext in [".xlsx", ".xls"]:
                test_cases, errors = CSVImportExport.import_test_cases_from_excel(
                    file_path
                )
            else:
                # Unsupported format
                dialog = MDDialog(
                    title="Import Error",
                    text=f"Unsupported file format: {file_ext}. Please use CSV or Excel files.",
                    buttons=[
                        MDFlatButton(text="OK", on_release=lambda x: dialog.dismiss())
                    ],
                )
                dialog.open()
                return

            # Show errors if any
            if errors:
                error_text = "Import completed with errors:\n" + "\n".join(
                    errors[:5]
                )  # Show first 5 errors
                if len(errors) > 5:
                    error_text += f"\n... and {len(errors) - 5} more errors"

                dialog = MDDialog(
                    title="Import Warnings",
                    text=error_text,
                    buttons=[
                        MDFlatButton(text="OK", on_release=lambda x: dialog.dismiss())
                    ],
                )
                dialog.open()

            # Import test cases to repository
            imported_count = 0
            for test_case in test_cases:
                try:
                    # Check if test case already exists
                    existing = self.app.test_case_repo.get_test_case(test_case.id)
                    if existing:
                        # Update existing
                        self.app.test_case_repo.update_test_case(test_case)
                    else:
                        # Create new
                        self.app.test_case_repo.create_test_case(test_case)

                    imported_count += 1
                except Exception as e:
                    logger.error(f"Failed to import test case {test_case.id}: {e}")
                    # Continue with next test case

            # Show result
            if imported_count > 0:
                Snackbar(
                    text=f"Successfully imported {imported_count} test case(s)"
                ).open()
            else:
                Snackbar(text="No test cases were imported").open()

        except Exception as e:
            logger.error(f"Import failed: {e}")
            dialog = MDDialog(
                title="Import Failed",
                text=f"Failed to import test cases: {str(e)}",
                buttons=[
                    MDFlatButton(text="OK", on_release=lambda x: dialog.dismiss())
                ],
            )
            dialog.open()

    def _perform_export(self, file_path: str):
        """Perform actual export of test cases to CSV file."""
        if not self.app or not hasattr(self.app, "test_case_repo"):
            return

        from src.storage.csv_importer import CSVImportExport
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.button import MDFlatButton
        from kivymd.uix.snackbar import Snackbar

        try:
            # Get all test cases
            test_cases = self.app.test_case_repo.list_test_cases(
                limit=1000
            )  # Limit to avoid memory issues

            if not test_cases:
                dialog = MDDialog(
                    title="Export Error",
                    text="No test cases found to export.",
                    buttons=[
                        MDFlatButton(text="OK", on_release=lambda x: dialog.dismiss())
                    ],
                )
                dialog.open()
                return

            # Export to CSV
            success = CSVImportExport.export_test_cases_to_csv(test_cases, file_path)

            if success:
                Snackbar(
                    text=f"Exported {len(test_cases)} test case(s) to {os.path.basename(file_path)}"
                ).open()
            else:
                dialog = MDDialog(
                    title="Export Failed",
                    text="Failed to export test cases to CSV file.",
                    buttons=[
                        MDFlatButton(text="OK", on_release=lambda x: dialog.dismiss())
                    ],
                )
                dialog.open()

        except Exception as e:
            logger.error(f"Export failed: {e}")
            dialog = MDDialog(
                title="Export Failed",
                text=f"Failed to export test cases: {str(e)}",
                buttons=[
                    MDFlatButton(text="OK", on_release=lambda x: dialog.dismiss())
                ],
            )
            dialog.open()

    def _create_template(self):
        """Create CSV template file."""
        from src.storage.csv_importer import CSVImportExport
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.button import MDFlatButton
        from kivymd.uix.snackbar import Snackbar

        # Show file chooser for template location
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.boxlayout import MDBoxLayout
        from kivymd.uix.button import MDFlatButton, MDRaisedButton
        from kivy.uix.filechooser import FileChooserListView
        from kivy.uix.boxlayout import BoxLayout as KivyBoxLayout
        from kivy.uix.textinput import TextInput

        # Create layout for file chooser and filename input
        content = KivyBoxLayout(orientation="vertical", size_hint=(1, 1), spacing=10)

        # Filename input
        filename_layout = KivyBoxLayout(
            orientation="horizontal", size_hint_y=None, height=dp(40)
        )
        filename_label = TextInput(
            text="test_case_template.csv",
            multiline=False,
            size_hint=(0.7, 1),
        )
        filename_layout.add_widget(filename_label)
        content.add_widget(filename_layout)

        # File chooser for directory selection
        file_chooser = FileChooserListView(
            path=os.path.expanduser("~"),
            dirselect=True,  # Allow directory selection
            size_hint=(1, 0.9),
        )
        content.add_widget(file_chooser)

        def create_template(dialog):
            if file_chooser.path:
                # Build full file path
                filename = filename_label.text.strip()
                if not filename:
                    filename = "test_case_template.csv"

                # Ensure .csv extension
                if not filename.lower().endswith(".csv"):
                    filename += ".csv"

                template_path = os.path.join(file_chooser.path, filename)
                dialog.dismiss()

                # Create template
                try:
                    success = CSVImportExport.create_csv_template(template_path)
                    if success:
                        Snackbar(
                            text=f"Template created at {os.path.basename(template_path)}"
                        ).open()
                    else:
                        dialog = MDDialog(
                            title="Template Creation Failed",
                            text="Failed to create CSV template.",
                            buttons=[
                                MDFlatButton(
                                    text="OK", on_release=lambda x: dialog.dismiss()
                                )
                            ],
                        )
                        dialog.open()
                except Exception as e:
                    logger.error(f"Template creation failed: {e}")
                    dialog = MDDialog(
                        title="Template Creation Failed",
                        text=f"Failed to create template: {str(e)}",
                        buttons=[
                            MDFlatButton(
                                text="OK", on_release=lambda x: dialog.dismiss()
                            )
                        ],
                    )
                    dialog.open()

        # Create dialog
        dialog = MDDialog(
            title="Select Template Location and Filename",
            type="custom",
            content_cls=content,
            size_hint=(0.9, 0.8),
            buttons=[
                MDFlatButton(text="CANCEL", on_release=lambda x: dialog.dismiss()),
                MDRaisedButton(
                    text="CREATE TEMPLATE", on_release=lambda x: create_template(dialog)
                ),
            ],
        )

        dialog.open()


class SettingsScreen(Screen):
    """Screen for application settings."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = "settings"

        # Create main layout
        layout = MDBoxLayout(orientation="vertical", padding=20, spacing=20)

        # Title
        title = MDLabel(
            text="Settings",
            font_style="H4",
            halign="center",
            size_hint_y=None,
            height=dp(50),
        )
        layout.add_widget(title)

        # Theme selection
        theme_label = MDLabel(
            text="Theme",
            font_style="H6",
            size_hint_y=None,
            height=dp(40),
        )
        layout.add_widget(theme_label)

        # Dropdown button for theme choice (more compatible than MDSegmentedButton)
        self.theme_button = MDRaisedButton(
            text="Light",
            pos_hint={"center_x": 0.5},
            size_hint=(None, None),
            size=(dp(200), dp(48)),
        )

        # Set initial text based on current theme
        app = MDApp.get_running_app()
        self.theme_button.text = app.theme_cls.theme_style

        # Create theme dropdown menu
        self.theme_menu = MDDropdownMenu(
            caller=self.theme_button,
            items=[
                {
                    "text": "Light",
                    "viewclass": "OneLineListItem",
                    "on_release": lambda x=None: self._select_theme("Light"),
                },
                {
                    "text": "Dark",
                    "viewclass": "OneLineListItem",
                    "on_release": lambda x=None: self._select_theme("Dark"),
                },
            ],
            position="auto",
            width_mult=4,
        )
        self.theme_button.bind(on_release=self._open_theme_menu)
        layout.add_widget(self.theme_button)

        # Primary color palette selection (optional)
        palette_label = MDLabel(
            text="Primary Color",
            font_style="H6",
            size_hint_y=None,
            height=dp(40),
        )
        layout.add_widget(palette_label)

        # Simple dropdown for color selection
        self.palette_spinner = MDDropdownMenu(
            caller=palette_label,
            items=[
                {"text": "Blue", "viewclass": "OneLineListItem"},
                {"text": "Green", "viewclass": "OneLineListItem"},
                {"text": "Red", "viewclass": "OneLineListItem"},
                {"text": "Purple", "viewclass": "OneLineListItem"},
                {"text": "Orange", "viewclass": "OneLineListItem"},
                {"text": "Teal", "viewclass": "OneLineListItem"},
            ],
            position="auto",
            width_mult=4,
        )
        # Set current palette
        self.palette_label = palette_label  # Keep reference

        # Save button
        save_btn = MDRaisedButton(
            text="Save Settings",
            pos_hint={"center_x": 0.5},
            size_hint=(None, None),
            size=(dp(200), dp(48)),
        )
        save_btn.bind(on_release=self._save_settings)
        layout.add_widget(save_btn)

        # Add spacer
        layout.add_widget(Widget(size_hint_y=None, height=dp(20)))

        # Add layout to screen
        self.add_widget(layout)

    def _open_theme_menu(self, instance):
        """Open theme selection dropdown menu."""
        self.theme_menu.open()

    def _select_theme(self, theme_style):
        """Select theme from dropdown menu."""
        self.theme_button.text = theme_style
        self.theme_menu.dismiss()

    def _save_settings(self, instance):
        """Save theme settings and apply them."""
        app = MDApp.get_running_app()

        # Get selected theme from dropdown button
        theme_style = self.theme_button.text

        # Apply theme
        app.theme_cls.theme_style = theme_style

        # Get selected palette (simplified - using default Blue for now)
        # In future, implement palette selection
        app.theme_cls.primary_palette = "Blue"

        # Save settings
        app.save_settings()

        # Show confirmation
        from kivymd.uix.dialog import MDDialog

        dialog = MDDialog(
            title="Settings Saved",
            text="Theme settings have been saved.",
            buttons=[MDFlatButton(text="OK", on_release=lambda x: dialog.dismiss())],
        )
        dialog.open()


class TestToolApp(MDApp):
    """Main application class."""

    # Properties
    current_screen = StringProperty("dashboard")
    test_plan_count = NumericProperty(0)
    test_case_count = NumericProperty(0)

    # UI components
    screen_manager = ObjectProperty(None)
    navigation_drawer = ObjectProperty(None)

    # Data repositories
    db: Optional[SQLiteDatabase] = None
    test_plan_repo: Optional[SQLiteTestPlanRepository] = None
    test_case_repo: Optional[SQLiteTestCaseRepository] = None
    git_manager: Optional[GitManager] = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.title = "Test Plan & Test Case Manager"
        if os.path.exists("resources/icon.png"):
            self.icon = "resources/icon.png"
        self.theme_cls.primary_palette = "Blue"
        self.theme_cls.theme_style = "Light"

        # Settings
        self.settings_file = "data/settings.json"
        self.load_settings()

        # Initialize error handler with log file
        log_file = "data/test_tool.log"
        self.error_handler = ErrorHandler(log_file=log_file)

        # Initialize data
        self._init_data()

    def _init_data(self):
        """Initialize data repositories."""
        try:
            # Initialize database
            self.db = SQLiteDatabase("data/test_tool.db")

            # Create data directory if not exists
            os.makedirs("data", exist_ok=True)

            # Initialize repositories
            self.test_plan_repo = SQLiteTestPlanRepository(self.db)
            self.test_case_repo = SQLiteTestCaseRepository(self.db)

            # Initialize repositories
            if not self.test_plan_repo.initialize():
                print("Warning: Failed to initialize test plan repository")

            if not self.test_case_repo.initialize():
                print("Warning: Failed to initialize test case repository")

            # Initialize Git manager
            self.git_manager = GitManager("data", auto_init=True)

            print("Data repositories initialized successfully")

        except Exception as e:
            # Log error using error handler
            self.error_handler.handle_error(e)
            print(f"Error initializing data: {e}")
            # Create stub repositories for UI development
            self.db = None
            self.test_plan_repo = None
            self.test_case_repo = None
            self.git_manager = None

    def load_settings(self):
        """Load application settings from file."""
        try:
            if os.path.exists(self.settings_file):
                with open(self.settings_file, "r", encoding="utf-8") as f:
                    import json

                    settings = json.load(f)
                    theme_style = settings.get("theme_style", "Light")
                    if theme_style in ["Light", "Dark"]:
                        self.theme_cls.theme_style = theme_style
                    primary_palette = settings.get("primary_palette", "Blue")
                    if primary_palette:
                        self.theme_cls.primary_palette = primary_palette
        except Exception as e:
            print(f"Error loading settings: {e}")

    def save_settings(self):
        """Save application settings to file."""
        try:
            import json

            settings = {
                "theme_style": self.theme_cls.theme_style,
                "primary_palette": self.theme_cls.primary_palette,
            }
            os.makedirs(os.path.dirname(self.settings_file), exist_ok=True)
            with open(self.settings_file, "w", encoding="utf-8") as f:
                json.dump(settings, f, indent=2)
        except Exception as e:
            print(f"Error saving settings: {e}")

    def build(self):
        """Build the application UI."""
        # Set window size (optional)
        Window.size = (1200, 800)
        Window.minimum_width = 800
        Window.minimum_height = 600

        # Create screen manager
        self.screen_manager = ScreenManager()

        # Add screens
        self.screen_manager.add_widget(DashboardScreen())
        self.screen_manager.add_widget(TestPlansScreen())
        self.screen_manager.add_widget(TestCasesScreen())
        self.screen_manager.add_widget(ImportExportScreen())
        self.screen_manager.add_widget(SettingsScreen())
        self.screen_manager.add_widget(TestPlanEditorScreen())
        self.screen_manager.add_widget(TestCaseEditorScreen())

        # Create main layout
        main_layout = MDBoxLayout(orientation="vertical")

        # Create toolbar
        toolbar = MDTopAppBar(
            title="Test Plan & Test Case Manager",
            left_action_items=[["menu", lambda x: self.toggle_navigation_drawer()]],
            right_action_items=[
                ["home", lambda x: self.switch_screen("dashboard")],
                ["file-document", lambda x: self.switch_screen("test_plans")],
                ["format-list-checks", lambda x: self.switch_screen("test_cases")],
                ["export", lambda x: self.switch_screen("import_export")],
                ["cog", lambda x: self.switch_screen("settings")],
            ],
            elevation=10,
        )

        # Create navigation drawer
        self._create_navigation_drawer()

        # Add toolbar to main layout
        main_layout.add_widget(toolbar)

        # Add screen manager to main layout
        main_layout.add_widget(self.screen_manager)

        # Schedule initial data loading
        Clock.schedule_once(self._post_build_init, 0.5)

        return main_layout

    def _create_navigation_drawer(self):
        """Create navigation drawer."""
        self.navigation_drawer = MDNavigationDrawer(anchor="left", elevation=10)

        # Create drawer content
        drawer_content = MDBoxLayout(
            orientation="vertical", spacing="10dp", padding="10dp"
        )

        # Header
        header = MDBoxLayout(
            orientation="vertical", size_hint_y=None, height="150dp", padding="20dp"
        )
        # In a real app, would add user info here
        drawer_content.add_widget(header)

        # Navigation list
        nav_list = MDList()

        # Navigation items
        nav_items = [
            ("dashboard", "Dashboard", "Home"),
            ("test_plans", "Test Plans", "File Document"),
            ("test_cases", "Test Cases", "Format List Checks"),
            ("import_export", "Import/Export", "Export"),
            ("settings", "Settings", "Cog"),
        ]

        for screen_name, title, icon in nav_items:
            item = OneLineIconListItem(
                text=title,
                on_release=lambda x, name=screen_name: self.switch_screen(name),
            )
            item.add_widget(MDIconButton(icon=icon, theme_text_color="Primary"))
            nav_list.add_widget(item)

        drawer_content.add_widget(nav_list)

        # Add version info
        version_label = MDLabel(
            text="Version 0.1.0",
            theme_text_color="Secondary",
            size_hint_y=None,
            height="30dp",
        )
        drawer_content.add_widget(version_label)

        self.navigation_drawer.add_widget(drawer_content)

    def _post_build_init(self, dt):
        """Post-build initialization."""
        # Update counts
        self.update_counts()

        # Switch to dashboard
        self.switch_screen("dashboard")

    def toggle_navigation_drawer(self):
        """Toggle navigation drawer visibility."""
        if self.navigation_drawer:
            self.navigation_drawer.set_state("toggle")

    def switch_screen(self, screen_name: str):
        """Switch to a different screen."""
        if screen_name in [screen.name for screen in self.screen_manager.screens]:
            self.screen_manager.current = screen_name
            self.current_screen = screen_name

            # Close navigation drawer if open
            if self.navigation_drawer and self.navigation_drawer.state == "open":
                self.navigation_drawer.set_state("close")
        else:
            print(f"Screen '{screen_name}' not found")

    def open_test_plan_editor(self, plan_id: str = None):
        """Open test plan editor screen."""
        # Find the editor screen
        editor_screen = None
        for screen in self.screen_manager.screens:
            if screen.name == "test_plan_editor":
                editor_screen = screen
                break

        if editor_screen:
            if plan_id:
                # Load existing test plan
                editor_screen.load_test_plan(plan_id)
            else:
                # Create new test plan
                editor_screen.create_new_test_plan()

            # Switch to editor screen
            self.switch_screen("test_plan_editor")
        else:
            print("Error: Test plan editor screen not found")

    def open_test_case_editor(self, case_id: str = None):
        """Open test case editor screen."""
        # Find the editor screen
        editor_screen = None
        for screen in self.screen_manager.screens:
            if screen.name == "test_case_editor":
                editor_screen = screen
                break

        if editor_screen:
            if case_id:
                # Load existing test case
                editor_screen.load_test_case(case_id)
            else:
                # Create new test case
                editor_screen.create_new_test_case()

            # Switch to editor screen
            self.switch_screen("test_case_editor")
        else:
            print("Error: Test case editor screen not found")

    def update_counts(self):
        """Update test plan and test case counts."""
        try:
            if self.test_plan_repo:
                self.test_plan_count = self.test_plan_repo.count_test_plans()

            if self.test_case_repo:
                self.test_case_count = self.test_case_repo.count_test_cases()

        except Exception as e:
            # Log error using error handler
            self.error_handler.handle_error(e)
            print(f"Error updating counts: {e}")
            self.test_plan_count = 0
            self.test_case_count = 0

    def update_dashboard(self):
        """Update dashboard screen with current statistics."""
        # This would be implemented to update dashboard widgets
        pass

    def load_test_plans(self):
        """Load test plans for the test plans screen."""
        # This would be implemented to load and display test plans
        pass

    def load_test_cases(self):
        """Load test cases for the test cases screen."""
        # This would be implemented to load and display test cases
        pass

    def show_error_dialog(self, title: str, message: str):
        """Show an error dialog using the unified error handler."""
        # Create an AppError for this user-facing error
        error = AppError(
            message=message,
            code=ErrorCode.OPERATION_FAILED,
            severity=ErrorSeverity.ERROR,
            category=ErrorCategory.UNKNOWN,
            user_message=message,
            recovery_suggestion=None,
        )

        # Handle the error through the error handler
        error_info = self.error_handler.handle_error(error, show_to_user=False)

        # Show dialog with the error information
        dialog = MDDialog(
            title=title,
            text=error_info["message"],
            buttons=[MDFlatButton(text="OK", on_release=lambda x: dialog.dismiss())],
        )
        dialog.open()

    def show_confirmation_dialog(
        self, title: str, message: str, confirm_callback, cancel_callback=None
    ):
        """Show a confirmation dialog."""
        dialog = MDDialog(
            title=title,
            text=message,
            buttons=[
                MDFlatButton(
                    text="Cancel",
                    on_release=lambda x: (
                        cancel_callback() if cancel_callback else None,
                        dialog.dismiss(),
                    ),
                ),
                MDFlatButton(
                    text="Confirm",
                    on_release=lambda x: (confirm_callback(), dialog.dismiss()),
                ),
            ],
        )
        dialog.open()

    def on_stop(self):
        """Called when application is stopping."""
        # Clean up resources
        if self.db:
            self.db.close()

        print("Application stopped")


# For testing purposes
if __name__ == "__main__":
    # Set up logging
    import logging

    logging.basicConfig(level=logging.INFO)

    # Run the application
    app = TestToolApp()
    app.run()
