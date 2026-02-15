import re

with open('src/gui/main_window.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Find TestCasesScreen class block
pattern = r'(class TestCasesScreen\(Screen\):.*?)(?=^class \w|^class ImportExportScreen)'
match = re.search(pattern, content, re.DOTALL | re.MULTILINE)
if not match:
    print("TestCasesScreen class not found")
    exit(1)

class_block = match.group(1)

# New _load_test_cases method
new_method = '''    def _load_test_cases(self):
        """Load and display test cases with optional search and filtering."""
        if not self.app or not hasattr(self.app, "test_case_repo"):
            print("Error: App or test case repository not available")
            return

        try:
            # Clear existing items
            self.cases_list.clear_widgets()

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
                    active_filters.append(f"Status: {self.current_filters['status'].value}")
                if self.current_filters["priority"]:
                    active_filters.append(f"Priority: {self.current_filters['priority'].value}")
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

            if not test_cases:
                # Show empty state with appropriate message
                from kivymd.uix.list import OneLineListItem

                if self.current_search_query or any(self.current_filters.values()):
                    empty_text = "No test cases found matching your criteria."
                else:
                    empty_text = "No test cases found. Create your first test case!"

                empty_item = OneLineListItem(
                    text=empty_text,
                    theme_text_color="Secondary",
                )
                self.cases_list.add_widget(empty_item)
                return

            # Add each test case to the list
            for case in test_cases:
                from kivymd.uix.list import OneLineIconListItem
                from kivymd.uix.button import MDIconButton

                item = OneLineIconListItem(
                    text=f"{case.name} ({case.id})",
                    secondary_text=f"Status: {case.status.value}, Priority: {case.priority.value}, Module: {case.module}",
                    on_release=lambda x, c=case: self._edit_test_case(c.id),
                )

                # Add icon based on status
                icon_map = {
                    "draft": "format-list-checks",
                    "ready": "format-list-checks",
                    "in_progress": "progress-clock",
                    "passed": "check-circle",
                    "failed": "close-circle",
                    "blocked": "alert-circle",
                    "skipped": "skip-next-circle",
                }

                icon = icon_map.get(case.status.value, "format-list-checks")
                item.add_widget(MDIconButton(icon=icon, theme_text_color="Primary"))

                self.cases_list.add_widget(item)

        except Exception as e:
            print(f"Error loading test cases: {e}")'''

# Replace the old _load_test_cases method
old_method_pattern = r'    def _load_test_cases\(self\):.*?        """Load and display test cases\.""".*?except Exception as e:.*?print\(f"Error loading test cases: {e}"\)'
# Use a more precise replacement: find the exact old method by its start and end
# Since regex is tricky, we can locate by line numbers but simpler: replace using the exact old method text
old_method_start = '    def _load_test_cases(self):'
old_method_end = '    def _go_back(self):'
# Extract the substring between start and end (excluding the next method)
class_block_lines = class_block.split('\n')
new_class_block_lines = []
i = 0
while i < len(class_block_lines):
    line = class_block_lines[i]
    if line.strip() == 'def _load_test_cases(self):':
        # Skip until we find the next method definition (line starting with 'def ')
        while i < len(class_block_lines) and not class_block_lines[i].strip().startswith('def _go_back(self):'):
            i += 1
        # Now insert the new method
        new_class_block_lines.append(new_method)
        # Continue without adding the old method lines
        # We need to skip the old method lines until the next method
        # But we already incremented i to the line with 'def _go_back(self):'
        # So we need to not skip that line, we'll add it in next iteration
        continue
    else:
        new_class_block_lines.append(line)
        i += 1

new_class_block = '\n'.join(new_class_block_lines)

# Replace in content
new_content = content.replace(class_block, new_class_block)

with open('src/gui/main_window.py', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("Replacement completed")
