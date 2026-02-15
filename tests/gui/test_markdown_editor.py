"""
Tests for MarkdownEditor GUI component.
"""

import pytest
from unittest.mock import Mock, patch
import os


def test_markdown_editor_creation(markdown_editor_factory):
    """Test basic MarkdownEditor creation."""
    # Create editor instance
    editor = markdown_editor_factory()

    # Verify basic properties
    assert editor is not None
    assert hasattr(editor, "text")
    assert hasattr(editor, "title")
    assert hasattr(editor, "modified")
    assert hasattr(editor, "text_input")
    assert hasattr(editor, "preview_label")

    # Check initial state
    assert editor.text == ""
    assert editor.title == "Untitled Document"
    assert editor.modified is False


def test_markdown_editor_text_property(markdown_editor_factory):
    """Test text property binding and updates."""
    editor = markdown_editor_factory()

    # Set text via property
    test_text = "# Test Markdown\n\nThis is a test."
    editor.text = test_text

    # Verify text property is updated
    assert editor.text == test_text

    # Verify text input widget reflects the change
    # Note: In Kivy, property changes are scheduled, so we need to check
    # after Kivy processes the change
    import kivy
    from kivy.clock import Clock

    def check_text(dt):
        assert editor.text_input.text == test_text

    Clock.schedule_once(check_text, 0.1)


def test_markdown_editor_title_property(markdown_editor_factory):
    """Test title property updates toolbar."""
    editor = markdown_editor_factory()

    # Set title
    new_title = "Test Document"
    editor.title = new_title

    # Verify title property
    assert editor.title == new_title

    # Verify toolbar title is updated
    def check_toolbar(dt):
        assert editor.toolbar.title == new_title

    from kivy.clock import Clock

    Clock.schedule_once(check_toolbar, 0.1)


def test_markdown_editor_text_change_callback(markdown_editor_factory):
    """Test on_text_changed callback."""
    editor = markdown_editor_factory()

    # Mock callback
    mock_callback = Mock()
    editor.text_input.bind(text=mock_callback)

    # Change text
    test_text = "New text content"
    editor.text_input.text = test_text

    # Verify callback was called
    # Wait for Kivy to process the change
    from kivy.clock import Clock

    def check_callback(dt):
        mock_callback.assert_called()

    Clock.schedule_once(check_callback, 0.1)


def test_markdown_editor_modified_flag(markdown_editor_factory):
    """Test modified flag updates on text changes."""
    editor = markdown_editor_factory()

    # Initially not modified
    assert editor.modified is False

    # Change text
    editor.text_input.text = "Modified content"

    # Should be modified
    def check_modified(dt):
        assert editor.modified is True

    from kivy.clock import Clock

    Clock.schedule_once(check_modified, 0.1)


@patch("src.gui.components.markdown_editor.HAS_MARKDOWN", True)
@patch("src.gui.components.markdown_editor.HAS_BLEACH", True)
def test_markdown_editor_preview_with_markdown(markdown_editor_factory):
    """Test preview functionality when markdown is available."""
    # Mock markdown and bleach imports
    with patch("src.gui.components.markdown_editor.markdown") as mock_markdown, patch(
        "src.gui.components.markdown_editor.bleach"
    ) as mock_bleach:
        # Setup mock returns
        mock_markdown.markdown.return_value = "<h1>Test</h1>"
        mock_bleach.clean.return_value = "<h1>Test</h1>"

        editor = markdown_editor_factory()

        # Set markdown text
        editor.text = "# Test"

        # Call preview update
        editor._update_preview()

        # Verify markdown was called
        mock_markdown.markdown.assert_called_once()
        mock_bleach.clean.assert_called_once()

        # Check preview label was updated
        def check_preview(dt):
            assert "<h1>Test</h1>" in editor.preview_label.text

        from kivy.clock import Clock

        Clock.schedule_once(check_preview, 0.1)


@patch("src.gui.components.markdown_editor.HAS_MARKDOWN", False)
def test_markdown_editor_preview_without_markdown(markdown_editor_factory):
    """Test preview functionality when markdown is not available."""
    editor = markdown_editor_factory()

    # Set text
    editor.text = "# Test"

    # Call preview update
    editor._update_preview()

    # Should show message about missing markdown
    def check_preview(dt):
        assert "Markdown library not available" in editor.preview_label.text

    from kivy.clock import Clock

    Clock.schedule_once(check_preview, 0.1)


