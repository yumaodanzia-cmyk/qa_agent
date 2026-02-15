"""
SQLite database implementation for test plans and test cases.
"""

import sqlite3
import json
from datetime import datetime
from typing import List, Optional, Dict, Any
from pathlib import Path
import logging

from .repository import TestPlanRepository, TestCaseRepository
from src.core.models import (
    TestPlan,
    TestPlanStatus,
    TestPlanSection,
    TestPlanSectionType,
    TestCase,
    TestCaseStatus,
    TestCasePriority,
    TestStep,
)

from src.core.validation import (
    ValidationError,
    validate_test_plan_data,
    validate_test_case_data,
)

logger = logging.getLogger(__name__)


def _safe_json_loads(json_str: str, default=None, max_size: int = 10 * 1024 * 1024):
    """
    Safely load JSON with size and recursion limits.

    Args:
        json_str: JSON string to parse
        default: Default value if parsing fails
        max_size: Maximum allowed JSON string size in bytes

    Returns:
        Parsed JSON object or default value
    """
    if json_str is None:
        return default

    # Check size limit
    if len(json_str) > max_size:
        logger.warning(f"JSON string too large: {len(json_str)} > {max_size}")
        return default

    try:
        # Use parse_constant to prevent infinity/NaN values
        return json.loads(
            json_str,
            parse_constant=lambda x: None,  # Convert NaN/Infinity to None
        )
    except (json.JSONDecodeError, TypeError, ValueError) as e:
        logger.warning(f"Failed to parse JSON: {e}")
        return default


