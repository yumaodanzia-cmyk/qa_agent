"""
Pytest fixtures for GUI component testing.
"""

import pytest
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from kivy.config import Config
from kivy.core.window import Window
from kivy.clock import Clock

# Configure Kivy for testing
Config.set("graphics", "width", "800")
Config.set("graphics", "height", "600")
Config.set("graphics", "multisamples", "0")
Config.set("kivy", "log_level", "error")

# Disable animation for faster tests
Config.set("graphics", "show_cursor", "0")


@pytest.fixture(scope="session")
def kivy_test_app():
    """Initialize Kivy for testing."""
    # Set up Kivy config for testing
    from kivy.app import App
    from kivy.lang import Builder

    # Create a minimal test app
    class TestApp(App):
        def build(self):
            from kivy.uix.boxlayout import BoxLayout

            return BoxLayout()

    # Initialize Kivy
    app = TestApp()
    app._run_prepare()

    yield app

    # Cleanup
    app.stop()


@pytest.fixture
def kivy_clock():
    """Provide access to Kivy clock for scheduling."""
    return Clock


@pytest.fixture
def markdown_editor_factory():
    """Factory to create MarkdownEditor instances."""

    def create_editor(**kwargs):
        from src.gui.components.markdown_editor import MarkdownEditor

        editor = MarkdownEditor(**kwargs)
        # Allow time for Kivy to process widget
        Clock.schedule_once(lambda dt: None, 0.1)
        return editor

    return create_editor


@pytest.fixture
def test_case_form_factory():
    """Factory to create TestCaseForm instances."""

    def create_form(**kwargs):
        from src.gui.components.test_case_form import TestCaseForm

        form = TestCaseForm(**kwargs)
        # Allow time for Kivy to process widget
        Clock.schedule_once(lambda dt: None, 0.1)
        return form

    return create_form


@pytest.fixture
def temp_test_data_dir(tmp_path):
    """Create temporary directory for test data."""
    data_dir = tmp_path / "test_data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return str(data_dir)


@pytest.fixture
def mock_git_manager(mocker):
    """Create a mock GitManager for testing."""

    class MockGitManager:
        def __init__(self, *args, **kwargs):
            self.auto_init = kwargs.get("auto_init", False)
            self.repo_path = kwargs.get("repo_path", ".")
            self.initialized = True

        def initialize(self):
            return True

        def commit(self, message):
            return True

        def get_status(self):
            return {"modified": [], "untracked": []}

        def get_history(self, limit=10):
            return []

    mocker.patch("src.gui.screens.test_plan_editor.GitManager", MockGitManager)
    mocker.patch("src.gui.main_window.GitManager", MockGitManager)

    return MockGitManager
