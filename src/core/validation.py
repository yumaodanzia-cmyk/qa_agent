"""
Input validation utilities for security and data integrity.
"""

import re
import os
from typing import Optional, Tuple, Union
from pathlib import Path
import json


class ValidationError(Exception):
    """Raised when validation fails."""

    pass


# Constants
MAX_ID_LENGTH = 100
MAX_NAME_LENGTH = 200
MAX_TEXT_LENGTH = 10000
MAX_JSON_SIZE = 10 * 1024 * 1024  # 10 MB
ALLOWED_ID_CHARS = r"^[a-zA-Z0-9\-_\.]+$"
ALLOWED_NAME_CHARS = r"^[a-zA-Z0-9\-_\.\s\(\)]+$"
SAFE_TEXT_CHARS = r"^[\p{L}\p{N}\p{P}\p{Z}\p{S}]*$"  # Unicode letters, numbers, punctuation, symbols, spaces


def validate_id(value: str, field_name: str = "ID") -> str:
    """Validate an identifier (alphanumeric, hyphens, underscores, dots)."""
    if not value:
        raise ValidationError(f"{field_name} cannot be empty")

    if len(value) > MAX_ID_LENGTH:
        raise ValidationError(f"{field_name} too long (max {MAX_ID_LENGTH} chars)")

    if not re.match(ALLOWED_ID_CHARS, value):
        raise ValidationError(
            f"{field_name} can only contain letters, numbers, hyphens, underscores, and dots"
        )

    return value.strip()


def validate_name(value: str, field_name: str = "Name") -> str:
    """Validate a name (safe characters, reasonable length)."""
    if not value:
        raise ValidationError(f"{field_name} cannot be empty")

    if len(value) > MAX_NAME_LENGTH:
        raise ValidationError(f"{field_name} too long (max {MAX_NAME_LENGTH} chars)")

    # Allow common punctuation and spaces
    if not re.match(ALLOWED_NAME_CHARS, value, re.UNICODE):
        raise ValidationError(f"{field_name} contains invalid characters")

    return value.strip()


def validate_text(
    value: str, field_name: str = "Text", required: bool = False
) -> Optional[str]:
    """Validate free-form text with length limits."""
    if not value:
        if required:
            raise ValidationError(f"{field_name} cannot be empty")
        return None

    if len(value) > MAX_TEXT_LENGTH:
        raise ValidationError(f"{field_name} too long (max {MAX_TEXT_LENGTH} chars)")

    # Basic check for null bytes and control characters (except newline, tab)
    if re.search(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]", value):
        raise ValidationError(f"{field_name} contains invalid control characters")

    return value.strip()


def validate_file_path(path: str, allow_absolute: bool = False) -> str:
    """
    Validate file path to prevent path traversal attacks.

    Args:
        path: File path to validate
        allow_absolute: Whether absolute paths are allowed

    Returns:
        Normalized path if valid

    Raises:
        ValidationError: If path is invalid or contains traversal attempts
    """
    if not path:
        raise ValidationError("File path cannot be empty")

    # Normalize path
    try:
        normalized = os.path.normpath(path)
    except Exception as e:
        raise ValidationError(f"Invalid file path: {e}")

    # Check for path traversal attempts
    if ".." in normalized or normalized.startswith("~"):
        raise ValidationError("Path traversal attempts are not allowed")

    # Check if absolute path is allowed
    if not allow_absolute and os.path.isabs(normalized):
        raise ValidationError("Absolute paths are not allowed")

    # Check for dangerous characters (null bytes, etc.)
    if "\x00" in path:
        raise ValidationError("Null bytes in file path are not allowed")

    return normalized


def validate_git_ref(ref: str) -> str:
    """Validate a Git reference (branch name, tag, commit hash)."""
    from src.storage.git_manager import GitManager

    # Reuse GitManager's validation methods
    if not GitManager._validate_git_ref(ref):
        raise ValidationError(f"Invalid Git reference: {ref}")
    return ref


def validate_git_hash(hash_str: str) -> str:
    """Validate a Git commit hash."""
    from src.storage.git_manager import GitManager

    if not GitManager._validate_git_hash(hash_str):
        raise ValidationError(f"Invalid Git commit hash: {hash_str}")
    return hash_str


