#!/usr/bin/env python3
"""
Main entry point for the Test Plan & Test Case Manager application.
"""

import sys
import os

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))


def main():
    """Application entry point."""
    try:
        # Initialize application
        from gui.main_window import TestToolApp

        # Run the application
        app = TestToolApp()
        app.run()

    except ImportError as e:
        print(f"Error importing required modules: {e}")
        print("Please make sure all dependencies are installed.")
        print("Run: pip install -r requirements.txt")
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
