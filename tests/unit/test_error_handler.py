"""
Tests for error handling system.
"""

import pytest
import tempfile
import os
from unittest.mock import Mock, patch

from src.core.error_handler import (
    ErrorHandler,
    AppError,
    ErrorCode,
    ErrorSeverity,
    ErrorCategory,
    ErrorContext,
)


def test_error_handler_initialization():
    """Test error handler initialization."""
    handler = ErrorHandler()

    assert handler is not None
    assert handler.error_count == 0
    assert handler.warning_count == 0
    assert handler.log_file is None


def test_error_handler_with_log_file(tmp_path):
    """Test error handler with log file."""
    log_file = tmp_path / "test_errors.log"
    handler = ErrorHandler(str(log_file))

    assert handler.log_file == str(log_file)
    assert os.path.exists(os.path.dirname(str(log_file)))


def test_app_error_creation():
    """Test AppError creation and properties."""
    context = ErrorContext("test_operation", "test_component", {"detail": "value"})
    cause = ValueError("Test cause")

    error = AppError(
        message="Test error message",
        code=ErrorCode.DB_QUERY_FAILED,
        severity=ErrorSeverity.ERROR,
        category=ErrorCategory.DATABASE,
        context=context,
        cause=cause,
        user_message="User-friendly message",
        recovery_suggestion="Try again",
    )

    assert error.message == "Test error message"
    assert error.code == ErrorCode.DB_QUERY_FAILED
    assert error.severity == ErrorSeverity.ERROR
    assert error.category == ErrorCategory.DATABASE
    assert error.context == context
    assert error.cause == cause
    assert error.user_message == "User-friendly message"
    assert error.recovery_suggestion == "Try again"
    assert error.timestamp is not None


def test_app_error_string_representation():
    """Test AppError string representation."""
    error = AppError(
        message="Test message",
        code=ErrorCode.FILE_NOT_FOUND,
        severity=ErrorSeverity.WARNING,
    )

    error_str = str(error)
    assert "[FILE_NOT_FOUND]" in error_str
    assert "Test message" in error_str
    assert "Severity: warning" in error_str


def test_app_error_with_context_string_representation():
    """Test AppError string representation with context."""
    context = ErrorContext("save_document", "MarkdownEditor", {"file": "test.md"})

    error = AppError(
        message="Failed to save",
        code=ErrorCode.FILE_WRITE_ERROR,
        context=context,
    )

    error_str = str(error)
    assert "Operation: save_document" in error_str
    assert "Component: MarkdownEditor" in error_str


def test_app_error_to_dict():
    """Test AppError to_dict method."""
    context = ErrorContext("test_op", "test_comp")
    cause = FileNotFoundError("File not found")

    error = AppError(
        message="Test error",
        code=ErrorCode.FILE_NOT_FOUND,
        context=context,
        cause=cause,
    )

    error_dict = error.to_dict()

    assert error_dict["message"] == "Test error"
    assert error_dict["code"] == "FILE_NOT_FOUND"
    assert error_dict["severity"] == "error"
    assert error_dict["category"] == "unknown"
    assert "context" in error_dict
    assert "cause" in error_dict
    assert "traceback" in error_dict
    assert "timestamp" in error_dict


def test_error_context_creation():
    """Test ErrorContext creation."""
    details = {"file": "test.txt", "mode": "write"}
    context = ErrorContext(
        operation="write_file",
        component="FileManager",
        details=details,
        user_id="user123",
        session_id="session456",
    )

    assert context.operation == "write_file"
    assert context.component == "FileManager"
    assert context.details == details
    assert context.user_id == "user123"
    assert context.session_id == "session456"
    assert context.timestamp is not None


def test_error_context_to_dict():
    """Test ErrorContext to_dict method."""
    details = {"key": "value"}
    context = ErrorContext("op", "comp", details)

    context_dict = context.to_dict()

    assert context_dict["operation"] == "op"
    assert context_dict["component"] == "comp"
    assert context_dict["details"] == details
    assert "timestamp" in context_dict


def test_handle_app_error():
    """Test handling an AppError."""
    handler = ErrorHandler()

    error = AppError(
        message="Database connection failed",
        code=ErrorCode.DB_CONNECTION_FAILED,
        severity=ErrorSeverity.ERROR,
        user_message="Cannot connect to database",
        recovery_suggestion="Check database configuration",
    )

    result = handler.handle_error(error)

    assert result["title"] == "Error"
    assert result["message"] == "Cannot connect to database"
    assert result["recovery"] == "Check database configuration"
    assert result["severity"] == "error"
    assert result["code"] == "DB_CONNECTION_FAILED"
    assert result["show_to_user"] is True
    assert result["error"] == error

    # Error count should be incremented
    assert handler.error_count == 1
    assert handler.warning_count == 0


def test_handle_generic_exception():
    """Test handling a generic exception."""
    handler = ErrorHandler()

    original_error = ValueError("Invalid value")
    result = handler.handle_error(original_error)

    assert result["title"] == "Error"
    assert "invalid value" in result["message"].lower()
    assert result["recovery"] is not None
    assert result["code"] == "VALIDATION_FAILED"
    assert result["severity"] == "warning"  # ValueError is mapped to WARNING

    # Warning count should be incremented (ValueError -> WARNING)
    assert handler.error_count == 0
    assert handler.warning_count == 1


