"""
Test Plan model following ISTQB standards.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum


class TestPlanStatus(Enum):
    """Status of a test plan."""

    DRAFT = "draft"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    ACTIVE = "active"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class TestPlanSectionType(Enum):
    """Types of sections in a test plan."""

    INTRODUCTION = "introduction"
    TEST_ITEMS = "test_items"
    TEST_STRATEGY = "test_strategy"
    DELIVERABLES = "deliverables"
    ENVIRONMENT = "environment"
    SCHEDULE = "schedule"
    RISKS = "risks"
    APPROVALS = "approvals"


@dataclass
class TestPlanSection:
    """A section within a test plan."""

    section_type: TestPlanSectionType
    title: str
    content: str
    order: int
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_markdown(self) -> str:
        """Convert section to markdown format."""
        return f"## {self.title}\n\n{self.content}\n"

    @classmethod
    def from_markdown(
        cls, markdown_text: str, section_type: TestPlanSectionType
    ) -> "TestPlanSection":
        """Create a section from markdown text."""
        lines = markdown_text.strip().split("\n")
        if lines and lines[0].startswith("#"):
            title = lines[0].lstrip("#").strip()
            content = "\n".join(lines[1:]).strip()
        else:
            title = section_type.value.replace("_", " ").title()
            content = markdown_text.strip()

        return cls(
            section_type=section_type,
            title=title,
            content=content,
            order=list(TestPlanSectionType).index(section_type),
        )


@dataclass
class TestPlan:
    """Test Plan model following ISTQB standards."""

    # Basic information
    id: str
    project_name: str
    version: str
    description: str = ""

    # Status and metadata
    status: TestPlanStatus = TestPlanStatus.DRAFT
    author: str = ""
    created_date: datetime = field(default_factory=datetime.now)
    modified_date: datetime = field(default_factory=datetime.now)

    # Sections
    sections: List[TestPlanSection] = field(default_factory=list)

    # Relationships
    parent_plan_id: Optional[str] = None
    referenced_test_cases: List[str] = field(default_factory=list)

    # Metadata
    tags: List[str] = field(default_factory=list)
    custom_fields: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Initialize default sections if none provided."""
        if not self.sections:
            self.sections = self._create_default_sections()

    def _create_default_sections(self) -> List[TestPlanSection]:
        """Create default ISTQB-compliant sections."""
        sections = []

        default_sections = [
            (
                TestPlanSectionType.INTRODUCTION,
                "Introduction",
                "Describe the purpose, scope, and objectives of this test plan.",
            ),
            (
                TestPlanSectionType.TEST_ITEMS,
                "Test Items",
                "List the features, functions, or components to be tested.",
            ),
            (
                TestPlanSectionType.TEST_STRATEGY,
                "Test Strategy",
                "Describe the overall approach, test levels, test types, and entry/exit criteria.",
            ),
            (
                TestPlanSectionType.DELIVERABLES,
                "Test Deliverables",
                "List all documents, reports, and other items to be delivered.",
            ),
            (
                TestPlanSectionType.ENVIRONMENT,
                "Test Environment",
                "Describe hardware, software, tools, and other resources needed.",
            ),
            (
                TestPlanSectionType.SCHEDULE,
                "Schedule",
                "Provide timelines, milestones, and resource allocation.",
            ),
            (
                TestPlanSectionType.RISKS,
                "Risks and Contingencies",
                "Identify potential risks and mitigation strategies.",
            ),
            (
                TestPlanSectionType.APPROVALS,
                "Approvals",
                "List approvers and their signatures.",
            ),
        ]

        for order, (section_type, title, default_content) in enumerate(
            default_sections
        ):
            sections.append(
                TestPlanSection(
                    section_type=section_type,
                    title=title,
                    content=default_content,
                    order=order,
                )
            )

        return sections

    def to_markdown(self) -> str:
        """Convert the entire test plan to markdown format."""
        markdown_lines = [
            f"# Test Plan: {self.project_name}",
            f"**Version**: {self.version}",
            f"**Status**: {self.status.value.title()}",
            f"**Author**: {self.author}",
            f"**Created**: {self.created_date.strftime('%Y-%m-%d')}",
            f"**Last Modified**: {self.modified_date.strftime('%Y-%m-%d')}",
            "",
        ]

        # Add description if present
        if self.description:
            markdown_lines.extend(["## Description", self.description, ""])

        # Add all sections in order
        for section in sorted(self.sections, key=lambda s: s.order):
            markdown_lines.append(section.to_markdown())

        # Add referenced test cases if any
        if self.referenced_test_cases:
            markdown_lines.extend(
                [
                    "## Referenced Test Cases",
                    "",
                    *[
                        f"- {test_case_id}"
                        for test_case_id in self.referenced_test_cases
                    ],
                    "",
                ]
            )

        # Add tags if any
        if self.tags:
            markdown_lines.extend(
                ["## Tags", "", *[f"- {tag}" for tag in self.tags], ""]
            )

        return "\n".join(markdown_lines)

    @classmethod
    def from_markdown(
        cls, markdown_text: str, plan_id: str, project_name: str, version: str
    ) -> "TestPlan":
        """Create a test plan from markdown text."""
        # This is a simplified parser - in production would need more robust parsing
        lines = markdown_text.split("\n")

        # Extract metadata from header
        metadata = {}
        content_start = 0

        for i, line in enumerate(lines):
            if line.startswith("# Test Plan:"):
                # Already have project name
                pass
            elif line.startswith("**") and "**" in line:
                key_value = line.strip("*").split(":", 1)
                if len(key_value) == 2:
                    key = key_value[0].strip().lower().replace(" ", "_")
                    value = key_value[1].strip()
                    metadata[key] = value
            elif line.startswith("##"):
                content_start = i
                break

        # Parse sections (simplified)
        sections = []
        current_section = None
        current_content = []

        for line in lines[content_start:]:
            if line.startswith("## "):
                # Save previous section
                if current_section:
                    sections.append(
                        TestPlanSection(
                            section_type=TestPlanSectionType.INTRODUCTION,  # Default
                            title=current_section,
                            content="\n".join(current_content).strip(),
                            order=len(sections),
                        )
                    )

                # Start new section
                current_section = line[3:].strip()
                current_content = []
            elif current_section is not None:
                current_content.append(line)

        # Add last section
        if current_section:
            sections.append(
                TestPlanSection(
                    section_type=TestPlanSectionType.INTRODUCTION,  # Default
                    title=current_section,
                    content="\n".join(current_content).strip(),
                    order=len(sections),
                )
            )

        # Create test plan
        return cls(
            id=plan_id,
            project_name=project_name,
            version=version,
            description=metadata.get("description", ""),
            status=TestPlanStatus(metadata.get("status", "draft")),
            author=metadata.get("author", ""),
            sections=sections,
        )