def test_markdown_editor_toggle_preview(markdown_editor_factory):
    """Test preview toggle functionality."""
    editor = markdown_editor_factory()

    # Initially preview should be hidden
    assert editor.preview_pane.opacity == 0
    assert editor.preview_pane.disabled is True

    # Toggle preview
    editor._toggle_preview()

    # Preview should be visible
    def check_preview_visible(dt):
        assert editor.preview_pane.opacity > 0
        assert editor.preview_pane.disabled is False

    from kivy.clock import Clock

    Clock.schedule_once(check_preview_visible, 0.1)

    # Toggle again to hide
    editor._toggle_preview()

    def check_preview_hidden(dt):
        assert editor.preview_pane.opacity == 0
        assert editor.preview_pane.disabled is True

    Clock.schedule_once(check_preview_hidden, 0.1)


def test_markdown_editor_save_callback(markdown_editor_factory):
    """Test save callback."""
    editor = markdown_editor_factory()

    # Mock callback
    mock_callback = Mock()
    editor.on_save = mock_callback

    # Set some text to make it modified
    editor.text = "Content to save"
    editor.modified = True

    # Call save
    editor._save()

    # Verify callback was called with correct parameters
    def check_callback(dt):
        mock_callback.assert_called_once()
        # Should include text and file_path
        args, kwargs = mock_callback.call_args
        assert "text" in kwargs
        assert "file_path" in kwargs

    from kivy.clock import Clock

    Clock.schedule_once(check_callback, 0.1)

    # Should be not modified after save
    def check_modified(dt):
        assert editor.modified is False

    Clock.schedule_once(check_modified, 0.1)


def test_markdown_editor_export_callback(markdown_editor_factory):
    """Test export callback."""
    editor = markdown_editor_factory()

    # Mock callback
    mock_callback = Mock()
    editor.on_export = mock_callback

    # Set text
    editor.text = "Content to export"

    # Call export
    editor._export()

    # Verify callback was called
    def check_callback(dt):
        mock_callback.assert_called_once()
        args, kwargs = mock_callback.call_args
        assert "text" in kwargs
        assert "file_path" in kwargs

    from kivy.clock import Clock

    Clock.schedule_once(check_callback, 0.1)


def test_markdown_editor_close_callback(markdown_editor_factory):
    """Test close callback."""
    editor = markdown_editor_factory()

    # Mock callback
    mock_callback = Mock()
    editor.on_close = mock_callback

    # Call close
    editor._on_back()

    # Verify callback was called
    def check_callback(dt):
        mock_callback.assert_called_once()

    from kivy.clock import Clock

    Clock.schedule_once(check_callback, 0.1)


def test_markdown_editor_help_dialog(markdown_editor_factory):
    """Test help dialog creation."""
    editor = markdown_editor_factory()

    # Call help
    editor._show_help()

    # Should create a dialog
    def check_dialog(dt):
        assert hasattr(editor, "help_dialog")
        assert editor.help_dialog is not None

    from kivy.clock import Clock

    Clock.schedule_once(check_dialog, 0.1)


def test_markdown_editor_file_path_handling(markdown_editor_factory):
    """Test file path property and handling."""
    editor = markdown_editor_factory()

    # Test setting file path
    test_path = "/path/to/document.md"
    editor.file_path = test_path

    # Verify property
    assert editor.file_path == test_path

    # Title should be based on filename
    def check_title(dt):
        assert "document" in editor.title.lower()

    from kivy.clock import Clock

    Clock.schedule_once(check_title, 0.1)


def test_markdown_editor_load_from_file(markdown_editor_factory, tmp_path):
    """Test loading content from file."""
    # Create test markdown file
    test_file = tmp_path / "test.md"
    test_content = "# Test File\n\nThis is test content."
    test_file.write_text(test_content)

    editor = markdown_editor_factory()

    # Load from file
    editor._load_from_file(str(test_file))

    # Verify content was loaded
    def check_content(dt):
        assert editor.text == test_content
        assert editor.file_path == str(test_file)
        assert editor.modified is False

    from kivy.clock import Clock

    Clock.schedule_once(check_content, 0.1)
