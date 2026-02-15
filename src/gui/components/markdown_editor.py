"""
Markdown editor component for test plan editing.
"""

import os
import sys
from pathlib import Path
from typing import Optional, Callable

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

from kivy.lang import Builder
from kivy.properties import StringProperty, ObjectProperty, BooleanProperty
from kivy.clock import Clock
from kivy.uix.scrollview import ScrollView

# KivyMD imports
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDFlatButton, MDRaisedButton, MDIconButton
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.textfield import MDTextField
from kivymd.uix.label import MDLabel
from kivymd.uix.dialog import MDDialog

# Try to import markdown for preview (optional)
try:
    import markdown

    HAS_MARKDOWN = True
except ImportError:
    HAS_MARKDOWN = False
    markdown = None

try:
    import bleach

    HAS_BLEACH = True
except ImportError:
    HAS_BLEACH = False
    bleach = None


class MarkdownEditor(MDBoxLayout):
    """
    Markdown editor with optional preview pane.

    Features:
    - Markdown text editing
    - Real-time preview (if markdown library available)
    - Toolbar with common actions
    - Auto-save support
    """

    # Properties
    text = StringProperty("")
    file_path = StringProperty("")
    title = StringProperty("Untitled Document")
    modified = BooleanProperty(False)

    # Callbacks
    on_save = ObjectProperty(None)
    on_export = ObjectProperty(None)
    on_close = ObjectProperty(None)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.spacing = "10dp"
        self.padding = "10dp"

        self._setup_ui()
        self._modified_timer = None

    def _setup_ui(self):
        """Setup the user interface."""
        # Create toolbar
        self._create_toolbar()

        # Create main content area
        self._create_editor_area()

        # Create status bar
        self._create_status_bar()

    def _create_toolbar(self):
        """Create editor toolbar."""
        self.toolbar = MDTopAppBar(
            title=self.title,
            elevation=4,
            left_action_items=[
                ["arrow-left", lambda x: self._on_back()],
            ],
            right_action_items=[
                ["eye-outline", lambda x: self._toggle_preview()],
                ["content-save", lambda x: self._save()],
                ["export", lambda x: self._export()],
                ["help-circle-outline", lambda x: self._show_help()],
            ],
        )
        self.add_widget(self.toolbar)

    def _create_editor_area(self):
        """Create editor and preview panes."""
        # Main content area (editor + preview)
        self.content_area = MDBoxLayout(
            orientation="horizontal", spacing="10dp", size_hint=(1, 1)
        )

        # Editor pane
        self.editor_pane = self._create_editor_pane()
        self.content_area.add_widget(self.editor_pane)

        # Preview pane (initially hidden)
        self.preview_pane = self._create_preview_pane()
        self.preview_pane.opacity = 0
        self.preview_pane.disabled = True
        self.content_area.add_widget(self.preview_pane)

        self.add_widget(self.content_area)

    def _create_editor_pane(self):
        """Create the editor text area."""
        editor_container = MDBoxLayout(
            orientation="vertical", spacing="5dp", size_hint=(0.5, 1)
        )

        # Editor label
        editor_label = MDLabel(
            text="Editor", theme_text_color="Secondary", size_hint_y=None, height="30dp"
        )
        editor_container.add_widget(editor_label)

        # Text input area
        self.text_input = MDTextField(
            multiline=True,
            mode="fill",
            text=self.text,
            size_hint=(1, 1),
            line_color_normal=(0.2, 0.2, 0.2, 1),
            background_color=(1, 1, 1, 0.05),
        )
        self.text_input.bind(text=self._on_text_changed)

        # Wrap in ScrollView
        editor_scroll = ScrollView(size_hint=(1, 1))
        editor_scroll.add_widget(self.text_input)
        editor_container.add_widget(editor_scroll)

        return editor_container

    def _create_preview_pane(self):
        """Create the preview area."""
        preview_container = MDBoxLayout(
            orientation="vertical", spacing="5dp", size_hint=(0.5, 1)
        )

        # Preview label
        preview_label_container = MDBoxLayout(
            orientation="horizontal", size_hint_y=None, height="30dp"
        )

        preview_label = MDLabel(text="Preview", theme_text_color="Secondary")

        refresh_button = MDIconButton(
            icon="refresh",
            size_hint=(None, None),
            size=("30dp", "30dp"),
            pos_hint={"center_y": 0.5},
            on_release=lambda x: self._update_preview(),
        )

        preview_label_container.add_widget(preview_label)
        preview_label_container.add_widget(refresh_button)

        preview_container.add_widget(preview_label_container)

        # Preview content
        self.preview_label = MDLabel(
            text="", markup=True, size_hint=(1, 1), halign="left", valign="top"
        )

        # Wrap in ScrollView
        preview_scroll = ScrollView(size_hint=(1, 1))
        preview_scroll.add_widget(self.preview_label)
        preview_container.add_widget(preview_scroll)

        return preview_container

    def _create_status_bar(self):
        """Create status bar at bottom."""
        self.status_bar = MDBoxLayout(
            orientation="horizontal", size_hint_y=None, height="30dp", spacing="10dp"
        )

        self.status_label = MDLabel(
            text="Ready", theme_text_color="Secondary", size_hint=(0.8, 1)
        )

        self.word_count_label = MDLabel(
            text="Words: 0",
            theme_text_color="Secondary",
            size_hint=(0.2, 1),
            halign="right",
        )

        self.status_bar.add_widget(self.status_label)
        self.status_bar.add_widget(self.word_count_label)
        self.add_widget(self.status_bar)

    def _on_text_changed(self, instance, value):
        """Handle text changes."""
        self.text = value
        self.modified = True

        # Update word count
        words = len(value.split())
        self.word_count_label.text = f"Words: {words}"

        # Schedule preview update (with delay to avoid frequent updates)
        if self._modified_timer:
            self._modified_timer.cancel()
        self._modified_timer = Clock.schedule_once(
            lambda dt: self._update_preview(), 0.5
        )

    def _update_preview(self):
        """Update the preview pane."""
        if not HAS_MARKDOWN or not self.preview_pane.disabled:
            return

        try:
            # Convert markdown to HTML
            html = markdown.markdown(
                self.text, extensions=["extra", "codehilite", "tables", "toc"]
            )

            # Sanitize HTML if bleach is available
            if HAS_BLEACH:
                html = bleach.clean(html, tags=bleach.sanitizer.ALLOWED_TAGS)

            # Convert to simple markup for Kivy Label (basic conversion)
            # This is a simplified conversion - in production would need more robust
            preview_text = self._html_to_kivy_markup(html)
            self.preview_label.text = preview_text

        except Exception as e:
            self.preview_label.text = f"Preview error: {str(e)}"

    def _html_to_kivy_markup(self, html: str) -> str:
        """
        Convert basic HTML to Kivy markup.
        This is a simplified implementation.
        """
        # Replace basic tags
        markup = html
        markup = markup.replace("<h1>", "[size=24][b]").replace(
            "</h1>", "[/b][/size]\n"
        )
        markup = markup.replace("<h2>", "[size=20][b]").replace(
            "</h2>", "[/b][/size]\n"
        )
        markup = markup.replace("<h3>", "[size=18][b]").replace(
            "</h3>", "[/b][/size]\n"
        )
        markup = markup.replace("<strong>", "[b]").replace("</strong>", "[/b]")
        markup = markup.replace("<em>", "[i]").replace("</em>", "[/i]")
        markup = markup.replace("<code>", "[font=RobotoMono][color=00FF00]").replace(
            "</code>", "[/color][/font]"
        )
        markup = markup.replace("<pre>", "[font=RobotoMono]\n").replace(
            "</pre>", "\n[/font]"
        )
        markup = markup.replace("<ul>", "").replace("</ul>", "")
        markup = markup.replace("<li>", "• ").replace("</li>", "\n")
        markup = markup.replace("<p>", "").replace("</p>", "\n\n")

        # Remove any remaining HTML tags
        import re

        markup = re.sub(r"<[^>]+>", "", markup)

        return markup

    def _toggle_preview(self):
        """Toggle preview pane visibility."""
        if self.preview_pane.disabled:
            # Show preview
            self.preview_pane.opacity = 1
            self.preview_pane.disabled = False
            self.editor_pane.size_hint_x = 0.5
            self._update_preview()
            self.toolbar.right_action_items[0] = [
                "eye-off-outline",
                lambda x: self._toggle_preview(),
            ]
        else:
            # Hide preview
            self.preview_pane.opacity = 0
            self.preview_pane.disabled = True
            self.editor_pane.size_hint_x = 1
            self.toolbar.right_action_items[0] = [
                "eye-outline",
                lambda x: self._toggle_preview(),
            ]

    def _save(self):
        """Save the document."""
        if self.on_save:
            self.on_save(self.text, self.file_path)
            self.modified = False
            self.status_label.text = "Saved"
        else:
            self._show_message("Save", "No save callback configured")

    def _export(self):
        """Export the document."""
        if self.on_export:
            self.on_export(self.text, self.file_path)
        else:
            self._show_message("Export", "No export callback configured")

    def _on_back(self):
        """Handle back button press."""
        if self.modified:
            self._show_unsaved_changes_dialog()
        elif self.on_close:
            self.on_close()

    def _show_help(self):
        """Show markdown help."""
        help_text = """# Markdown Quick Reference

## Headers
# Header 1
## Header 2
### Header 3

## Text Formatting
**bold** or __bold__
*italic* or _italic_
`inline code`

## Lists
- Item 1
- Item 2
  1. Numbered item

## Links & Images
[Link](https://example.com)
![Image](image.png)

## Code Blocks
```python
print("Hello World")
```

## Tables
| Header 1 | Header 2 |
|----------|----------|
| Cell 1   | Cell 2   |
"""
        self.text_input.text = help_text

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
                    on_release=lambda x: (dialog.dismiss(), self._close_without_save()),
                ),
                MDFlatButton(text="Cancel", on_release=lambda x: dialog.dismiss()),
                MDFlatButton(
                    text="Save",
                    on_release=lambda x: (dialog.dismiss(), self._save_and_close()),
                ),
            ],
        )
        dialog.open()

    def _close_without_save(self):
        """Close without saving."""
        if self.on_close:
            self.on_close()

    def _save_and_close(self):
        """Save and close."""
        self._save()
        if self.on_close:
            self.on_close()

    def set_text(self, text: str):
        """Set editor text."""
        self.text = text
        self.text_input.text = text
        self.modified = False

    def set_file_path(self, path: str):
        """Set file path and update title."""
        self.file_path = path
        if path:
            self.title = Path(path).name
            self.toolbar.title = self.title
        else:
            self.title = "Untitled Document"
            self.toolbar.title = self.title

    def focus(self):
        """Focus the text input."""
        self.text_input.focus = True
