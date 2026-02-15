"""
Unit tests for TestPlan model.
"""

import pytest
from datetime import datetime
from src.core.models import (
    TestPlan,
    TestPlanStatus,
    TestPlanSection,
    TestPlanSectionType,
)


def test_test_plan_creation():
    """Test basic TestPlan creation."""
    plan = TestPlan(
        id="TP-001",
        project_name="Test Project",
        version="1.0",
        description="Test description",
        status=TestPlanStatus.DRAFT,
        author="John Doe",
    )

    assert plan.id == "TP-001"
    assert plan.project_name == "Test Project"
    assert plan.version == "1.0"
    assert plan.description == "Test description"
    assert plan.status == TestPlanStatus.DRAFT
    assert plan.author == "John Doe"
    assert isinstance(plan.created_date, datetime)
    assert isinstance(plan.modified_date, datetime)
    assert plan.sections  # Default sections should be created
    assert len(plan.sections) == 8  # 8 default ISTQB sections


def test_test_plan_default_sections():
    """Test that default sections are created correctly."""
    plan = TestPlan(id="TP-002", project_name="P", version="1.0")

    section_types = {s.section_type for s in plan.sections}
    expected_types = set(TestPlanSectionType)
    assert section_types == expected_types

    # Check ordering
    orders = [s.order for s in plan.sections]
    assert orders == list(range(8))


def test_test_plan_to_markdown():
    """Test conversion to markdown."""
    plan = TestPlan(
        id="TP-003",
        project_name="Markdown Test",
        version="2.0",
        status=TestPlanStatus.APPROVED,
        author="Alice",
    )

    markdown = plan.to_markdown()
    assert "# Test Plan: Markdown Test" in markdown
    assert "**Version**: 2.0" in markdown
    assert "**Status**: Approved" in markdown
    assert "**Author**: Alice" in markdown

    # Check section headers
    assert "## Introduction" in markdown
    assert "## Test Items" in markdown


def test_test_plan_from_markdown():
    """Test creating test plan from markdown (basic)."""
    markdown_text = """# Test Plan: Parsed Project
**Version**: 3.0
**Status**: active
**Author**: Bob

## Introduction
This is the intro.

## Test Items
List of items.
"""

    plan = TestPlan.from_markdown(
        markdown_text,
        plan_id="TP-004",
        project_name="Parsed Project",
        version="3.0",
    )

    assert plan.id == "TP-004"
    assert plan.project_name == "Parsed Project"
    assert plan.version == "3.0"
    assert plan.status == TestPlanStatus.ACTIVE
    assert plan.author == "Bob"
    assert len(plan.sections) == 2
    assert plan.sections[0].title == "Introduction"
    assert plan.sections[0].content == "This is the intro."
    assert plan.sections[1].title == "Test Items"
    assert plan.sections[1].content == "List of items."


def test_test_plan_section_to_markdown():
    """Test TestPlanSection to_markdown method."""
    section = TestPlanSection(
        section_type=TestPlanSectionType.INTRODUCTION,
        title="Introduction",
        content="This is the introduction.",
        order=0,
    )

    markdown = section.to_markdown()
    assert markdown == "## Introduction\n\nThis is the introduction.\n"


def test_test_plan_referenced_cases():
    """Test referenced test cases handling."""
    plan = TestPlan(
        id="TP-005",
        project_name="Ref Test",
        version="1.0",
        referenced_test_cases=["TC-001", "TC-002"],
    )

    assert plan.referenced_test_cases == ["TC-001", "TC-002"]
    markdown = plan.to_markdown()
    assert "## Referenced Test Cases" in markdown
    assert "- TC-001" in markdown
    assert "- TC-002" in markdown


def test_test_plan_tags():
    """Test tags handling."""
    plan = TestPlan(
        id="TP-006",
        project_name="Tag Test",
        version="1.0",
        tags=["unit", "integration", "ui"],
    )

    assert plan.tags == ["unit", "integration", "ui"]
    markdown = plan.to_markdown()
    assert "## Tags" in markdown
    assert "- unit" in markdown
    assert "- integration" in markdown
    assert "- ui" in markdown


if __name__ == "__main__":
    pytest.main([__file__])