def validate_json_size(json_str: str, max_size: int = MAX_JSON_SIZE) -> str:
    """Validate JSON string size."""
    if len(json_str) > max_size:
        raise ValidationError(f"JSON too large (max {max_size} bytes)")
    return json_str


def validate_json_schema(json_str: str, schema: dict = None) -> dict:
    """
    Validate JSON against a basic schema (optional).

    Args:
        json_str: JSON string to validate
        schema: Optional schema dictionary with expected types

    Returns:
        Parsed JSON dictionary if valid

    Raises:
        ValidationError: If JSON is invalid or doesn't match schema
    """
    validate_json_size(json_str)

    try:
        data = json.loads(json_str)
    except json.JSONDecodeError as e:
        raise ValidationError(f"Invalid JSON: {e}")

    if schema:
        # Simple schema validation - in production use jsonschema library
        for key, expected_type in schema.items():
            if key in data and not isinstance(data[key], expected_type):
                raise ValidationError(
                    f"Field '{key}' must be of type {expected_type.__name__}"
                )

    return data


def validate_email(email: str) -> str:
    """Basic email validation."""
    if not email:
        return ""

    email_regex = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    if not re.match(email_regex, email):
        raise ValidationError("Invalid email address format")

    return email.strip()


def validate_url(url: str) -> str:
    """Basic URL validation."""
    if not url:
        return ""

    url_regex = r"^https?://[^\s/$.?#].[^\s]*$"
    if not re.match(url_regex, url, re.IGNORECASE):
        raise ValidationError("Invalid URL format")

    return url.strip()


def sanitize_html(text: str) -> str:
    """Basic HTML sanitization to prevent XSS."""
    if not text:
        return ""

    # Very basic - in production use a proper HTML sanitizer like bleach
    replacements = {
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#x27;",
        "&": "&amp;",
    }

    for char, entity in replacements.items():
        text = text.replace(char, entity)

    return text


# Validator functions for specific domain objects
def validate_test_plan_data(data: dict) -> dict:
    """Validate test plan data."""
    validated = {}

    # Required fields
    validated["id"] = validate_id(data.get("id", ""), "Test Plan ID")
    validated["project_name"] = validate_name(
        data.get("project_name", ""), "Project Name"
    )
    validated["version"] = validate_text(
        data.get("version", ""), "Version", required=True
    )

    # Optional fields
    validated["description"] = validate_text(data.get("description", ""), "Description")
    validated["author"] = validate_text(data.get("author", ""), "Author")

    # Status validation (must be one of allowed values)
    status = data.get("status", "draft")
    allowed_statuses = {
        "draft",
        "in_review",
        "approved",
        "active",
        "completed",
        "archived",
    }
    if status not in allowed_statuses:
        raise ValidationError(f"Invalid status: {status}")
    validated["status"] = status

    return validated


def validate_test_case_data(data: dict) -> dict:
    """Validate test case data."""
    validated = {}

    # Required fields
    validated["id"] = validate_id(data.get("id", ""), "Test Case ID")
    validated["name"] = validate_name(data.get("name", ""), "Test Case Name")

    # Optional fields
    validated["objective"] = validate_text(data.get("objective", ""), "Objective")
    validated["module"] = validate_text(data.get("module", ""), "Module")
    validated["author"] = validate_text(data.get("author", ""), "Author")

    # Status and priority validation
    status = data.get("status", "draft")
    allowed_statuses = {
        "draft",
        "ready",
        "in_progress",
        "passed",
        "failed",
        "blocked",
        "skipped",
    }
    if status not in allowed_statuses:
        raise ValidationError(f"Invalid test case status: {status}")
    validated["status"] = status

    priority = data.get("priority", "medium")
    allowed_priorities = {"low", "medium", "high", "critical"}
    if priority not in allowed_priorities:
        raise ValidationError(f"Invalid priority: {priority}")
    validated["priority"] = priority

    # Arrays
    preconditions = data.get("preconditions", [])
    if not isinstance(preconditions, list):
        raise ValidationError("Preconditions must be a list")
    validated["preconditions"] = [
        validate_text(p, "Precondition") for p in preconditions
    ]

    return validated
