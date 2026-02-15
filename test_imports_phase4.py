#!/usr/bin/env python
"""
Test imports after Phase 4 modifications.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

print("Testing imports after Phase 4 modifications...")

# Test core modules
try:
    from src.core.models import TestPlan, TestCase, TestCaseStatus, TestCasePriority

    print("  [OK] Core models imported")
except ImportError as e:
    print(f"  [ERROR] Core models import failed: {e}")

# Test storage modules
try:
    from src.storage.sqlite_db import (
        SQLiteDatabase,
        SQLiteTestPlanRepository,
        SQLiteTestCaseRepository,
    )

    print("  [OK] Storage modules imported")
except ImportError as e:
    print(f"  [ERROR] Storage modules import failed: {e}")

# Test GUI modules
try:
    from src.gui.main_window import TestToolApp, SettingsScreen

    print("  [OK] Main window modules imported")
except ImportError as e:
    print(f"  [ERROR] Main window import failed: {e}")

try:
    from src.gui.components.data_table import DataTableComponent

    print("  [OK] DataTableComponent imported")
except ImportError as e:
    print(f"  [ERROR] DataTableComponent import failed: {e}")

try:
    from src.gui.components.test_case_form import TestCaseForm

    print("  [OK] TestCaseForm imported")
except ImportError as e:
    print(f"  [ERROR] TestCaseForm import failed: {e}")

try:
    from src.gui.components.markdown_editor import MarkdownEditor

    print("  [OK] MarkdownEditor imported")
except ImportError as e:
    print(f"  [ERROR] MarkdownEditor import failed: {e}")

# Test KivyMD imports (should work with 1.2.0)
try:
    from kivymd.app import MDApp
    from kivymd.uix.boxlayout import MDBoxLayout
    from kivymd.uix.navigationdrawer import MDNavigationDrawer
    from kivymd.uix.datatables import MDDataTable
    from kivymd.uix.dialog import MDDialog
    from kivymd.uix.button import MDFlatButton, MDRaisedButton
    from kivymd.uix.label import MDLabel
    from kivymd.uix.textfield import MDTextField
    from kivymd.uix.menu import MDDropdownMenu

    print("  [OK] KivyMD components imported")
except ImportError as e:
    print(f"  [ERROR] KivyMD import failed: {e}")

print("\nImport test completed.")
