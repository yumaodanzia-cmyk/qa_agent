"""
Git version control manager for tracking changes to test plans and test cases.
"""

import os
import json
import re
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
import logging

try:
    import git
    from git import Repo, Commit

    GIT_AVAILABLE = True
except ImportError:
    GIT_AVAILABLE = False
    git = None
    Repo = None
    Commit = None

logger = logging.getLogger(__name__)


class GitManager:
    """Manages Git version control for test artifacts."""

    def __init__(self, repo_path: str = ".", auto_init: bool = True):
        """
        Initialize Git manager.

        Args:
            repo_path: Path to Git repository (or where to create one)
            auto_init: Automatically initialize Git repository if not exists
        """
        self.repo_path = Path(repo_path).absolute()
        self.repo: Optional[Repo] = None

        if not GIT_AVAILABLE:
            logger.warning("gitpython not available. Git features will be disabled.")
            return

        try:
            if (self.repo_path / ".git").exists():
                self.repo = Repo(self.repo_path)
                logger.info(f"Git repository loaded from {self.repo_path}")
            elif auto_init:
                self.initialize_repository()
            else:
                logger.info(f"No Git repository found at {self.repo_path}")

        except Exception as e:
            logger.error(f"Failed to initialize Git manager: {e}")

    @staticmethod
    def _validate_git_hash(hash_str: str) -> bool:
        """
        Validate Git commit hash format.

        Args:
            hash_str: Git commit hash to validate

        Returns:
            True if valid, False otherwise
        """
        # Git commit hash: 7-40 hex characters (short or full hash)
        return bool(re.match(r"^[a-fA-F0-9]{7,40}$", hash_str))

    @staticmethod
    def _safe_filename(filename: str) -> str:
        """
        Generate safe filename by removing path traversal characters.

        Args:
            filename: Original filename

        Returns:
            Safe filename without path traversal characters

        Raises:
            ValueError: If filename is empty or contains only invalid characters
        """
        if not filename:
            raise ValueError("Filename cannot be empty")

        # Remove path traversal characters and directory separators
        safe_name = filename.replace("..", "").replace("/", "").replace("\\", "")

        # Allow only alphanumeric, underscore, hyphen, and dot
        safe_name = re.sub(r"[^\w\-\.]", "_", safe_name)

        # Ensure filename is not empty after sanitization
        if not safe_name:
            raise ValueError(f"Filename '{filename}' contains only invalid characters")

        return safe_name

    @staticmethod
    def _validate_git_ref(ref: str) -> bool:
        """
        Validate Git reference (commit hash, branch name, or tag).

        Args:
            ref: Git reference to validate

        Returns:
            True if valid, False otherwise
        """
        if not ref:
            return False

        # Git commit hash: 7-40 hex characters
        if re.match(r"^[a-fA-F0-9]{7,40}$", ref):
            return True

        # Branch/tag name: alphanumeric, underscore, hyphen, slash, dot
        # Also allow @{...} for reflogs and other special refs
        if re.match(r"^[a-zA-Z0-9_\-\.\/@\{\}]+$", ref):
            # Additional checks for safety
            if ".." in ref:  # Range syntax is allowed in some contexts
                # Ensure it's a valid range pattern like HEAD..main or abc123..def456
                parts = ref.split("..", 1)
                return all(GitManager._validate_git_ref(part) for part in parts)
            return True

        return False

    def is_available(self) -> bool:
        """Check if Git is available and repository is initialized."""
        return GIT_AVAILABLE and self.repo is not None

    def initialize_repository(self) -> bool:
        """Initialize a new Git repository."""
        try:
            self.repo = Repo.init(self.repo_path)

            # Create .gitignore if not exists
            gitignore_path = self.repo_path / ".gitignore"
            if not gitignore_path.exists():
                gitignore_content = """# Python
__pycache__/
*.py[cod]
*.so
.Python
build/
dist/
*.egg-info/

# Database
*.db
*.sqlite
*.sqlite3

# Logs
*.log
logs/

# Application data
*.cache
data/export/
temp/

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db
"""
                gitignore_path.write_text(gitignore_content)
                self.repo.index.add([".gitignore"])
                self.repo.index.commit("Initial commit with .gitignore")

            logger.info(f"Git repository initialized at {self.repo_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to initialize Git repository: {e}")
            return False

    def commit_changes(
        self, message: str, author: str = None, files: List[str] = None
    ) -> Optional[str]:
        """
        Commit changes to the repository.

        Args:
            message: Commit message
            author: Author name and email (format: "Name <email>")
            files: Specific files to commit (None for all changes)

        Returns:
            Commit hash if successful, None otherwise
        """
        if not self.is_available():
            logger.warning("Git not available. Skipping commit.")
            return None

        try:
            # Stage changes
            if files:
                self.repo.index.add(files)
            else:
                self.repo.index.add("*")

            # Check if there are changes to commit
            if not self.repo.index.diff("HEAD"):
                logger.info("No changes to commit")
                return None

            # Create commit
            commit_kwargs = {}
            if author:
                commit_kwargs["author"] = author
                commit_kwargs["committer"] = author

            commit = self.repo.index.commit(message, **commit_kwargs)
            logger.info(f"Committed changes: {commit.hexsha[:8]} - {message}")
            return commit.hexsha

        except Exception as e:
            logger.error(f"Failed to commit changes: {e}")
            return None

    def get_status(self) -> Dict[str, List[str]]:
        """Get current repository status."""
        if not self.is_available():
            return {"error": ["Git not available"]}

        try:
            status = {
                "modified": [],
                "added": [],
                "deleted": [],
                "untracked": [],
                "staged": [],
            }

            # Get git status
            git_status = self.repo.git.status("--porcelain")

            for line in git_status.split("\n"):
                if not line.strip():
                    continue

                status_code = line[:2]
                filename = line[3:].strip()

                if status_code == " M":  # Modified
                    status["modified"].append(filename)
                elif (
                    status_code == "A " or status_code == "M "
                ):  # Added/Modified in index
                    status["staged"].append(filename)
                elif status_code == " D":  # Deleted
                    status["deleted"].append(filename)
                elif status_code == "??":  # Untracked
                    status["untracked"].append(filename)
                elif status_code == "AM":  # Added then modified
                    status["staged"].append(filename)
                    status["modified"].append(filename)

            return status

        except Exception as e:
            logger.error(f"Failed to get Git status: {e}")
            return {"error": [str(e)]}

    def get_history(self, limit: int = 50, path: str = None) -> List[Dict[str, Any]]:
        """
        Get commit history.

        Args:
            limit: Maximum number of commits to return
            path: Filter commits affecting specific path

        Returns:
            List of commit information dictionaries
        """
        if not self.is_available():
            return []

        try:
            commits = []

            # Build log command
            log_cmd = [
                "log",
                f"--max-count={limit}",
                "--pretty=format:%H|%an|%ae|%ad|%s",
            ]

            if path:
                log_cmd.append("--")
                log_cmd.append(path)

            log_output = self.repo.git.execute(log_cmd)

            for line in log_output.split("\n"):
                if not line.strip():
                    continue

                parts = line.split("|", 4)
                if len(parts) == 5:
                    commit_hash, author_name, author_email, date, message = parts

                    commits.append(
                        {
                            "hash": commit_hash,
                            "short_hash": commit_hash[:8],
                            "author_name": author_name,
                            "author_email": author_email,
                            "date": date,
                            "message": message,
                            "files_changed": self._get_commit_files(commit_hash),
                        }
                    )

            return commits

        except Exception as e:
            logger.error(f"Failed to get Git history: {e}")
            return []

    def _get_commit_files(self, commit_hash: str) -> List[str]:
        """Get files changed in a specific commit."""
        try:
            commit = self.repo.commit(commit_hash)
            files = []

            # Compare with parent commit
            if commit.parents:
                diff = commit.parents[0].diff(commit)
            else:
                # Initial commit
                diff = commit.diff(None)

            for diff_item in diff:
                files.append(diff_item.a_path if diff_item.a_path else diff_item.b_path)

            return files

        except Exception as e:
            logger.error(f"Failed to get commit files for {commit_hash}: {e}")
            return []

    def get_diff(
        self, commit_hash1: str = None, commit_hash2: str = None, path: str = None
    ) -> str:
        """
        Get diff between two commits or current changes.

        Args:
            commit_hash1: First commit hash (or None for working directory)
            commit_hash2: Second commit hash (or None for HEAD)
            path: Specific path to diff

        Returns:
            Diff output as string
        """
        if not self.is_available():
            return "Git not available"

        try:
            # Validate Git references if provided
            if commit_hash1 and not self._validate_git_ref(commit_hash1):
                raise ValueError(f"Invalid Git reference: {commit_hash1}")
            if commit_hash2 and not self._validate_git_ref(commit_hash2):
                raise ValueError(f"Invalid Git reference: {commit_hash2}")

            if commit_hash1 is None and commit_hash2 is None:
                # Diff between working directory and HEAD
                diff_cmd = ["diff", "HEAD"]
            elif commit_hash1 is None:
                # Diff between working directory and specific commit
                diff_cmd = ["diff", commit_hash2]
            elif commit_hash2 is None:
                # Diff between commit and HEAD
                diff_cmd = ["diff", f"{commit_hash1}..HEAD"]
            else:
                # Diff between two commits
                diff_cmd = ["diff", f"{commit_hash1}..{commit_hash2}"]

            if path:
                diff_cmd.append("--")
                diff_cmd.append(path)

            return self.repo.git.execute(diff_cmd)

        except Exception as e:
            logger.error(f"Failed to get diff: {e}")
            return str(e)

    def checkout(self, commit_hash: str, path: str = None) -> bool:
        """
        Checkout a specific commit or file.

        Args:
            commit_hash: Commit hash to checkout (or branch name)
            path: Specific file to checkout (None for whole commit)

        Returns:
            True if successful, False otherwise
        """
        if not self.is_available():
            return False

        try:
            # Validate Git reference
            if not self._validate_git_ref(commit_hash):
                raise ValueError(f"Invalid Git reference: {commit_hash}")

            # Sanitize path if provided
            safe_path = None
            if path:
                # Basic path safety check
                if ".." in path or path.startswith("/") or path.startswith("\\"):
                    raise ValueError(f"Potentially unsafe path: {path}")
                safe_path = path

            if safe_path:
                # Checkout specific file from commit
                self.repo.git.checkout(commit_hash, "--", safe_path)
                logger.info(f"Checked out {safe_path} from {commit_hash[:8]}")
            else:
                # Checkout entire commit
                self.repo.git.checkout(commit_hash)
                logger.info(f"Checked out commit {commit_hash[:8]}")

            return True

        except Exception as e:
            logger.error(f"Failed to checkout {commit_hash}: {e}")
            return False

    def create_branch(self, branch_name: str, start_point: str = None) -> bool:
        """Create a new branch."""
        if not self.is_available():
            return False

        try:
            # Validate branch name
            if not branch_name or not re.match(r"^[a-zA-Z0-9_\-\.\/]+$", branch_name):
                raise ValueError(f"Invalid branch name: {branch_name}")

            # Validate start point if provided
            if start_point and not self._validate_git_ref(start_point):
                raise ValueError(f"Invalid Git reference: {start_point}")

            if start_point:
                self.repo.git.branch(branch_name, start_point)
            else:
                self.repo.git.branch(branch_name)

            logger.info(f"Created branch: {branch_name}")
            return True

        except Exception as e:
            logger.error(f"Failed to create branch {branch_name}: {e}")
            return False

    def switch_branch(self, branch_name: str) -> bool:
        """Switch to another branch."""
        if not self.is_available():
            return False

        try:
            # Validate branch name
            if not branch_name or not re.match(r"^[a-zA-Z0-9_\-\.\/]+$", branch_name):
                raise ValueError(f"Invalid branch name: {branch_name}")

            self.repo.git.checkout(branch_name)
            logger.info(f"Switched to branch: {branch_name}")
            return True

        except Exception as e:
            logger.error(f"Failed to switch to branch {branch_name}: {e}")
            return False

    def get_branches(self) -> List[Dict[str, Any]]:
        """Get list of branches."""
        if not self.is_available():
            return []

        try:
            branches = []
            for branch in self.repo.branches:
                is_current = branch == self.repo.active_branch
                branches.append(
                    {
                        "name": branch.name,
                        "is_current": is_current,
                        "commit": branch.commit.hexsha if branch.commit else None,
                    }
                )

            return branches

        except Exception as e:
            logger.error(f"Failed to get branches: {e}")
            return []

    def tag_commit(
        self, tag_name: str, message: str = None, commit_hash: str = None
    ) -> bool:
        """Tag a commit."""
        if not self.is_available():
            return False

        try:
            # Validate tag name
            if not tag_name or not re.match(r"^[a-zA-Z0-9_\-\.]+$", tag_name):
                raise ValueError(f"Invalid tag name: {tag_name}")

            # Validate commit hash if provided
            if commit_hash and not self._validate_git_ref(commit_hash):
                raise ValueError(f"Invalid Git reference: {commit_hash}")

            if commit_hash:
                commit = self.repo.commit(commit_hash)
            else:
                commit = self.repo.head.commit

            if message:
                self.repo.create_tag(tag_name, ref=commit, message=message)
            else:
                self.repo.create_tag(tag_name, ref=commit)

            logger.info(f"Created tag: {tag_name} on {commit.hexsha[:8]}")
            return True

        except Exception as e:
            logger.error(f"Failed to create tag {tag_name}: {e}")
            return False

    def get_tags(self) -> List[Dict[str, Any]]:
        """Get list of tags."""
        if not self.is_available():
            return []

        try:
            tags = []
            for tag in self.repo.tags:
                tags.append(
                    {
                        "name": tag.name,
                        "commit": tag.commit.hexsha if tag.commit else None,
                        "message": tag.tag.message
                        if hasattr(tag.tag, "message")
                        else None,
                    }
                )

            return tags

        except Exception as e:
            logger.error(f"Failed to get tags: {e}")
            return []

    def export_commit(self, commit_hash: str, export_path: str) -> bool:
        """
        Export files from a specific commit.

        Args:
            commit_hash: Commit hash to export from
            export_path: Directory to export files to

        Returns:
            True if successful, False otherwise
        """
        if not self.is_available():
            return False

        try:
            # Validate Git reference
            if not self._validate_git_ref(commit_hash):
                raise ValueError(f"Invalid Git reference: {commit_hash}")

            # Basic export path safety check
            export_dir = Path(export_path).resolve()
            # Ensure export directory is not inside repository to avoid conflicts
            repo_dir = self.repo_path.resolve()
            if export_dir == repo_dir or repo_dir in export_dir.parents:
                raise ValueError(
                    f"Export directory cannot be inside Git repository: {export_path}"
                )

            export_dir.mkdir(parents=True, exist_ok=True)

            # Checkout files to temporary location
            temp_dir = export_dir / f"temp_{commit_hash[:8]}"
            self.repo.git.archive(
                commit_hash, "--format=tar", f"--output={temp_dir}.tar"
            )

            # Extract tar file (simplified - in production would use tarfile module)
            import tarfile

            with tarfile.open(f"{temp_dir}.tar", "r") as tar:
                tar.extractall(path=export_dir)

            # Clean up
            Path(f"{temp_dir}.tar").unlink(missing_ok=True)

            logger.info(f"Exported commit {commit_hash[:8]} to {export_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to export commit {commit_hash}: {e}")
            return False

    def commit_test_plan(
        self,
        test_plan_id: str,
        plan_data: Dict[str, Any],
        message: str = None,
        author: str = None,
    ) -> Optional[str]:
        """
        Commit a test plan change.

        Args:
            test_plan_id: ID of the test plan
            plan_data: Test plan data to save
            message: Commit message (auto-generated if None)
            author: Author information

        Returns:
            Commit hash if successful, None otherwise
        """
        if not self.is_available():
            return None

        try:
            # Save test plan to file
            plans_dir = self.repo_path / "test_plans"
            plans_dir.mkdir(exist_ok=True)

            # Sanitize filename to prevent path traversal
            safe_filename = self._safe_filename(test_plan_id)
            plan_file = plans_dir / f"{safe_filename}.json"
            plan_file.write_text(json.dumps(plan_data, indent=2, ensure_ascii=False))

            # Generate commit message if not provided
            if message is None:
                message = f"Update test plan: {test_plan_id}"

            # Commit the change
            return self.commit_changes(
                message=message,
                author=author,
                files=[str(plan_file.relative_to(self.repo_path))],
            )

        except Exception as e:
            logger.error(f"Failed to commit test plan {test_plan_id}: {e}")
            return None

    def commit_test_case(
        self,
        test_case_id: str,
        case_data: Dict[str, Any],
        message: str = None,
        author: str = None,
    ) -> Optional[str]:
        """
        Commit a test case change.

        Args:
            test_case_id: ID of the test case
            case_data: Test case data to save
            message: Commit message (auto-generated if None)
            author: Author information

        Returns:
            Commit hash if successful, None otherwise
        """
        if not self.is_available():
            return None

        try:
            # Save test case to file
            cases_dir = self.repo_path / "test_cases"
            cases_dir.mkdir(exist_ok=True)

            # Sanitize filename to prevent path traversal
            safe_filename = self._safe_filename(test_case_id)
            case_file = cases_dir / f"{safe_filename}.json"
            case_file.write_text(json.dumps(case_data, indent=2, ensure_ascii=False))

            # Generate commit message if not provided
            if message is None:
                message = f"Update test case: {test_case_id}"

            # Commit the change
            return self.commit_changes(
                message=message,
                author=author,
                files=[str(case_file.relative_to(self.repo_path))],
            )

        except Exception as e:
            logger.error(f"Failed to commit test case {test_case_id}: {e}")
            return None
