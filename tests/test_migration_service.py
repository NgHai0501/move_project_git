"""
Tests for Migration Service.
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.services.migration_service import MigrationService
from app.models import (
    MigrationRequest, ProjectMigrationStatusEnum,
    ConflictResolution, GitPlatformType
)


@pytest.fixture
def migration_service():
    return MigrationService()


@pytest.fixture
def sample_request():
    return MigrationRequest(
        project_ids=[1, 2, 3],
        source_type=GitPlatformType.GITLAB,
        source_url="https://gitlab.example.com",
        source_token="source-token",
        dest_type=GitPlatformType.GITHUB,
        dest_url="https://github.com",
        dest_token="dest-token",
        dest_group_id=None,
        dest_group_path="my-org"
    )


class TestMigrationServiceInit:
    def test_initial_state(self, migration_service):
        assert migration_service.is_running() is False
        assert migration_service.get_status().total == 0
        assert migration_service.get_status().completed == 0
        assert migration_service.get_logs() == []

    def test_get_status_returns_migration_status(self, migration_service):
        status = migration_service.get_status()
        assert status.is_running is False
        assert status.projects == []


class TestGetService:
    def test_gitlab_service(self, migration_service):
        from app.services.gitlab_service import GitLabService
        service = migration_service._get_service(
            GitPlatformType.GITLAB, "https://gitlab.com", "token"
        )
        assert isinstance(service, GitLabService)

    def test_github_service(self, migration_service):
        from app.services.github_service import GitHubService
        service = migration_service._get_service(
            GitPlatformType.GITHUB, "https://github.com", "token"
        )
        assert isinstance(service, GitHubService)


class TestResolveConflict:
    def test_resolve_overwrite(self, migration_service):
        migration_service.resolve_conflict(1, ConflictResolution.OVERWRITE)
        assert migration_service._conflict_resolution == ConflictResolution.OVERWRITE

    def test_resolve_skip(self, migration_service):
        migration_service.resolve_conflict(1, ConflictResolution.SKIP)
        assert migration_service._conflict_resolution == ConflictResolution.SKIP


class TestBuildDestPath:
    def test_with_group_path(self, migration_service):
        migration_service._migration_request = MagicMock()
        migration_service._migration_request.dest_group_path = "my-org"
        result = migration_service._build_dest_path("my-repo")
        assert result == "my-org/my-repo"

    def test_without_group_path(self, migration_service):
        migration_service._migration_request = MagicMock()
        migration_service._migration_request.dest_group_path = ""
        result = migration_service._build_dest_path("my-repo")
        assert result == "my-repo"


class TestGenerateSummary:
    def test_summary_with_mixed_results(self, migration_service):
        from app.models import ProjectMigrationStatus

        migration_service.status.total = 3
        migration_service.status.projects = [
            ProjectMigrationStatus(
                project_id=1, project_name="repo1", project_full_path="g/repo1",
                status=ProjectMigrationStatusEnum.DONE
            ),
            ProjectMigrationStatus(
                project_id=2, project_name="repo2", project_full_path="g/repo2",
                status=ProjectMigrationStatusEnum.SKIPPED
            ),
            ProjectMigrationStatus(
                project_id=3, project_name="repo3", project_full_path="g/repo3",
                status=ProjectMigrationStatusEnum.ERROR, error_message="Push failed"
            ),
        ]

        migration_service._generate_summary()

        assert "1" in migration_service.status.summary  # 1 success
        assert "Thành công" in migration_service.status.summary
        assert "Bỏ qua" in migration_service.status.summary
        assert "Lỗi" in migration_service.status.summary
