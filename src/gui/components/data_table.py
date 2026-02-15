"""
Data table component for displaying tabular data with advanced features.

Features:
- Configurable columns with sorting
- Row selection (single or multiple)
- Pagination support
- Search and filter integration
- Custom cell rendering
- Event handling for row clicks and selection changes
"""

import os
import sys
from typing import List, Dict, Any, Optional, Callable, Union
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

from kivy.lang import Builder
from kivy.properties import (
    ObjectProperty,
    StringProperty,
    NumericProperty,
    BooleanProperty,
    ListProperty,
    DictProperty,
)
from kivy.clock import Clock
from kivy.uix.scrollview import ScrollView
from kivy.metrics import dp

# KivyMD imports
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDFlatButton, MDRaisedButton, MDIconButton
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.textfield import MDTextField
from kivymd.uix.label import MDLabel
from kivymd.uix.dialog import MDDialog
from kivymd.uix.datatables import MDDataTable
from kivymd.uix.menu import MDDropdownMenu


class DataTableComponent(MDBoxLayout):
    """
    Configurable data table component built on MDDataTable.

    Usage:
        table = DataTableComponent(
            columns=[
                {"text": "ID", "type": "string", "width": dp(100)},
                {"text": "Name", "type": "string", "width": dp(200)},
                {"text": "Status", "type": "string", "width": dp(150)},
            ],
            rows=[
                ["TP-001", "Login Test", "draft"],
                ["TP-002", "Payment Test", "approved"],
            ],
            row_height=dp(50),
            allow_selection=True,
            allow_multiple_selection=True,
            on_row_press=self.on_row_selected,
            on_selection_change=self.on_selection_changed,
        )
    """

    # Properties
    columns = ListProperty([])
    rows = ListProperty([])
    filtered_rows = ListProperty([])

    # Configuration
    allow_selection = BooleanProperty(True)
    allow_multiple_selection = BooleanProperty(False)
    show_pagination = BooleanProperty(True)
    show_search = BooleanProperty(True)
    show_actions = BooleanProperty(True)

    # Pagination
    page_size = NumericProperty(10)
    current_page = NumericProperty(1)
    total_pages = NumericProperty(1)

    # Selection
    selected_rows = ListProperty([])
    selected_row_indices = ListProperty([])

    # Callbacks
    on_row_press = ObjectProperty(None)
    on_selection_change = ObjectProperty(None)
    on_sort = ObjectProperty(None)
    on_bulk_delete = ObjectProperty(None)
    on_bulk_update_status = ObjectProperty(None)

    # Internal references
    _table = ObjectProperty(None)
    _search_field = ObjectProperty(None)
    _pagination_label = ObjectProperty(None)
    _action_buttons = DictProperty({})

    def __init__(
        self,
        columns: Optional[List[Dict[str, Any]]] = None,
        rows: Optional[List[List[Any]]] = None,
        row_height: int = dp(50),
        allow_selection: bool = True,
        allow_multiple_selection: bool = False,
        show_pagination: bool = True,
        show_search: bool = True,
        show_actions: bool = True,
        on_row_press: Optional[Callable] = None,
        on_selection_change: Optional[Callable] = None,
        on_sort: Optional[Callable] = None,
        on_bulk_delete: Optional[Callable] = None,
        on_bulk_update_status: Optional[Callable] = None,
        **kwargs,
    ):
        """Initialize data table component."""
        super().__init__(**kwargs)

        self.orientation = "vertical"
        self.spacing = "10dp"
        self.padding = "10dp"

        # Set properties from arguments
        if columns is not None:
            self.columns = columns
        if rows is not None:
            self.rows = rows
            self.filtered_rows = rows.copy()

        self.allow_selection = allow_selection
        self.allow_multiple_selection = allow_multiple_selection
        self.show_pagination = show_pagination
        self.show_search = show_search
        self.show_actions = show_actions

        if on_row_press is not None:
            self.on_row_press = on_row_press
        if on_selection_change is not None:
            self.on_selection_change = on_selection_change
        if on_sort is not None:
            self.on_sort = on_sort
        if on_bulk_delete is not None:
            self.on_bulk_delete = on_bulk_delete
        if on_bulk_update_status is not None:
            self.on_bulk_update_status = on_bulk_update_status

        # Store row height for table creation
        self._row_height = row_height

        # Initialize UI
        self._setup_ui()

        # Calculate pagination
        self._update_pagination()

    def _setup_ui(self):
        """Setup the user interface."""
        # Toolbar with search and actions
        if self.show_search or self.show_actions:
            self._create_toolbar()

        # Create the data table
        self._create_data_table()

        # Pagination controls
        if self.show_pagination:
            self._create_pagination_controls()

    def _create_toolbar(self):
        """Create toolbar with search and action buttons."""
        toolbar_layout = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height="50dp",
            spacing="10dp",
            padding="10dp",
        )

        # Search field
        if self.show_search:
            self._search_field = MDTextField(
                hint_text="Search...",
                mode="fill",
                size_hint_x=0.7,
                on_text_validate=self._on_search,
            )
            toolbar_layout.add_widget(self._search_field)

        # Action buttons
        if self.show_actions:
            actions_layout = MDBoxLayout(
                orientation="horizontal",
                size_hint_x=None,
                width="200dp" if self.show_search else None,
                spacing="5dp",
            )

            # Refresh button
            refresh_btn = MDIconButton(
                icon="refresh",
                size_hint=(None, None),
                size=("40dp", "40dp"),
                on_release=lambda x: self.refresh(),
            )
            actions_layout.add_widget(refresh_btn)

            # Sort menu button
            sort_btn = MDIconButton(
                icon="sort",
                size_hint=(None, None),
                size=("40dp", "40dp"),
                on_release=lambda x: self._show_sort_menu(x),
            )
            actions_layout.add_widget(sort_btn)

            # Selection actions (only when selection is allowed)
            if self.allow_selection:
                select_all_btn = MDIconButton(
                    icon="select-all",
                    size_hint=(None, None),
                    size=("40dp", "40dp"),
                    on_release=lambda x: self.select_all(),
                )
                actions_layout.add_widget(select_all_btn)

                clear_selection_btn = MDIconButton(
                    icon="select-off",
                    size_hint=(None, None),
                    size=("40dp", "40dp"),
                    on_release=lambda x: self.clear_selection(),
                )
                actions_layout.add_widget(clear_selection_btn)

                # Bulk operations (only when multiple selection is allowed)
                if self.allow_multiple_selection:
                    # Bulk delete button
                    bulk_delete_btn = MDIconButton(
                        icon="delete",
                        size_hint=(None, None),
                        size=("40dp", "40dp"),
                        on_release=lambda x: self._on_bulk_delete(),
                    )
                    actions_layout.add_widget(bulk_delete_btn)

                    # Bulk update status button
                    bulk_update_btn = MDIconButton(
                        icon="pencil-box-multiple",
                        size_hint=(None, None),
                        size=("40dp", "40dp"),
                        on_release=lambda x: self._on_bulk_update_status(),
                    )
                    actions_layout.add_widget(bulk_update_btn)

            self._action_buttons = {
                "refresh": refresh_btn,
                "sort": sort_btn,
                "select_all": select_all_btn if self.allow_selection else None,
                "clear_selection": clear_selection_btn
                if self.allow_selection
                else None,
                "bulk_delete": bulk_delete_btn
                if self.allow_selection and self.allow_multiple_selection
                else None,
                "bulk_update": bulk_update_btn
                if self.allow_selection and self.allow_multiple_selection
                else None,
            }

            toolbar_layout.add_widget(actions_layout)

        self.add_widget(toolbar_layout)

    def _create_data_table(self):
        """Create the MDDataTable widget."""
        if not self.columns:
            # Default columns if none provided
            self.columns = [
                {"text": "Column 1", "type": "string", "width": dp(200)},
                {"text": "Column 2", "type": "string", "width": dp(200)},
            ]

        # Create the data table
        self._table = MDDataTable(
            size_hint=(1, 1),
            use_pagination=self.show_pagination,
            column_data=self.columns,
            row_data=self._get_current_page_rows(),
            rows_num=self.page_size
            if self.show_pagination
            else len(self.filtered_rows),
            check=self.allow_selection,
            background_color_header="#E3F2FD",
            background_color_cell="#FFFFFF",
            background_color_selected_cell="#E3F2FD",
            elevation=2,
        )

        # Bind events
        self._table.bind(on_row_press=self._on_table_row_press)
        if self.allow_selection:
            self._table.bind(on_check_press=self._on_table_check_press)

        # Add table to layout
        table_container = MDBoxLayout(orientation="vertical", size_hint=(1, 1))
        table_container.add_widget(self._table)
        self.add_widget(table_container)

    def _create_pagination_controls(self):
        """Create pagination controls."""
        pagination_layout = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height="50dp",
            spacing="10dp",
            padding="10dp",
        )

        # Previous page button
        prev_btn = MDFlatButton(
            text="Previous",
            disabled=self.current_page == 1,
            on_release=lambda x: self.previous_page(),
        )
        pagination_layout.add_widget(prev_btn)

        # Page info label
        self._pagination_label = MDLabel(
            text=f"Page {self.current_page} of {self.total_pages}",
            halign="center",
            size_hint_x=0.6,
        )
        pagination_layout.add_widget(self._pagination_label)

        # Next page button
        next_btn = MDFlatButton(
            text="Next",
            disabled=self.current_page == self.total_pages,
            on_release=lambda x: self.next_page(),
        )
        pagination_layout.add_widget(next_btn)

        # Page size selector
        page_size_layout = MDBoxLayout(
            orientation="horizontal",
            size_hint_x=None,
            width="200dp",
            spacing="5dp",
        )

        page_size_label = MDLabel(text="Show:", size_hint_x=None, width="40dp")
        page_size_layout.add_widget(page_size_label)

        # Simple page size buttons (could be enhanced with dropdown)
        for size in [10, 25, 50, 100]:
            btn = MDFlatButton(
                text=str(size),
                size_hint_x=None,
                width="30dp",
                disabled=self.page_size == size,
                on_release=lambda x, s=size: self.set_page_size(s),
            )
            page_size_layout.add_widget(btn)

        pagination_layout.add_widget(page_size_layout)

        self.add_widget(pagination_layout)

    def _get_current_page_rows(self) -> List[List[Any]]:
        """Get rows for current page."""
        if not self.show_pagination or not self.filtered_rows:
            return self.filtered_rows

        start_idx = (self.current_page - 1) * self.page_size
        end_idx = start_idx + self.page_size
        return self.filtered_rows[start_idx:end_idx]

    def _update_pagination(self):
        """Update pagination information."""
        if not self.filtered_rows:
            self.total_pages = 1
            self.current_page = 1
        else:
            self.total_pages = max(
                1, (len(self.filtered_rows) + self.page_size - 1) // self.page_size
            )
            # Ensure current page is valid
            if self.current_page > self.total_pages:
                self.current_page = self.total_pages

        # Update pagination label if it exists
        if self._pagination_label:
            self._pagination_label.text = (
                f"Page {self.current_page} of {self.total_pages}"
            )

        # Update table rows
        if self._table:
            self._table.row_data = self._get_current_page_rows()

    # Public API methods

    def refresh(self):
        """Refresh the table data."""
        self._update_pagination()

    def set_data(self, rows: List[List[Any]]):
        """Set new data for the table."""
        self.rows = rows
        self.filtered_rows = rows.copy()
        self.selected_rows = []
        self.selected_row_indices = []
        self.current_page = 1
        self._update_pagination()

    def add_column(self, column: Dict[str, Any]):
        """Add a column to the table."""
        self.columns.append(column)
        if self._table:
            self._table.column_data = self.columns

    def remove_column(self, column_index: int):
        """Remove a column from the table."""
        if 0 <= column_index < len(self.columns):
            self.columns.pop(column_index)
            if self._table:
                self._table.column_data = self.columns

    def search(self, query: str):
        """Search within table data."""
        if not query:
            self.filtered_rows = self.rows.copy()
        else:
            query_lower = query.lower()
            self.filtered_rows = [
                row
                for row in self.rows
                if any(query_lower in str(cell).lower() for cell in row)
            ]

        self.current_page = 1
        self._update_pagination()

    def sort_by_column(self, column_index: int, ascending: bool = True):
        """Sort table by specified column."""
        if not self.filtered_rows or column_index >= len(self.columns):
            return

        self.filtered_rows.sort(
            key=lambda row: row[column_index] if column_index < len(row) else "",
            reverse=not ascending,
        )

        # Update table
        if self._table:
            self._table.row_data = self._get_current_page_rows()

        # Call sort callback if set
        if self.on_sort:
            self.on_sort(column_index, ascending)

    def select_all(self):
        """Select all rows on current page."""
        if not self.allow_selection or not self._table:
            return

        current_rows = self._get_current_page_rows()
        for i in range(len(current_rows)):
            self._table.select_row(i)

    def clear_selection(self):
        """Clear all selections."""
        if self._table:
            self._table.table_data.select_all("normal")
        self.selected_rows = []
        self.selected_row_indices = []

    def get_selected_rows(self) -> List[List[Any]]:
        """Get list of selected row data."""
        return self.selected_rows

    def get_selected_row_indices(self) -> List[int]:
        """Get list of selected row indices (global indices)."""
        return self.selected_row_indices

    def delete_selected_rows(self) -> List[List[Any]]:
        """Delete selected rows and return deleted data."""
        if not self.selected_row_indices:
            return []

        # Sort indices in descending order for safe deletion
        deleted_rows = []
        for idx in sorted(self.selected_row_indices, reverse=True):
            if 0 <= idx < len(self.rows):
                deleted_rows.append(self.rows.pop(idx))

        # Update filtered rows and selection
        self.search(self._search_field.text if self._search_field else "")
        self.clear_selection()

        return deleted_rows

    def update_row(self, row_index: int, new_data: List[Any]):
        """Update a specific row."""
        if 0 <= row_index < len(self.rows):
            self.rows[row_index] = new_data
            self.search(self._search_field.text if self._search_field else "")

    # Pagination methods

    def next_page(self):
        """Go to next page."""
        if self.current_page < self.total_pages:
            self.current_page += 1
            self._update_pagination()

    def previous_page(self):
        """Go to previous page."""
        if self.current_page > 1:
            self.current_page -= 1
            self._update_pagination()

    def go_to_page(self, page: int):
        """Go to specific page."""
        if 1 <= page <= self.total_pages:
            self.current_page = page
            self._update_pagination()

    def set_page_size(self, size: int):
        """Set number of rows per page."""
        self.page_size = size
        self.current_page = 1
        self._update_pagination()

    # Event handlers

    def _on_table_row_press(self, instance_table, instance_row):
        """Handle row press event."""
        row_index = instance_row.index // len(self.columns)
        global_index = (self.current_page - 1) * self.page_size + row_index

        if global_index < len(self.filtered_rows):
            row_data = self.filtered_rows[global_index]

            # Call callback if set
            if self.on_row_press:
                self.on_row_press(row_data, global_index)

    def _on_table_check_press(self, instance_table, current_row):
        """Handle checkbox press event."""
        row_index = current_row[0] // len(self.columns)
        global_index = (self.current_page - 1) * self.page_size + row_index

        if global_index < len(self.filtered_rows):
            row_data = self.filtered_rows[global_index]

            # Update selection
            if current_row[1] == 1:  # Checked
                if global_index not in self.selected_row_indices:
                    self.selected_row_indices.append(global_index)
                    self.selected_rows.append(row_data)
            else:  # Unchecked
                if global_index in self.selected_row_indices:
                    idx = self.selected_row_indices.index(global_index)
                    self.selected_row_indices.pop(idx)
                    self.selected_rows.pop(idx)

            # Call callback if set
            if self.on_selection_change:
                self.on_selection_change(self.selected_rows, self.selected_row_indices)

    def _on_search(self, instance):
        """Handle search field enter."""
        query = instance.text.strip()
        self.search(query)

    def _show_sort_menu(self, button):
        """Show sort options menu."""
        menu_items = []

        for i, column in enumerate(self.columns):
            menu_items.append(
                {
                    "text": f"Sort by {column['text']} (Asc)",
                    "viewclass": "OneLineListItem",
                    "on_release": lambda x, idx=i: (
                        self.sort_by_column(idx, True),
                        None,
                    ),
                }
            )
            menu_items.append(
                {
                    "text": f"Sort by {column['text']} (Desc)",
                    "viewclass": "OneLineListItem",
                    "on_release": lambda x, idx=i: (
                        self.sort_by_column(idx, False),
                        None,
                    ),
                }
            )

        menu = MDDropdownMenu(
            caller=button,
            items=menu_items,
            width_mult=4,
        )
        menu.open()

    def _on_bulk_delete(self):
        """Handle bulk delete button press."""
        if not self.selected_rows:
            # Show warning if no selection
            from kivymd.uix.dialog import MDDialog
            from kivymd.uix.button import MDFlatButton

            dialog = MDDialog(
                title="No Selection",
                text="Please select one or more items to delete.",
                buttons=[
                    MDFlatButton(text="OK", on_release=lambda x: dialog.dismiss())
                ],
            )
            dialog.open()
            return

        # Call callback if set
        if self.on_bulk_delete:
            self.on_bulk_delete(self.selected_rows, self.selected_row_indices)

    def _on_bulk_update_status(self):
        """Handle bulk update status button press."""
        if not self.selected_rows:
            # Show warning if no selection
            from kivymd.uix.dialog import MDDialog
            from kivymd.uix.button import MDFlatButton

            dialog = MDDialog(
                title="No Selection",
                text="Please select one or more items to update.",
                buttons=[
                    MDFlatButton(text="OK", on_release=lambda x: dialog.dismiss())
                ],
            )
            dialog.open()
            return

        # Show status selection menu
        from kivymd.uix.menu import MDDropdownMenu

        # Define available statuses
        # This could be made configurable, but for now use common test case statuses
        status_options = [
            {"text": "Draft", "value": "draft"},
            {"text": "Ready", "value": "ready"},
            {"text": "In Progress", "value": "in_progress"},
            {"text": "Passed", "value": "passed"},
            {"text": "Failed", "value": "failed"},
            {"text": "Blocked", "value": "blocked"},
            {"text": "Skipped", "value": "skipped"},
        ]

        menu_items = []
        for status in status_options:
            menu_items.append(
                {
                    "text": status["text"],
                    "viewclass": "OneLineListItem",
                    "on_release": lambda x,
                    val=status["value"]: self._on_status_selected(val),
                }
            )

        # Find bulk update button to use as caller
        bulk_update_btn = self._action_buttons.get("bulk_update")
        if bulk_update_btn:
            menu = MDDropdownMenu(
                caller=bulk_update_btn,
                items=menu_items,
                width_mult=4,
            )
            menu.open()
        else:
            # Fallback: show dialog
            self._show_status_dialog()

    def _on_status_selected(self, status_value: str):
        """Handle status selection from menu."""
        # Call callback if set
        if self.on_bulk_update_status:
            self.on_bulk_update_status(
                status_value, self.selected_rows, self.selected_row_indices
            )

    def _show_status_dialog(self):
        """Fallback: show status selection dialog."""
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.boxlayout import MDBoxLayout
        from kivymd.uix.button import MDFlatButton, MDRaisedButton

        # Create dialog with status options
        # Simplified implementation
        dialog = MDDialog(
            title="Select Status",
            text="Please select a status from the menu.",
            buttons=[
                MDFlatButton(text="CANCEL", on_release=lambda x: dialog.dismiss())
            ],
        )
        dialog.open()