def test_handle_sqlite_error():
    """Test handling SQLite error."""
    handler = ErrorHandler()

    # Mock sqlite3.Error
    class MockSQLError(Exception):
        pass

    mock_sql_error = MockSQLError("database is locked")

    # Patch the mapping logic
    with patch("src.core.error_handler.type") as mock_type:
        mock_type.return_value.__name__ = "sqlite3.Error"

        result = handler.handle_error(mock_sql_error)

        assert result["code"] == "DB_QUERY_FAILED"
        assert result["category"] == "database"
        assert result["severity"] == "error"

        # Error count should be incremented
        assert handler.error_count == 1


def test_handle_file_not_found_error():
    """Test handling FileNotFoundError."""
    handler = ErrorHandler()

    file_error = FileNotFoundError("No such file or directory: test.txt")
    result = handler.handle_error(file_error)

    assert result["code"] == "FILE_NOT_FOUND"
    assert result["category"] == "file_io"
    assert "file could not be found" in result["message"].lower()


def test_handle_permission_error():
    """Test handling PermissionError."""
    handler = ErrorHandler()

    perm_error = PermissionError("Permission denied")
    result = handler.handle_error(perm_error)

    assert result["code"] == "FILE_PERMISSION_DENIED"
    assert result["category"] == "permission"
    assert "permission to access" in result["message"].lower()


def test_handle_timeout_error():
    """Test handling TimeoutError."""
    handler = ErrorHandler()

    timeout_error = TimeoutError("Operation timed out")
    result = handler.handle_error(timeout_error)

    assert result["code"] == "OPERATION_TIMEOUT"
    assert result["category"] == "network"
    assert "took too long" in result["message"].lower()


def test_handle_with_context():
    """Test handling error with context."""
    handler = ErrorHandler()

    context = ErrorContext(
        operation="save_test_plan",
        component="TestPlanEditor",
        details={"plan_id": "TP-001", "file": "plan.md"},
    )

    error = ValueError("Invalid status value")
    result = handler.handle_error(error, context)

    assert result["error"].context == context
    assert "context" in result["error"].to_dict()


def test_handle_without_showing_to_user():
    """Test handling error without showing to user."""
    handler = ErrorHandler()

    error = ValueError("Test error")
    result = handler.handle_error(error, show_to_user=False)

    assert result["show_to_user"] is False


def test_error_statistics():
    """Test error statistics tracking."""
    handler = ErrorHandler()

    # Initially zero
    stats = handler.get_statistics()
    assert stats["total_errors"] == 0
    assert stats["total_warnings"] == 0

    # Handle an error
    error = AppError("Test", ErrorCode.OPERATION_FAILED, severity=ErrorSeverity.ERROR)
    handler.handle_error(error)

    stats = handler.get_statistics()
    assert stats["total_errors"] == 1
    assert stats["total_warnings"] == 0

    # Handle a warning
    warning = AppError(
        "Warning", ErrorCode.VALIDATION_FAILED, severity=ErrorSeverity.WARNING
    )
    handler.handle_error(warning)

    stats = handler.get_statistics()
    assert stats["total_errors"] == 1
    assert stats["total_warnings"] == 1

    # Reset statistics
    handler.reset_statistics()
    stats = handler.get_statistics()
    assert stats["total_errors"] == 0
    assert stats["total_warnings"] == 0


def test_create_context_helper():
    """Test create_context helper method."""
    handler = ErrorHandler()

    context = handler.create_context(
        operation="export_data",
        component="ExportManager",
        format="JSON",
        destination="/path/to/file.json",
    )

    assert context.operation == "export_data"
    assert context.component == "ExportManager"
    assert context.details["format"] == "JSON"
    assert context.details["destination"] == "/path/to/file.json"


def test_global_error_handler_functions():
    """Test global error handler convenience functions."""
    from src.core.error_handler import handle_error as global_handle_error
    from src.core.error_handler import create_context as global_create_context
    from src.core.error_handler import get_error_handler

    # Test create_context
    context = global_create_context("test_op", "test_comp", key="value")
    assert context.operation == "test_op"
    assert context.component == "test_comp"
    assert context.details["key"] == "value"

    # Test handle_error
    test_error = ValueError("Test")
    result = global_handle_error(test_error, context)

    assert result is not None
    assert result["error"].context == context

    # Verify handler was created
    handler = get_error_handler()
    assert handler is not None


@patch("logging.FileHandler")
def test_log_file_creation(mock_file_handler, tmp_path):
    """Test log file creation."""
    log_file = tmp_path / "app_errors.log"

    # Create handler with log file
    handler = ErrorHandler(str(log_file))

    # File handler should be created
    assert mock_file_handler.called

    # Log directory should exist
    assert os.path.exists(tmp_path)


def test_error_severity_mapping():
    """Test error severity to title mapping."""
    handler = ErrorHandler()

    test_cases = [
        (ErrorSeverity.CRITICAL, "Critical Error"),
        (ErrorSeverity.ERROR, "Error"),
        (ErrorSeverity.WARNING, "Warning"),
        (ErrorSeverity.INFO, "Information"),
    ]

    for severity, expected_title in test_cases:
        error = AppError("Test", ErrorCode.OPERATION_FAILED, severity=severity)
        result = handler.handle_error(error)
        assert result["title"] == expected_title


def test_error_conversion_for_unknown_exception():
    """Test conversion of unknown exception types."""
    handler = ErrorHandler()

    class CustomException(Exception):
        pass

    custom_error = CustomException("Custom error message")
    result = handler.handle_error(custom_error)

    # Should convert to generic AppError
    assert result["code"] == "OPERATION_FAILED"
    assert result["category"] == "unknown"
    assert "unexpected error" in result["message"].lower()
