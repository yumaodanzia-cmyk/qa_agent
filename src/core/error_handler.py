"""
Unified error handling for Test Plan & Test Case Manager.
"""

import logging
import traceback
from typing import Optional, Any, Dict, Union
from enum import Enum
from datetime import datetime
import os


class ErrorSeverity(Enum):
    """Severity levels for errors."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ErrorCategory(Enum):
    """Categories of errors."""

    DATABASE = "database"
    FILE_IO = "file_io"
    NETWORK = "network"
    VALIDATION = "validation"
    PERMISSION = "permission"
    CONFIGURATION = "configuration"
    UNKNOWN = "unknown"


class ErrorCode(Enum):
    """Standard error codes."""

    # Database errors (1000-1999)
    DB_CONNECTION_FAILED = 1000
    DB_QUERY_FAILED = 1001
    DB_RECORD_NOT_FOUND = 1002
    DB_CONSTRAINT_VIOLATION = 1003
    DB_TRANSACTION_FAILED = 1004

    # File I/O errors (2000-2999)
    FILE_NOT_FOUND = 2000
    FILE_PERMISSION_DENIED = 2001
    FILE_READ_ERROR = 2002
    FILE_WRITE_ERROR = 2003
    FILE_PARSE_ERROR = 2004
    FILE_FORMAT_INVALID = 2005

    # Validation errors (3000-3999)
    VALIDATION_FAILED = 3000
    REQUIRED_FIELD_MISSING = 3001
    INVALID_FORMAT = 3002
    VALUE_OUT_OF_RANGE = 3003
    DUPLICATE_RECORD = 3004

    # Network errors (4000-4999)
    NETWORK_TIMEOUT = 4000
    NETWORK_CONNECTION_FAILED = 4001
    API_ERROR = 4002

    # Permission errors (5000-5999)
    PERMISSION_DENIED = 5000
    AUTHENTICATION_FAILED = 5001
    AUTHORIZATION_FAILED = 5002

    # Configuration errors (6000-6999)
    CONFIG_MISSING = 6000
    CONFIG_INVALID = 6001

    # Application errors (7000-7999)
    OPERATION_FAILED = 7000
    RESOURCE_BUSY = 7001
    OPERATION_TIMEOUT = 7002


class ErrorContext:
    """Context information for an error."""

    def __init__(
        self,
        operation: str,
        component: str,
        details: Optional[Dict[str, Any]] = None,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ):
        self.operation = operation
        self.component = component
        self.details = details or {}
        self.user_id = user_id
        self.session_id = session_id
        self.timestamp = datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        """Convert context to dictionary."""
        return {
            "operation": self.operation,
            "component": self.component,
            "details": self.details,
            "user_id": self.user_id,
            "session_id": self.session_id,
            "timestamp": self.timestamp.isoformat(),
        }


class AppError(Exception):
    """Application-specific error with rich context."""

    def __init__(
        self,
        message: str,
        code: ErrorCode,
        severity: ErrorSeverity = ErrorSeverity.ERROR,
        category: ErrorCategory = ErrorCategory.UNKNOWN,
        context: Optional[ErrorContext] = None,
        cause: Optional[Exception] = None,
        user_message: Optional[str] = None,
        recovery_suggestion: Optional[str] = None,
    ):
        super().__init__(message)
        self.message = message
        self.code = code
        self.severity = severity
        self.category = category
        self.context = context
        self.cause = cause
        self.user_message = user_message or message
        self.recovery_suggestion = recovery_suggestion
        self.timestamp = datetime.now()

    def __str__(self) -> str:
        """String representation with context."""
        parts = [
            f"[{self.code.name}] {self.message}",
            f"Severity: {self.severity.value}",
            f"Category: {self.category.value}",
        ]

        if self.context:
            parts.append(f"Operation: {self.context.operation}")
            parts.append(f"Component: {self.context.component}")

        if self.cause:
            parts.append(f"Caused by: {type(self.cause).__name__}: {str(self.cause)}")

        if self.recovery_suggestion:
            parts.append(f"Recovery: {self.recovery_suggestion}")

        return "\n".join(parts)

    def to_dict(self) -> Dict[str, Any]:
        """Convert error to dictionary for logging or serialization."""
        result = {
            "message": self.message,
            "code": self.code.name,
            "severity": self.severity.value,
            "category": self.category.value,
            "user_message": self.user_message,
            "recovery_suggestion": self.recovery_suggestion,
            "timestamp": self.timestamp.isoformat(),
        }

        if self.context:
            result["context"] = self.context.to_dict()

        if self.cause:
            result["cause"] = {
                "type": type(self.cause).__name__,
                "message": str(self.cause),
                "traceback": traceback.format_exception(
                    type(self.cause), self.cause, self.cause.__traceback__
                )
                if self.cause.__traceback__
                else None,
            }

        result["traceback"] = traceback.format_exception(
            type(self), self, self.__traceback__
        )

        return result


class ErrorHandler:
    """
    Centralized error handler for the application.

    Responsibilities:
    1. Log errors with consistent format
    2. Convert exceptions to user-friendly messages
    3. Provide recovery suggestions
    4. Track error statistics
    5. Write errors to log file
    """

    def __init__(self, log_file: Optional[str] = None):
        self.logger = logging.getLogger("TestTool.ErrorHandler")
        self.error_count = 0
        self.warning_count = 0
        self.log_file = log_file

        # Configure logging
        self._setup_logging()

    def _setup_logging(self):
        """Setup logging configuration."""
        # Create logs directory if it doesn't exist
        if self.log_file:
            log_dir = os.path.dirname(self.log_file)
            if log_dir and not os.path.exists(log_dir):
                os.makedirs(log_dir, exist_ok=True)

        # Configure root logger
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            handlers=[],
        )

        # Add console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.WARNING)
        console_formatter = logging.Formatter("%(levelname)s - %(message)s")
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)

        # Add file handler if log file specified
        if self.log_file:
            file_handler = logging.FileHandler(self.log_file, encoding="utf-8")
            file_handler.setLevel(logging.INFO)
            file_formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            )
            file_handler.setFormatter(file_formatter)
            self.logger.addHandler(file_handler)

    def handle_error(
        self,
        error: Union[Exception, AppError],
        context: Optional[ErrorContext] = None,
        show_to_user: bool = True,
    ) -> Dict[str, Any]:
        """
        Handle an error.

        Args:
            error: The exception to handle
            context: Additional context information
            show_to_user: Whether to show error to user (for GUI)

        Returns:
            Dictionary with error information for GUI display
        """
        # Convert to AppError if needed
        if not isinstance(error, AppError):
            error = self._convert_to_app_error(error, context)

        # Update counts
        if (
            error.severity == ErrorSeverity.ERROR
            or error.severity == ErrorSeverity.CRITICAL
        ):
            self.error_count += 1
        elif error.severity == ErrorSeverity.WARNING:
            self.warning_count += 1

        # Log the error
        self._log_error(error)

        # Return information for GUI
        return {
            "title": self._get_error_title(error),
            "message": error.user_message,
            "recovery": error.recovery_suggestion,
            "severity": error.severity.value,
            "code": error.code.name,
            "show_to_user": show_to_user,
            "error": error,
        }

    def _convert_to_app_error(
        self,
        error: Exception,
        context: Optional[ErrorContext] = None,
    ) -> AppError:
        """Convert a generic exception to AppError."""
        # Map common exception types
        error_type = type(error).__name__

        if error_type == "sqlite3.Error":
            return AppError(
                message=f"Database error: {str(error)}",
                code=ErrorCode.DB_QUERY_FAILED,
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.DATABASE,
                context=context,
                cause=error,
                user_message="A database operation failed. Please check your data and try again.",
                recovery_suggestion="Verify database connection and ensure data is valid.",
            )

        elif error_type == "FileNotFoundError":
            return AppError(
                message=f"File not found: {str(error)}",
                code=ErrorCode.FILE_NOT_FOUND,
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.FILE_IO,
                context=context,
                cause=error,
                user_message="The requested file could not be found.",
                recovery_suggestion="Check the file path and ensure the file exists.",
            )

        elif error_type == "PermissionError":
            return AppError(
                message=f"Permission denied: {str(error)}",
                code=ErrorCode.FILE_PERMISSION_DENIED,
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.PERMISSION,
                context=context,
                cause=error,
                user_message="You don't have permission to access this resource.",
                recovery_suggestion="Check file permissions or run as administrator if needed.",
            )

        elif error_type == "ValueError":
            return AppError(
                message=f"Invalid value: {str(error)}",
                code=ErrorCode.VALIDATION_FAILED,
                severity=ErrorSeverity.WARNING,
                category=ErrorCategory.VALIDATION,
                context=context,
                cause=error,
                user_message="The provided data is invalid.",
                recovery_suggestion="Please check your input and try again.",
            )

        elif error_type == "KeyError":
            return AppError(
                message=f"Missing key: {str(error)}",
                code=ErrorCode.REQUIRED_FIELD_MISSING,
                severity=ErrorSeverity.WARNING,
                category=ErrorCategory.VALIDATION,
                context=context,
                cause=error,
                user_message="Required information is missing.",
                recovery_suggestion="Please provide all required fields.",
            )

        elif error_type == "TimeoutError":
            return AppError(
                message=f"Operation timed out: {str(error)}",
                code=ErrorCode.OPERATION_TIMEOUT,
                severity=ErrorSeverity.WARNING,
                category=ErrorCategory.NETWORK,
                context=context,
                cause=error,
                user_message="The operation took too long to complete.",
                recovery_suggestion="Please try again later or check your network connection.",
            )

        # Default conversion
        return AppError(
            message=str(error) or "An unknown error occurred",
            code=ErrorCode.OPERATION_FAILED,
            severity=ErrorSeverity.ERROR,
            category=ErrorCategory.UNKNOWN,
            context=context,
            cause=error,
            user_message="An unexpected error occurred.",
            recovery_suggestion="Please try again. If the problem persists, contact support.",
        )

    def _log_error(self, error: AppError):
        """Log error with appropriate level."""
        log_message = str(error)

        if error.severity == ErrorSeverity.CRITICAL:
            self.logger.critical(log_message, exc_info=error.cause)
        elif error.severity == ErrorSeverity.ERROR:
            self.logger.error(log_message, exc_info=error.cause)
        elif error.severity == ErrorSeverity.WARNING:
            self.logger.warning(log_message)
        else:
            self.logger.info(log_message)

    def _get_error_title(self, error: AppError) -> str:
        """Get user-friendly error title."""
        severity_titles = {
            ErrorSeverity.CRITICAL: "Critical Error",
            ErrorSeverity.ERROR: "Error",
            ErrorSeverity.WARNING: "Warning",
            ErrorSeverity.INFO: "Information",
        }

        return severity_titles.get(error.severity, "Error")

    def create_context(
        self,
        operation: str,
        component: str,
        **details,
    ) -> ErrorContext:
        """Helper to create error context."""
        return ErrorContext(operation, component, details)

    def get_statistics(self) -> Dict[str, int]:
        """Get error statistics."""
        return {
            "total_errors": self.error_count,
            "total_warnings": self.warning_count,
        }

    def reset_statistics(self):
        """Reset error counters."""
        self.error_count = 0
        self.warning_count = 0


# Global error handler instance
_error_handler: Optional[ErrorHandler] = None


def get_error_handler() -> ErrorHandler:
    """Get or create global error handler instance."""
    global _error_handler
    if _error_handler is None:
        # Default log file in data directory
        log_file = os.path.join("data", "error.log")
        _error_handler = ErrorHandler(log_file)
    return _error_handler


def set_error_handler(handler: ErrorHandler):
    """Set global error handler instance."""
    global _error_handler
    _error_handler = handler


# Convenience functions
def handle_error(
    error: Exception, context: Optional[ErrorContext] = None, **kwargs
) -> Dict[str, Any]:
    """Handle error using global error handler."""
    return get_error_handler().handle_error(error, context, **kwargs)


def create_context(operation: str, component: str, **details) -> ErrorContext:
    """Create error context using global error handler."""
    return get_error_handler().create_context(operation, component, **details)