class SQLiteDatabase:
    """SQLite database connection manager."""

    def __init__(self, db_path: str = "test_tool.db"):
        """
        Initialize SQLite database.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.connection = None
        self.is_initialized_flag = False

    def connect(self) -> sqlite3.Connection:
        """Establish database connection."""
        if self.connection is None:
            self.connection = sqlite3.connect(
                str(self.db_path), detect_types=sqlite3.PARSE_DECLTYPES
            )
            self.connection.row_factory = sqlite3.Row
            # Enable foreign keys
            self.connection.execute("PRAGMA foreign_keys = ON")

        return self.connection

    def close(self) -> None:
        """Close database connection."""
        if self.connection:
            self.connection.close()
            self.connection = None
            self.is_initialized_flag = False

    def initialize(self) -> bool:
        """Initialize database schema."""
        try:
            conn = self.connect()
            cursor = conn.cursor()

            # Create test_plans table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS test_plans (
                    id TEXT PRIMARY KEY,
                    project_name TEXT NOT NULL,
                    version TEXT NOT NULL,
                    description TEXT,
                    status TEXT NOT NULL,
                    author TEXT,
                    created_date TIMESTAMP NOT NULL,
                    modified_date TIMESTAMP NOT NULL,
                    parent_plan_id TEXT,
                    tags_json TEXT,  -- JSON array of tags
                    custom_fields_json TEXT,  -- JSON object
                    FOREIGN KEY (parent_plan_id) REFERENCES test_plans(id)
                )
            """)

            # Create test_plan_sections table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS test_plan_sections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    plan_id TEXT NOT NULL,
                    section_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    content TEXT,
                    section_order INTEGER NOT NULL,
                    metadata_json TEXT,  -- JSON object
                    FOREIGN KEY (plan_id) REFERENCES test_plans(id) ON DELETE CASCADE,
                    UNIQUE(plan_id, section_type)
                )
            """)

            # Create test_cases table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS test_cases (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    objective TEXT,
                    module TEXT,
                    submodule TEXT,
                    feature TEXT,
                    status TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    author TEXT,
                    reviewer TEXT,
                    created_date TIMESTAMP NOT NULL,
                    modified_date TIMESTAMP NOT NULL,
                    last_executed_date TIMESTAMP,
                    expected_result TEXT,
                    actual_result TEXT,
                    test_plan_id TEXT,
                    tags_json TEXT,  -- JSON array
                    custom_fields_json TEXT,  -- JSON object
                    attachments_json TEXT,  -- JSON array
                    notes TEXT,
                    FOREIGN KEY (test_plan_id) REFERENCES test_plans(id) ON DELETE SET NULL
                )
            """)

            # Create test_case_preconditions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS test_case_preconditions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    case_id TEXT NOT NULL,
                    precondition TEXT NOT NULL,
                    precondition_order INTEGER NOT NULL,
                    FOREIGN KEY (case_id) REFERENCES test_cases(id) ON DELETE CASCADE
                )
            """)

            # Create test_case_postconditions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS test_case_postconditions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    case_id TEXT NOT NULL,
                    postcondition TEXT NOT NULL,
                    postcondition_order INTEGER NOT NULL,
                    FOREIGN KEY (case_id) REFERENCES test_cases(id) ON DELETE CASCADE
                )
            """)

            # Create test_steps table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS test_steps (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    case_id TEXT NOT NULL,
                    step_number INTEGER NOT NULL,
                    action TEXT NOT NULL,
                    expected_result TEXT NOT NULL,
                    actual_result TEXT,
                    status TEXT NOT NULL,
                    attachments_json TEXT,  -- JSON array
                    notes TEXT,
                    FOREIGN KEY (case_id) REFERENCES test_cases(id) ON DELETE CASCADE,
                    UNIQUE(case_id, step_number)
                )
            """)

            # Create test_case_requirements table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS test_case_requirements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    case_id TEXT NOT NULL,
                    requirement_id TEXT NOT NULL,
                    FOREIGN KEY (case_id) REFERENCES test_cases(id) ON DELETE CASCADE,
                    UNIQUE(case_id, requirement_id)
                )
            """)

            # Create test_case_dependencies table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS test_case_dependencies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    case_id TEXT NOT NULL,
                    depends_on_case_id TEXT NOT NULL,
                    FOREIGN KEY (case_id) REFERENCES test_cases(id) ON DELETE CASCADE,
                    FOREIGN KEY (depends_on_case_id) REFERENCES test_cases(id),
                    UNIQUE(case_id, depends_on_case_id)
                )
            """)

            # Create test_plan_references table (many-to-many between plans and cases)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS test_plan_references (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    plan_id TEXT NOT NULL,
                    case_id TEXT NOT NULL,
                    FOREIGN KEY (plan_id) REFERENCES test_plans(id) ON DELETE CASCADE,
                    FOREIGN KEY (case_id) REFERENCES test_cases(id) ON DELETE CASCADE,
                    UNIQUE(plan_id, case_id)
                )
            """)

            # Create indexes for better performance
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_test_plans_status ON test_plans(status)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_test_plans_author ON test_plans(author)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_test_cases_status ON test_cases(status)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_test_cases_priority ON test_cases(priority)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_test_cases_module ON test_cases(module)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_test_cases_test_plan_id ON test_cases(test_plan_id)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_test_steps_case_id ON test_steps(case_id)"
            )

            conn.commit()
            self.is_initialized_flag = True
            logger.info(f"Database initialized successfully at {self.db_path}")
            return True

        except sqlite3.Error as e:
            logger.error(f"Failed to initialize database: {e}")
            return False

    def is_initialized(self) -> bool:
        """Check if database is initialized."""
        return self.is_initialized_flag

    def execute_query(self, query: str, params: tuple = ()) -> sqlite3.Cursor:
        """Execute a SQL query."""
        conn = self.connect()
        return conn.execute(query, params)

    def execute_many(self, query: str, params_list: List[tuple]) -> None:
        """Execute a SQL query with multiple parameter sets."""
        conn = self.connect()
        conn.executemany(query, params_list)
        conn.commit()

    def commit(self) -> None:
        """Commit pending transactions."""
        if self.connection:
            self.connection.commit()

    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - close connection."""
        self.close()


class SQLiteTestPlanRepository(TestPlanRepository):
    """SQLite implementation of TestPlanRepository."""

    # Allowed fields for search operations to prevent SQL injection
    _ALLOWED_SEARCH_FIELDS = {
        "project_name",
        "description",
        "author",
        "status",
        "version",
    }

    def _validate_test_plan(self, test_plan: TestPlan) -> None:
        """Validate test plan data."""
        from src.core.validation import validate_test_plan_data

        # Convert test plan to dict for validation
        data = {
            "id": test_plan.id,
            "project_name": test_plan.project_name,
            "version": test_plan.version,
            "description": test_plan.description,
            "status": test_plan.status.value,
            "author": test_plan.author,
        }
        validate_test_plan_data(data)

    def __init__(self, db: SQLiteDatabase):
        self.db = db

    def initialize(self) -> bool:
        return self.db.initialize()

    def close(self) -> None:
        self.db.close()

    def is_initialized(self) -> bool:
        return self.db.is_initialized()

    def create_test_plan(self, test_plan: TestPlan) -> str:
        """Create a new test plan in database."""
        try:
            # Validate input
            self._validate_test_plan(test_plan)
            conn = self.db.connect()
            cursor = conn.cursor()

            # Insert test plan
            cursor.execute(
                """
                INSERT INTO test_plans 
                (id, project_name, version, description, status, author, 
                 created_date, modified_date, parent_plan_id, tags_json, custom_fields_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    test_plan.id,
                    test_plan.project_name,
                    test_plan.version,
                    test_plan.description,
                    test_plan.status.value,
                    test_plan.author,
                    test_plan.created_date,
                    test_plan.modified_date,
                    test_plan.parent_plan_id,
                    json.dumps(test_plan.tags),
                    json.dumps(test_plan.custom_fields),
                ),
            )

            # Insert sections
            for section in test_plan.sections:
                cursor.execute(
                    """
                    INSERT INTO test_plan_sections 
                    (plan_id, section_type, title, content, section_order, metadata_json)
                    VALUES (?, ?, ?, ?, ?, ?)
                """,
                    (
                        test_plan.id,
                        section.section_type.value,
                        section.title,
                        section.content,
                        section.order,
                        json.dumps(section.metadata),
                    ),
                )

            # Insert referenced test cases
            for case_id in test_plan.referenced_test_cases:
                cursor.execute(
                    """
                    INSERT OR IGNORE INTO test_plan_references (plan_id, case_id)
                    VALUES (?, ?)
                """,
                    (test_plan.id, case_id),
                )

            conn.commit()
            return test_plan.id

        except sqlite3.Error as e:
            logger.error(f"Failed to create test plan: {e}")
            raise

    def get_test_plan(self, plan_id: str) -> Optional[TestPlan]:
        """Retrieve a test plan by ID."""
        try:
            cursor = self.db.execute_query(
                "SELECT * FROM test_plans WHERE id = ?", (plan_id,)
            )
            plan_row = cursor.fetchone()

            if not plan_row:
                return None

            # Get sections
            cursor = self.db.execute_query(
                "SELECT * FROM test_plan_sections WHERE plan_id = ? ORDER BY section_order",
                (plan_id,),
            )
            section_rows = cursor.fetchall()

            # Get referenced test cases
            cursor = self.db.execute_query(
                "SELECT case_id FROM test_plan_references WHERE plan_id = ?", (plan_id,)
            )
            referenced_cases = [row["case_id"] for row in cursor.fetchall()]

            # Build sections
            sections = []
            for row in section_rows:
                sections.append(
                    TestPlanSection(
                        section_type=TestPlanSectionType(row["section_type"]),
                        title=row["title"],
                        content=row["content"] or "",
                        order=row["section_order"],
                        metadata=_safe_json_loads(row["metadata_json"] or "{}", {}),
                    )
                )

            # Build test plan
            return TestPlan(
                id=plan_row["id"],
                project_name=plan_row["project_name"],
                version=plan_row["version"],
                description=plan_row["description"] or "",
                status=TestPlanStatus(plan_row["status"]),
                author=plan_row["author"] or "",
                created_date=datetime.fromisoformat(plan_row["created_date"])
                if isinstance(plan_row["created_date"], str)
                else plan_row["created_date"],
                modified_date=datetime.fromisoformat(plan_row["modified_date"])
                if isinstance(plan_row["modified_date"], str)
                else plan_row["modified_date"],
                parent_plan_id=plan_row["parent_plan_id"],
                sections=sections,
                referenced_test_cases=referenced_cases,
                tags=_safe_json_loads(plan_row["tags_json"] or "[]", []),
                custom_fields=_safe_json_loads(
                    plan_row["custom_fields_json"] or "{}", {}
                ),
            )

        except (sqlite3.Error, json.JSONDecodeError) as e:
            logger.error(f"Failed to get test plan {plan_id}: {e}")
            return None

    def _fetch_test_plans_batch(self, plan_ids: List[str]) -> List[TestPlan]:
        """Fetch multiple test plans in batch using JOINs to avoid N+1 queries."""
        if not plan_ids:
            return []

        try:
            # Build placeholders for IN clause
            placeholders = ", ".join(["?"] * len(plan_ids))

            # Fetch test plan rows
            cursor = self.db.execute_query(
                f"SELECT * FROM test_plans WHERE id IN ({placeholders})",
                tuple(plan_ids),
            )
            plan_rows = cursor.fetchall()

            # Fetch sections for these plans
            cursor = self.db.execute_query(
                f"""
                SELECT * FROM test_plan_sections 
                WHERE plan_id IN ({placeholders})
                ORDER BY plan_id, section_order
                """,
                tuple(plan_ids),
            )
            section_rows = cursor.fetchall()

            # Fetch referenced test cases for these plans
            cursor = self.db.execute_query(
                f"""
                SELECT plan_id, case_id FROM test_plan_references 
                WHERE plan_id IN ({placeholders})
                ORDER BY plan_id
                """,
                tuple(plan_ids),
            )
            reference_rows = cursor.fetchall()

            # Build dictionaries for efficient grouping
            plans_by_id = {row["id"]: row for row in plan_rows}
            sections_by_plan_id = {}
            for row in section_rows:
                sections_by_plan_id.setdefault(row["plan_id"], []).append(row)
            references_by_plan_id = {}
            for row in reference_rows:
                references_by_plan_id.setdefault(row["plan_id"], []).append(
                    row["case_id"]
                )

            # Build TestPlan objects
            result = []
            for plan_id in plan_ids:
                plan_row = plans_by_id.get(plan_id)
                if not plan_row:
                    continue

                # Get sections for this plan
                section_list = sections_by_plan_id.get(plan_id, [])
                sections = []
                for row in section_list:
                    sections.append(
                        TestPlanSection(
                            section_type=TestPlanSectionType(row["section_type"]),
                            title=row["title"],
                            content=row["content"] or "",
                            order=row["section_order"],
                            metadata=_safe_json_loads(row["metadata_json"] or "{}", {}),
                        )
                    )

                # Get referenced test cases for this plan
                referenced_cases = references_by_plan_id.get(plan_id, [])

                # Build test plan
                test_plan = TestPlan(
                    id=plan_row["id"],
                    project_name=plan_row["project_name"],
                    version=plan_row["version"],
                    description=plan_row["description"] or "",
                    status=TestPlanStatus(plan_row["status"]),
                    author=plan_row["author"] or "",
                    created_date=datetime.fromisoformat(plan_row["created_date"])
                    if isinstance(plan_row["created_date"], str)
                    else plan_row["created_date"],
                    modified_date=datetime.fromisoformat(plan_row["modified_date"])
                    if isinstance(plan_row["modified_date"], str)
                    else plan_row["modified_date"],
                    parent_plan_id=plan_row["parent_plan_id"],
                    sections=sections,
                    referenced_test_cases=referenced_cases,
                    tags=_safe_json_loads(plan_row["tags_json"] or "[]", []),
                    custom_fields=_safe_json_loads(
                        plan_row["custom_fields_json"] or "{}", {}
                    ),
                )
                result.append(test_plan)

            return result

        except (sqlite3.Error, json.JSONDecodeError) as e:
            logger.error(f"Failed to fetch test plans batch: {e}")
            return []

    def update_test_plan(self, test_plan: TestPlan) -> bool:
        """Update an existing test plan."""
        try:
            # Validate input
            self._validate_test_plan(test_plan)
            conn = self.db.connect()
            cursor = conn.cursor()

            # Update test plan
            cursor.execute(
                """
                UPDATE test_plans SET
                project_name = ?, version = ?, description = ?, status = ?, author = ?,
                modified_date = ?, parent_plan_id = ?, tags_json = ?, custom_fields_json = ?
                WHERE id = ?
            """,
                (
                    test_plan.project_name,
                    test_plan.version,
                    test_plan.description,
                    test_plan.status.value,
                    test_plan.author,
                    datetime.now(),
                    test_plan.parent_plan_id,
                    json.dumps(test_plan.tags),
                    json.dumps(test_plan.custom_fields),
                    test_plan.id,
                ),
            )

            # Delete existing sections
            cursor.execute(
                "DELETE FROM test_plan_sections WHERE plan_id = ?", (test_plan.id,)
            )

            # Insert updated sections
            for section in test_plan.sections:
                cursor.execute(
                    """
                    INSERT INTO test_plan_sections 
                    (plan_id, section_type, title, content, section_order, metadata_json)
                    VALUES (?, ?, ?, ?, ?, ?)
                """,
                    (
                        test_plan.id,
                        section.section_type.value,
                        section.title,
                        section.content,
                        section.order,
                        json.dumps(section.metadata),
                    ),
                )

            # Update referenced test cases
            cursor.execute(
                "DELETE FROM test_plan_references WHERE plan_id = ?", (test_plan.id,)
            )
            for case_id in test_plan.referenced_test_cases:
                cursor.execute(
                    """
                    INSERT INTO test_plan_references (plan_id, case_id)
                    VALUES (?, ?)
                """,
                    (test_plan.id, case_id),
                )

            conn.commit()
            return cursor.rowcount > 0

        except sqlite3.Error as e:
            logger.error(f"Failed to update test plan {test_plan.id}: {e}")
            return False

    def delete_test_plan(self, plan_id: str) -> bool:
        """Delete a test plan by ID."""
        try:
            cursor = self.db.execute_query(
                "DELETE FROM test_plans WHERE id = ?", (plan_id,)
            )
            self.db.commit()
            return cursor.rowcount > 0

        except sqlite3.Error as e:
            logger.error(f"Failed to delete test plan {plan_id}: {e}")
            return False

    def list_test_plans(
        self,
        status: Optional[TestPlanStatus] = None,
        author: Optional[str] = None,
        project_name: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[TestPlan]:
        """List test plans with optional filtering."""
        try:
            query = "SELECT id FROM test_plans WHERE 1=1"
            params = []

            if status:
                query += " AND status = ?"
                params.append(status.value)

            if author:
                query += " AND author = ?"
                params.append(author)

            if project_name:
                query += " AND project_name LIKE ?"
                params.append(f"%{project_name}%")

            query += " ORDER BY modified_date DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            cursor = self.db.execute_query(query, tuple(params))
            plan_ids = [row["id"] for row in cursor.fetchall()]

            # Fetch plans in batch to avoid N+1 queries
            plans = self._fetch_test_plans_batch(plan_ids)
            return plans

        except sqlite3.Error as e:
            logger.error(f"Failed to list test plans: {e}")
            return []

    def search_test_plans(
        self, query: str, fields: List[str] = None, limit: int = 50, offset: int = 0
    ) -> List[TestPlan]:
        """Search test plans by text query."""
        if not query:
            return self.list_test_plans(limit=limit, offset=offset)

        try:
            search_terms = query.split()
            conditions = []
            params = []

            # Validate and sanitize search fields to prevent SQL injection
            if fields is None:
                fields = ["project_name", "description", "author"]
            else:
                # Filter to only allow whitelisted fields
                fields = [f for f in fields if f in self._ALLOWED_SEARCH_FIELDS]
                if not fields:  # If all fields were invalid, use defaults
                    fields = ["project_name", "description", "author"]

            for term in search_terms:
                field_conditions = []
                for field in fields:
                    field_conditions.append(f"{field} LIKE ?")
                    params.append(f"%{term}%")
                conditions.append(f"({' OR '.join(field_conditions)})")

            where_clause = " AND ".join(conditions)
            sql = f"""
                SELECT id FROM test_plans 
                WHERE {where_clause}
                ORDER BY modified_date DESC 
                LIMIT ? OFFSET ?
            """
            params.extend([limit, offset])

            cursor = self.db.execute_query(sql, tuple(params))
            plan_ids = [row["id"] for row in cursor.fetchall()]

            plans = self._fetch_test_plans_batch(plan_ids)
            return plans

        except sqlite3.Error as e:
            logger.error(f"Failed to search test plans: {e}")
            return []

    def count_test_plans(self, status: Optional[TestPlanStatus] = None) -> int:
        """Count test plans, optionally filtered by status."""
        try:
            if status:
                cursor = self.db.execute_query(
                    "SELECT COUNT(*) as count FROM test_plans WHERE status = ?",
                    (status.value,),
                )
            else:
                cursor = self.db.execute_query(
                    "SELECT COUNT(*) as count FROM test_plans"
                )

            row = cursor.fetchone()
            return row["count"] if row else 0

        except sqlite3.Error as e:
            logger.error(f"Failed to count test plans: {e}")
            return 0

    def get_test_plan_statistics(self) -> Dict[str, Any]:
        """Get statistics about test plans."""
        try:
            cursor = self.db.execute_query("""
                SELECT 
                    COUNT(*) as total,
                    COUNT(CASE WHEN status = 'draft' THEN 1 END) as draft,
                    COUNT(CASE WHEN status = 'in_review' THEN 1 END) as in_review,
                    COUNT(CASE WHEN status = 'approved' THEN 1 END) as approved,
                    COUNT(CASE WHEN status = 'active' THEN 1 END) as active,
                    COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed,
                    COUNT(CASE WHEN status = 'archived' THEN 1 END) as archived,
                    COUNT(DISTINCT author) as unique_authors,
                    MIN(created_date) as oldest_date,
                    MAX(modified_date) as latest_update
                FROM test_plans
            """)

            row = cursor.fetchone()
            return dict(row) if row else {}

        except sqlite3.Error as e:
            logger.error(f"Failed to get test plan statistics: {e}")
            return {}

    def export_test_plan(self, plan_id: str, format: str = "markdown") -> str:
        """Export a test plan to specified format."""
        plan = self.get_test_plan(plan_id)
        if not plan:
            return ""

        if format == "markdown":
            return plan.to_markdown()
        elif format == "json":
            import json as json_module

            return json_module.dumps(plan.to_dict(), indent=2, ensure_ascii=False)
        else:
            raise ValueError(f"Unsupported export format: {format}")

    def import_test_plan(self, content: str, format: str = "markdown") -> str:
        """Import a test plan from specified format."""
        # This is a simplified implementation
        # In production, would need proper parsing based on format
        try:
            if format == "markdown":
                # Parse markdown to create test plan
                # For now, create a minimal test plan
                import uuid

                plan_id = f"TP-{uuid.uuid4().hex[:8].upper()}"
                plan = TestPlan(
                    id=plan_id,
                    project_name="Imported Project",
                    version="1.0",
                    description="Imported test plan",
                    author="System",
                )
                self.create_test_plan(plan)
                return plan_id
            else:
                raise ValueError(f"Unsupported import format: {format}")

        except Exception as e:
            logger.error(f"Failed to import test plan: {e}")
            raise

    def bulk_delete_test_plans(self, plan_ids: List[str]) -> int:
        """Delete multiple test plans by IDs.

        Returns:
            Number of successfully deleted plans.
        """
        if not plan_ids:
            return 0

        try:
            conn = self.db.connect()
            cursor = conn.cursor()

            # Use parameter substitution with IN clause
            # SQLite doesn't support list parameters directly, so we need to build query
            placeholders = ",".join(["?" for _ in plan_ids])
            query = f"DELETE FROM test_plans WHERE id IN ({placeholders})"

            cursor.execute(query, plan_ids)

            # Also delete related records
            # Delete sections
            cursor.execute(
                f"DELETE FROM test_plan_sections WHERE plan_id IN ({placeholders})",
                plan_ids,
            )
            # Delete references
            cursor.execute(
                f"DELETE FROM test_plan_references WHERE plan_id IN ({placeholders})",
                plan_ids,
            )

            conn.commit()
            deleted_count = cursor.rowcount
            logger.info(f"Bulk deleted {deleted_count} test plans")
            return deleted_count

        except Exception as e:
            logger.error(f"Failed to bulk delete test plans: {e}")
            return 0

    def bulk_update_test_plan_status(
        self, plan_ids: List[str], status: TestPlanStatus
    ) -> int:
        """Update status of multiple test plans.

        Returns:
            Number of successfully updated plans.
        """
        if not plan_ids:
            return 0

        try:
            conn = self.db.connect()
            cursor = conn.cursor()

            placeholders = ",".join(["?" for _ in plan_ids])
            query = f"""
                UPDATE test_plans 
                SET status = ?, modified_date = CURRENT_TIMESTAMP 
                WHERE id IN ({placeholders})
            """

            # Status value first, then plan IDs
            params = [status.value] + plan_ids
            cursor.execute(query, params)

            conn.commit()
            updated_count = cursor.rowcount
            logger.info(
                f"Bulk updated status for {updated_count} test plans to {status.value}"
            )
            return updated_count

        except Exception as e:
            logger.error(f"Failed to bulk update test plan status: {e}")
            return 0

    def bulk_import_test_plans(self, plans: List[TestPlan]) -> List[str]:
        """Import multiple test plans at once.

        Returns:
            List of IDs of successfully imported plans.
        """
        imported_ids = []
        for plan in plans:
            try:
                # Validate first
                self._validate_test_plan(plan)

                # Check if plan already exists
                existing = self.get_test_plan(plan.id)
                if existing:
                    # Update existing
                    self.update_test_plan(plan)
                else:
                    # Create new
                    self.create_test_plan(plan)

                imported_ids.append(plan.id)

            except Exception as e:
                logger.error(f"Failed to import test plan {plan.id}: {e}")
                # Continue with other plans

        logger.info(f"Bulk imported {len(imported_ids)} test plans")
        return imported_ids


# Note: SQLiteTestCaseRepository would be implemented similarly
# Due to length constraints, implementing full TestCaseRepository here would make the file too long
# The pattern would be similar to SQLiteTestPlanRepository


class SQLiteTestCaseRepository(TestCaseRepository):
    """SQLite implementation of TestCaseRepository."""

    # Allowed fields for search operations to prevent SQL injection
    _ALLOWED_SEARCH_FIELDS = {
        "name",
        "objective",
        "module",
        "author",
        "status",
        "priority",
    }

    def _validate_test_case(self, test_case: TestCase) -> None:
        """Validate test case data."""
        from src.core.validation import validate_test_case_data

        # Convert test case to dict for validation
        data = {
            "id": test_case.id,
            "name": test_case.name,
            "objective": test_case.objective,
            "module": test_case.module,
            "status": test_case.status.value,
            "priority": test_case.priority.value,
            "author": test_case.author,
            "preconditions": test_case.preconditions,
        }
        validate_test_case_data(data)

    def __init__(self, db: SQLiteDatabase):
        self.db = db

    def initialize(self) -> bool:
        return self.db.initialize()

    def close(self) -> None:
        self.db.close()

    def is_initialized(self) -> bool:
        return self.db.is_initialized()

    def create_test_case(self, test_case: TestCase) -> str:
        """Create a new test case in database."""
        try:
            # Validate input
            self._validate_test_case(test_case)
            conn = self.db.connect()
            cursor = conn.cursor()

            # Insert test case
            cursor.execute(
                """
                INSERT INTO test_cases 
                (id, name, objective, module, submodule, feature, status, priority, author,
                 reviewer, created_date, modified_date, last_executed_date, expected_result,
                 actual_result, test_plan_id, tags_json, custom_fields_json, attachments_json, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    test_case.id,
                    test_case.name,
                    test_case.objective,
                    test_case.module,
                    test_case.submodule,
                    test_case.feature,
                    test_case.status.value,
                    test_case.priority.value,
                    test_case.author,
                    test_case.reviewer,
                    test_case.created_date,
                    test_case.modified_date,
                    test_case.last_executed_date,
                    test_case.expected_result,
                    test_case.actual_result,
                    test_case.test_plan_id,
                    json.dumps(test_case.tags),
                    json.dumps(test_case.custom_fields),
                    json.dumps(test_case.attachments),
                    test_case.notes,
                ),
            )

            # Insert preconditions
            for i, precondition in enumerate(test_case.preconditions):
                cursor.execute(
                    """
                    INSERT INTO test_case_preconditions (case_id, precondition, precondition_order)
                    VALUES (?, ?, ?)
                """,
                    (test_case.id, precondition, i),
                )

            # Insert postconditions
            for i, postcondition in enumerate(test_case.postconditions):
                cursor.execute(
                    """
                    INSERT INTO test_case_postconditions (case_id, postcondition, postcondition_order)
                    VALUES (?, ?, ?)
                """,
                    (test_case.id, postcondition, i),
                )

            # Insert test steps
            for step in test_case.test_steps:
                cursor.execute(
                    """
                    INSERT INTO test_steps 
                    (case_id, step_number, action, expected_result, actual_result, status, attachments_json, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        test_case.id,
                        step.step_number,
                        step.action,
                        step.expected_result,
                        step.actual_result,
                        step.status.value,
                        json.dumps(step.attachments),
                        step.notes,
                    ),
                )

            # Insert requirements
            for requirement_id in test_case.requirements:
                cursor.execute(
                    """
                    INSERT OR IGNORE INTO test_case_requirements (case_id, requirement_id)
                    VALUES (?, ?)
                """,
                    (test_case.id, requirement_id),
                )

            # Insert dependencies
            for depends_on_id in test_case.dependencies:
                cursor.execute(
                    """
                    INSERT OR IGNORE INTO test_case_dependencies (case_id, depends_on_case_id)
                    VALUES (?, ?)
                """,
                    (test_case.id, depends_on_id),
                )

            conn.commit()
            return test_case.id

        except sqlite3.Error as e:
            logger.error(f"Failed to create test case: {e}")
            raise

    def get_test_case(self, case_id: str) -> Optional[TestCase]:
        """Retrieve a test case by ID."""
        try:
            # Get main test case data
            cursor = self.db.execute_query(
                "SELECT * FROM test_cases WHERE id = ?", (case_id,)
            )
            case_row = cursor.fetchone()

            if not case_row:
                return None

            # Get related data
            preconditions = self._get_preconditions(case_id)
            postconditions = self._get_postconditions(case_id)
            test_steps = self._get_test_steps(case_id)
            requirements = self._get_requirements(case_id)
            dependencies = self._get_dependencies(case_id)

            # Build TestCase object
            return TestCase(
                id=case_row["id"],
                name=case_row["name"],
                objective=case_row["objective"] or "",
                module=case_row["module"] or "",
                submodule=case_row["submodule"],
                feature=case_row["feature"],
                status=TestCaseStatus(case_row["status"]),
                priority=TestCasePriority(case_row["priority"]),
                author=case_row["author"] or "",
                reviewer=case_row["reviewer"],
                created_date=datetime.fromisoformat(case_row["created_date"])
                if isinstance(case_row["created_date"], str)
                else case_row["created_date"],
                modified_date=datetime.fromisoformat(case_row["modified_date"])
                if isinstance(case_row["modified_date"], str)
                else case_row["modified_date"],
                last_executed_date=datetime.fromisoformat(
                    case_row["last_executed_date"]
                )
                if case_row["last_executed_date"]
                and isinstance(case_row["last_executed_date"], str)
                else case_row["last_executed_date"],
                preconditions=preconditions,
                postconditions=postconditions,
                test_steps=test_steps,
                expected_result=case_row["expected_result"] or "",
                actual_result=case_row["actual_result"],
                test_plan_id=case_row["test_plan_id"],
                requirements=requirements,
                dependencies=dependencies,
                tags=_safe_json_loads(case_row["tags_json"] or "[]", []),
                custom_fields=_safe_json_loads(
                    case_row["custom_fields_json"] or "{}", {}
                ),
                attachments=_safe_json_loads(case_row["attachments_json"] or "[]", []),
                notes=case_row["notes"] or "",
            )

        except (sqlite3.Error, json.JSONDecodeError) as e:
            logger.error(f"Failed to get test case {case_id}: {e}")
            return None

    def _fetch_test_cases_batch(self, case_ids: List[str]) -> List[TestCase]:
        """Fetch multiple test cases in batch to avoid N+1 queries."""
        if not case_ids:
            return []

        try:
            placeholders = ", ".join(["?"] * len(case_ids))

            # Fetch test case rows
            cursor = self.db.execute_query(
                f"SELECT * FROM test_cases WHERE id IN ({placeholders})",
                tuple(case_ids),
            )
            case_rows = cursor.fetchall()

            # Build mapping
            cases_by_id = {row["id"]: row for row in case_rows}

            # Fetch preconditions
            cursor = self.db.execute_query(
                f"""
                SELECT case_id, precondition 
                FROM test_case_preconditions 
                WHERE case_id IN ({placeholders})
                ORDER BY case_id, precondition_order
                """,
                tuple(case_ids),
            )
            precondition_rows = cursor.fetchall()
            preconditions_by_case = {}
            for row in precondition_rows:
                preconditions_by_case.setdefault(row["case_id"], []).append(
                    row["precondition"]
                )

            # Fetch postconditions
            cursor = self.db.execute_query(
                f"""
                SELECT case_id, postcondition 
                FROM test_case_postconditions 
                WHERE case_id IN ({placeholders})
                ORDER BY case_id, postcondition_order
                """,
                tuple(case_ids),
            )
            postcondition_rows = cursor.fetchall()
            postconditions_by_case = {}
            for row in postcondition_rows:
                postconditions_by_case.setdefault(row["case_id"], []).append(
                    row["postcondition"]
                )

            # Fetch test steps
            cursor = self.db.execute_query(
                f"""
                SELECT * FROM test_steps 
                WHERE case_id IN ({placeholders})
                ORDER BY case_id, step_number
                """,
                tuple(case_ids),
            )
            step_rows = cursor.fetchall()
            steps_by_case = {}
            for row in step_rows:
                steps_by_case.setdefault(row["case_id"], []).append(
                    TestStep(
                        step_number=row["step_number"],
                        action=row["action"],
                        expected_result=row["expected_result"],
                        actual_result=row["actual_result"],
                        status=TestCaseStatus(row["status"]),
                        attachments=_safe_json_loads(
                            row["attachments_json"] or "[]", []
                        ),
                        notes=row["notes"] or "",
                    )
                )

            # Fetch requirements
            cursor = self.db.execute_query(
                f"""
                SELECT case_id, requirement_id 
                FROM test_case_requirements 
                WHERE case_id IN ({placeholders})
                ORDER BY case_id
                """,
                tuple(case_ids),
            )
            requirement_rows = cursor.fetchall()
            requirements_by_case = {}
            for row in requirement_rows:
                requirements_by_case.setdefault(row["case_id"], []).append(
                    row["requirement_id"]
                )

            # Fetch dependencies
            cursor = self.db.execute_query(
                f"""
                SELECT case_id, depends_on_case_id 
                FROM test_case_dependencies 
                WHERE case_id IN ({placeholders})
                ORDER BY case_id
                """,
                tuple(case_ids),
            )
            dependency_rows = cursor.fetchall()
            dependencies_by_case = {}
            for row in dependency_rows:
                dependencies_by_case.setdefault(row["case_id"], []).append(
                    row["depends_on_case_id"]
                )

            # Build TestCase objects
            result = []
            for case_id in case_ids:
                case_row = cases_by_id.get(case_id)
                if not case_row:
                    continue

                result.append(
                    TestCase(
                        id=case_row["id"],
                        name=case_row["name"],
                        objective=case_row["objective"] or "",
                        module=case_row["module"] or "",
                        submodule=case_row["submodule"],
                        feature=case_row["feature"],
                        status=TestCaseStatus(case_row["status"]),
                        priority=TestCasePriority(case_row["priority"]),
                        author=case_row["author"] or "",
                        reviewer=case_row["reviewer"],
                        created_date=datetime.fromisoformat(case_row["created_date"])
                        if isinstance(case_row["created_date"], str)
                        else case_row["created_date"],
                        modified_date=datetime.fromisoformat(case_row["modified_date"])
                        if isinstance(case_row["modified_date"], str)
                        else case_row["modified_date"],
                        last_executed_date=datetime.fromisoformat(
                            case_row["last_executed_date"]
                        )
                        if case_row["last_executed_date"]
                        and isinstance(case_row["last_executed_date"], str)
                        else case_row["last_executed_date"],
                        preconditions=preconditions_by_case.get(case_id, []),
                        postconditions=postconditions_by_case.get(case_id, []),
                        test_steps=steps_by_case.get(case_id, []),
                        expected_result=case_row["expected_result"] or "",
                        actual_result=case_row["actual_result"],
                        test_plan_id=case_row["test_plan_id"],
                        requirements=requirements_by_case.get(case_id, []),
                        dependencies=dependencies_by_case.get(case_id, []),
                        tags=_safe_json_loads(case_row["tags_json"] or "[]", []),
                        custom_fields=_safe_json_loads(
                            case_row["custom_fields_json"] or "{}", {}
                        ),
                        attachments=_safe_json_loads(
                            case_row["attachments_json"] or "[]", []
                        ),
                        notes=case_row["notes"] or "",
                    )
                )

            return result

        except (sqlite3.Error, json.JSONDecodeError) as e:
            logger.error(f"Failed to fetch test cases batch: {e}")
            return []

    def _get_preconditions(self, case_id: str) -> List[str]:
        """Get preconditions for a test case."""
        cursor = self.db.execute_query(
            "SELECT precondition FROM test_case_preconditions WHERE case_id = ? ORDER BY precondition_order",
            (case_id,),
        )
        return [row["precondition"] for row in cursor.fetchall()]

    def _get_postconditions(self, case_id: str) -> List[str]:
        """Get postconditions for a test case."""
        cursor = self.db.execute_query(
            "SELECT postcondition FROM test_case_postconditions WHERE case_id = ? ORDER BY postcondition_order",
            (case_id,),
        )
        return [row["postcondition"] for row in cursor.fetchall()]

    def _get_test_steps(self, case_id: str) -> List[TestStep]:
        """Get test steps for a test case."""
        cursor = self.db.execute_query(
            "SELECT * FROM test_steps WHERE case_id = ? ORDER BY step_number",
            (case_id,),
        )
        steps = []
        for row in cursor.fetchall():
            steps.append(
                TestStep(
                    step_number=row["step_number"],
                    action=row["action"],
                    expected_result=row["expected_result"],
                    actual_result=row["actual_result"],
                    status=TestCaseStatus(row["status"]),
                    attachments=_safe_json_loads(row["attachments_json"] or "[]", []),
                    notes=row["notes"] or "",
                )
            )
        return steps

    def _get_requirements(self, case_id: str) -> List[str]:
        """Get requirements for a test case."""
        cursor = self.db.execute_query(
            "SELECT requirement_id FROM test_case_requirements WHERE case_id = ?",
            (case_id,),
        )
        return [row["requirement_id"] for row in cursor.fetchall()]

    def _get_dependencies(self, case_id: str) -> List[str]:
        """Get dependencies for a test case."""
        cursor = self.db.execute_query(
            "SELECT depends_on_case_id FROM test_case_dependencies WHERE case_id = ?",
            (case_id,),
        )
        return [row["depends_on_case_id"] for row in cursor.fetchall()]

    def update_test_case(self, test_case: TestCase) -> bool:
        """Update an existing test case."""
        try:
            conn = self.db.connect()
            cursor = conn.cursor()

            # Update test case
            cursor.execute(
                """
                UPDATE test_cases SET
                name = ?, objective = ?, module = ?, submodule = ?, feature = ?, status = ?, priority = ?,
                author = ?, reviewer = ?, modified_date = ?, last_executed_date = ?, expected_result = ?,
                actual_result = ?, test_plan_id = ?, tags_json = ?, custom_fields_json = ?,
                attachments_json = ?, notes = ?
                WHERE id = ?
            """,
                (
                    test_case.name,
                    test_case.objective,
                    test_case.module,
                    test_case.submodule,
                    test_case.feature,
                    test_case.status.value,
                    test_case.priority.value,
                    test_case.author,
                    test_case.reviewer,
                    datetime.now(),
                    test_case.last_executed_date,
                    test_case.expected_result,
                    test_case.actual_result,
                    test_case.test_plan_id,
                    json.dumps(test_case.tags),
                    json.dumps(test_case.custom_fields),
                    json.dumps(test_case.attachments),
                    test_case.notes,
                    test_case.id,
                ),
            )

            # Delete and reinsert related data
            cursor.execute(
                "DELETE FROM test_case_preconditions WHERE case_id = ?", (test_case.id,)
            )
            cursor.execute(
                "DELETE FROM test_case_postconditions WHERE case_id = ?",
                (test_case.id,),
            )
            cursor.execute("DELETE FROM test_steps WHERE case_id = ?", (test_case.id,))
            cursor.execute(
                "DELETE FROM test_case_requirements WHERE case_id = ?", (test_case.id,)
            )
            cursor.execute(
                "DELETE FROM test_case_dependencies WHERE case_id = ?", (test_case.id,)
            )

            # Reinsert data (similar to create_test_case)
            for i, precondition in enumerate(test_case.preconditions):
                cursor.execute(
                    """
                    INSERT INTO test_case_preconditions (case_id, precondition, precondition_order)
                    VALUES (?, ?, ?)
                """,
                    (test_case.id, precondition, i),
                )

            for i, postcondition in enumerate(test_case.postconditions):
                cursor.execute(
                    """
                    INSERT INTO test_case_postconditions (case_id, postcondition, postcondition_order)
                    VALUES (?, ?, ?)
                """,
                    (test_case.id, postcondition, i),
                )

            for step in test_case.test_steps:
                cursor.execute(
                    """
                    INSERT INTO test_steps 
                    (case_id, step_number, action, expected_result, actual_result, status, attachments_json, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        test_case.id,
                        step.step_number,
                        step.action,
                        step.expected_result,
                        step.actual_result,
                        step.status.value,
                        json.dumps(step.attachments),
                        step.notes,
                    ),
                )

            for requirement_id in test_case.requirements:
                cursor.execute(
                    """
                    INSERT OR IGNORE INTO test_case_requirements (case_id, requirement_id)
                    VALUES (?, ?)
                """,
                    (test_case.id, requirement_id),
                )

            for depends_on_id in test_case.dependencies:
                cursor.execute(
                    """
                    INSERT OR IGNORE INTO test_case_dependencies (case_id, depends_on_case_id)
                    VALUES (?, ?)
                """,
                    (test_case.id, depends_on_id),
                )

            conn.commit()
            return cursor.rowcount > 0

        except sqlite3.Error as e:
            logger.error(f"Failed to update test case {test_case.id}: {e}")
            return False

    def delete_test_case(self, case_id: str) -> bool:
        """Delete a test case by ID."""
        try:
            cursor = self.db.execute_query(
                "DELETE FROM test_cases WHERE id = ?", (case_id,)
            )
            self.db.commit()
            return cursor.rowcount > 0

        except sqlite3.Error as e:
            logger.error(f"Failed to delete test case {case_id}: {e}")
            return False

    def list_test_cases(
        self,
        test_plan_id: Optional[str] = None,
        status: Optional[TestCaseStatus] = None,
        priority: Optional[TestCasePriority] = None,
        module: Optional[str] = None,
        author: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[TestCase]:
        """List test cases with optional filtering."""
        try:
            query = "SELECT id FROM test_cases WHERE 1=1"
            params = []

            if test_plan_id:
                query += " AND test_plan_id = ?"
                params.append(test_plan_id)

            if status:
                query += " AND status = ?"
                params.append(status.value)

            if priority:
                query += " AND priority = ?"
                params.append(priority.value)

            if module:
                query += " AND module = ?"
                params.append(module)

            if author:
                query += " AND author = ?"
                params.append(author)

            query += " ORDER BY modified_date DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            cursor = self.db.execute_query(query, tuple(params))
            case_ids = [row["id"] for row in cursor.fetchall()]

            # Fetch test cases in batch to avoid N+1 queries
            cases = self._fetch_test_cases_batch(case_ids)
            return cases

        except sqlite3.Error as e:
            logger.error(f"Failed to list test cases: {e}")
            return []

    # Simplified implementations for other methods
    def search_test_cases(
        self, query: str, fields: List[str] = None, limit: int = 50, offset: int = 0
    ) -> List[TestCase]:
        """Search test cases by text query."""
        if not query:
            return self.list_test_cases(limit=limit, offset=offset)

        try:
            search_terms = query.split()
            conditions = []
            params = []

            # Validate and sanitize search fields to prevent SQL injection
            if fields is None:
                fields = ["name", "objective", "module", "author"]
            else:
                # Filter to only allow whitelisted fields
                fields = [f for f in fields if f in self._ALLOWED_SEARCH_FIELDS]
                if not fields:  # If all fields were invalid, use defaults
                    fields = ["name", "objective", "module", "author"]

            for term in search_terms:
                field_conditions = []
                for field in fields:
                    field_conditions.append(f"{field} LIKE ?")
                    params.append(f"%{term}%")
                conditions.append(f"({' OR '.join(field_conditions)})")

            where_clause = " AND ".join(conditions)
            sql = f"""
                SELECT id FROM test_cases 
                WHERE {where_clause}
                ORDER BY modified_date DESC 
                LIMIT ? OFFSET ?
            """
            params.extend([limit, offset])

            cursor = self.db.execute_query(sql, tuple(params))
            case_ids = [row["id"] for row in cursor.fetchall()]

            cases = self._fetch_test_cases_batch(case_ids)
            return cases

        except sqlite3.Error as e:
            logger.error(f"Failed to search test cases: {e}")
            return []

    def count_test_cases(
        self,
        test_plan_id: Optional[str] = None,
        status: Optional[TestCaseStatus] = None,
    ) -> int:
        """Count test cases, optionally filtered."""
        try:
            query = "SELECT COUNT(*) as count FROM test_cases WHERE 1=1"
            params = []

            if test_plan_id:
                query += " AND test_plan_id = ?"
                params.append(test_plan_id)

            if status:
                query += " AND status = ?"
                params.append(status.value)

            cursor = self.db.execute_query(query, tuple(params))
            row = cursor.fetchone()
            return row["count"] if row else 0

        except sqlite3.Error as e:
            logger.error(f"Failed to count test cases: {e}")
            return 0

    def get_test_case_statistics(
        self, test_plan_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get statistics about test cases."""
        try:
            query = """
                SELECT 
                    COUNT(*) as total,
                    COUNT(CASE WHEN status = 'draft' THEN 1 END) as draft,
                    COUNT(CASE WHEN status = 'ready_for_review' THEN 1 END) as ready_for_review,
                    COUNT(CASE WHEN status = 'in_review' THEN 1 END) as in_review,
                    COUNT(CASE WHEN status = 'approved' THEN 1 END) as approved,
                    COUNT(CASE WHEN status = 'ready_for_execution' THEN 1 END) as ready_for_execution,
                    COUNT(CASE WHEN status = 'in_progress' THEN 1 END) as in_progress,
                    COUNT(CASE WHEN status = 'passed' THEN 1 END) as passed,
                    COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed,
                    COUNT(CASE WHEN status = 'blocked' THEN 1 END) as blocked,
                    COUNT(CASE WHEN status = 'skipped' THEN 1 END) as skipped,
                    COUNT(CASE WHEN priority = 'critical' THEN 1 END) as critical,
                    COUNT(CASE WHEN priority = 'high' THEN 1 END) as high,
                    COUNT(CASE WHEN priority = 'medium' THEN 1 END) as medium,
                    COUNT(CASE WHEN priority = 'low' THEN 1 END) as low,
                    COUNT(DISTINCT author) as unique_authors,
                    COUNT(DISTINCT module) as unique_modules
                FROM test_cases
            """
            params = []

            if test_plan_id:
                query = query.replace(
                    "FROM test_cases", "FROM test_cases WHERE test_plan_id = ?"
                )
                params.append(test_plan_id)

            cursor = self.db.execute_query(query, tuple(params))
            row = cursor.fetchone()
            return dict(row) if row else {}

        except sqlite3.Error as e:
            logger.error(f"Failed to get test case statistics: {e}")
            return {}

    # Stub implementations for remaining methods
    def export_test_case(self, case_id: str, format: str = "json") -> str:
        test_case = self.get_test_case(case_id)
        if not test_case:
            return ""

        if format == "json":
            import json as json_module

            return test_case.to_json(indent=2)
        else:
            raise ValueError(f"Unsupported export format: {format}")

    def import_test_case(self, content: str, format: str = "json") -> str:
        if format == "json":
            test_case = TestCase.from_json(content)
            return self.create_test_case(test_case)
        else:
            raise ValueError(f"Unsupported import format: {format}")

    def bulk_import_test_cases(self, cases: List[TestCase]) -> List[str]:
        ids = []
        for case in cases:
            try:
                case_id = self.create_test_case(case)
                ids.append(case_id)
            except Exception as e:
                logger.error(f"Failed to import test case: {e}")
                ids.append(None)
        return ids

    def get_test_cases_by_plan(self, plan_id: str) -> List[TestCase]:
        return self.list_test_cases(test_plan_id=plan_id)

    def update_test_case_status(self, case_id: str, status: TestCaseStatus) -> bool:
        try:
            cursor = self.db.execute_query(
                "UPDATE test_cases SET status = ?, modified_date = ? WHERE id = ?",
                (status.value, datetime.now(), case_id),
            )
            self.db.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logger.error(f"Failed to update test case status: {e}")
            return False

    def add_test_case_to_plan(self, case_id: str, plan_id: str) -> bool:
        try:
            cursor = self.db.execute_query(
                "UPDATE test_cases SET test_plan_id = ? WHERE id = ?",
                (plan_id, case_id),
            )
            self.db.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logger.error(f"Failed to add test case to plan: {e}")
            return False

    def remove_test_case_from_plan(self, case_id: str, plan_id: str) -> bool:
        try:
            cursor = self.db.execute_query(
                "UPDATE test_cases SET test_plan_id = NULL WHERE id = ? AND test_plan_id = ?",
                (case_id, plan_id),
            )
            self.db.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logger.error(f"Failed to remove test case from plan: {e}")
            return False

    def bulk_delete_test_cases(self, case_ids: List[str]) -> int:
        """Delete multiple test cases by IDs.

        Returns:
            Number of successfully deleted cases.
        """
        if not case_ids:
            return 0

        try:
            conn = self.db.connect()
            cursor = conn.cursor()

            # Use parameter substitution with IN clause
            placeholders = ",".join(["?" for _ in case_ids])
            query = f"DELETE FROM test_cases WHERE id IN ({placeholders})"

            cursor.execute(query, case_ids)

            # Also delete related records
            # Delete test steps
            cursor.execute(
                f"DELETE FROM test_steps WHERE case_id IN ({placeholders})",
                case_ids,
            )
            # Delete preconditions
            cursor.execute(
                f"DELETE FROM test_case_preconditions WHERE case_id IN ({placeholders})",
                case_ids,
            )
            # Delete postconditions
            cursor.execute(
                f"DELETE FROM test_case_postconditions WHERE case_id IN ({placeholders})",
                case_ids,
            )
            # Delete requirements
            cursor.execute(
                f"DELETE FROM test_case_requirements WHERE case_id IN ({placeholders})",
                case_ids,
            )
            # Delete dependencies
            cursor.execute(
                f"DELETE FROM test_case_dependencies WHERE case_id IN ({placeholders})",
                case_ids,
            )
            # Delete references from test plans
            cursor.execute(
                f"DELETE FROM test_plan_references WHERE case_id IN ({placeholders})",
                case_ids,
            )

            conn.commit()
            deleted_count = cursor.rowcount
            logger.info(f"Bulk deleted {deleted_count} test cases")
            return deleted_count

        except Exception as e:
            logger.error(f"Failed to bulk delete test cases: {e}")
            return 0

    def bulk_update_test_case_status(
        self, case_ids: List[str], status: TestCaseStatus
    ) -> int:
        """Update status of multiple test cases.

        Returns:
            Number of successfully updated cases.
        """
        if not case_ids:
            return 0

        try:
            conn = self.db.connect()
            cursor = conn.cursor()

            placeholders = ",".join(["?" for _ in case_ids])
            query = f"""
                UPDATE test_cases 
                SET status = ?, modified_date = CURRENT_TIMESTAMP 
                WHERE id IN ({placeholders})
            """

            # Status value first, then case IDs
            params = [status.value] + case_ids
            cursor.execute(query, params)

            conn.commit()
            updated_count = cursor.rowcount
            logger.info(
                f"Bulk updated status for {updated_count} test cases to {status.value}"
            )
            return updated_count

        except Exception as e:
            logger.error(f"Failed to bulk update test case status: {e}")
            return 0
