"""
Test plan editor screen.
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
from src.core.models import (
    TestPlan,
    TestPlanStatus,
    TestPlanSection,
    TestPlanSectionType,
)
from src.gui.components.markdown_editor import MarkdownEditor


class TestPlanEditorScreen(Screen):
    """
    Screen for editing test plans using markdown editor.
    """

    # Properties
    test_plan_id = StringProperty("")
    test_plan = ObjectProperty(None, allownone=True)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = "test_plan_editor"
        self.app = None  # Will be set by main app
        self._setup_ui()

    def _setup_ui(self):
        """Setup the user interface."""
        # Create main layout
        from kivymd.uix.boxlayout import MDBoxLayout

        self.layout = MDBoxLayout(orientation="vertical")
        self.add_widget(self.layout)

        # Markdown editor will be added when loading a test plan

    def on_enter(self):
        """Called when screen is entered."""
        # Get reference to main app
        from kivy.app import App

        self.app = App.get_running_app()

    def load_test_plan(self, plan_id: str):
        """Load a test plan for editing."""
        self.test_plan_id = plan_id

        if not self.app or not hasattr(self.app, "test_plan_repo"):
            print("Error: App or test plan repository not available")
            return

        # Load test plan from repository
        self.test_plan = self.app.test_plan_repo.get_test_plan(plan_id)

        if not self.test_plan:
            print(f"Error: Test plan {plan_id} not found")
            return

        # Clear existing widgets
        self.layout.clear_widgets()

        # Create markdown editor
        self.editor = MarkdownEditor()
        self.editor.set_file_path(f"{self.test_plan.project_name}.md")
        self.editor.set_text(self.test_plan.to_markdown())
        self.editor.on_save = self._save_test_plan
        self.editor.on_export = self._export_test_plan
        self.editor.on_close = self._close_editor

        self.layout.add_widget(self.editor)

    def create_new_test_plan(self):
        """Create a new test plan."""
        from datetime import datetime
        import uuid

        # Generate ID
        plan_id = f"TP-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8]}"

        # Create empty test plan
        self.test_plan = TestPlan(
            id=plan_id,
            project_name="New Test Plan",
            version="1.0",
            description="",
            status=TestPlanStatus.DRAFT,
            author="",
            sections=[],  # Will use default sections
        )

        self.test_plan_id = plan_id

        # Clear existing widgets
        self.layout.clear_widgets()

        # Create markdown editor
        self.editor = MarkdownEditor()
        self.editor.set_file_path(f"{self.test_plan.project_name}.md")
        self.editor.set_text(self.test_plan.to_markdown())
        self.editor.on_save = self._save_test_plan
        self.editor.on_export = self._export_test_plan
        self.editor.on_close = self._close_editor

        self.layout.add_widget(self.editor)

    def _save_test_plan(self, text: str, file_path: str):
        """Save test plan from markdown text."""
        if not self.test_plan or not self.app:
            return

        try:
            # Parse markdown to update test plan
            # This is simplified - in production would need proper parsing
            self._update_test_plan_from_markdown(text)

            # Save to repository
            if self.test_plan_id:
                # Update existing
                success = self.app.test_plan_repo.update_test_plan(self.test_plan)
            else:
                # Create new
                success = self.app.test_plan_repo.create_test_plan(self.test_plan)

            if success:
                print(f"Test plan saved: {self.test_plan.id}")

                # Update Git repository
                if hasattr(self.app, "git_manager") and self.app.git_manager:
                    self.app.git_manager.commit_test_plan(
                        self.test_plan,
                        f"Updated test plan: {self.test_plan.project_name}",
                    )
            else:
                print("Error saving test plan")

        except Exception as e:
            print(f"Error saving test plan: {e}")

    def _update_test_plan_from_markdown(self, markdown_text: str):
        """
        Update test plan from markdown text.
        This is a simplified implementation.
        """
        if not self.test_plan:
            return

        # For now, just update the description field
        # In production, would need to parse markdown properly
        lines = markdown_text.split("\n")

        # Extract basic info
        for i, line in enumerate(lines):
            if line.startswith("# Test Plan:"):
                self.test_plan.project_name = line.replace("# Test Plan:", "").strip()
            elif line.startswith("**Version**:"):
                self.test_plan.version = line.replace("**Version**:", "").strip()
            elif line.startswith("**Author**:"):
                self.test_plan.author = line.replace("**Author**:", "").strip()
            elif line.startswith("## Description"):
                # Get description content (next lines until next header)
                desc_lines = []
                for j in range(i + 1, len(lines)):
                    if lines[j].startswith("##"):
                        break
                    desc_lines.append(lines[j])
                self.test_plan.description = "\n".join(desc_lines).strip()

        # Update modified date
        from datetime import datetime

        self.test_plan.modified_date = datetime.now()

    def _export_test_plan(self, text: str, file_path: str):
        """Export test plan to file."""
        from datetime import datetime

        # Generate filename
        if not file_path:
            file_path = f"{self.test_plan.project_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"

        # Ensure .md extension
        if not file_path.endswith(".md"):
            file_path += ".md"

        # Write to file
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(text)
            print(f"Test plan exported to: {file_path}")
        except Exception as e:
            print(f"Error exporting test plan: {e}")

    def _close_editor(self):
        """Close the editor and return to test plans screen."""
        if self.app and hasattr(self.app, "switch_screen"):
            self.app.switch_screen("test_plans")

    def on_leave(self):
        """Called when leaving the screen."""
        # Clean up
        self.layout.clear_widgets()
        self.editor = None
