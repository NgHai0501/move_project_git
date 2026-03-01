"""
Tests for GitLab Service.
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import httpx
from app.services.gitlab_service import GitLabService
from app.models import GitPlatformType


@pytest.fixture
def gitlab_service():
    return GitLabService("https://gitlab.example.com", "test-token")


class TestGitLabServiceInit:
    def test_init_sets_correct_values(self, gitlab_service):
        assert gitlab_service.base_url == "https://gitlab.example.com"
        assert gitlab_service.api_url == "https://gitlab.example.com/api/v4"
        assert gitlab_service.token == "test-token"
        assert gitlab_service.headers == {"PRIVATE-TOKEN": "test-token"}

    def test_init_strips_trailing_slash(self):
        service = GitLabService("https://gitlab.example.com/", "token")
        assert service.base_url == "https://gitlab.example.com"


class TestGetCloneUrlWithToken:
    def test_https_url(self, gitlab_service):
        url = "https://gitlab.example.com/group/repo.git"
        result = gitlab_service.get_clone_url_with_token(url)
        assert result == "https://oauth2:test-token@gitlab.example.com/group/repo.git"

    def test_http_url(self, gitlab_service):
        url = "http://gitlab.example.com/group/repo.git"
        result = gitlab_service.get_clone_url_with_token(url)
        assert result == "http://oauth2:test-token@gitlab.example.com/group/repo.git"

    def test_other_url(self, gitlab_service):
        url = "ssh://git@gitlab.example.com/group/repo.git"
        result = gitlab_service.get_clone_url_with_token(url)
        assert result == url  # unchanged


class TestCheckTokenPermissions:
    @pytest.mark.asyncio
    async def test_valid_token_with_scopes(self, gitlab_service):
        mock_user_response = MagicMock()
        mock_user_response.json.return_value = {"username": "testuser"}

        mock_pat_response = MagicMock()
        mock_pat_response.json.return_value = {
            "scopes": ["read_api", "read_repository"]
        }

        with patch.object(gitlab_service, '_request', new_callable=AsyncMock) as mock_request:
            mock_request.side_effect = [mock_user_response, mock_pat_response]
            result = await gitlab_service.check_token_permissions(is_source=True)

        assert result.valid is True
        assert result.username == "testuser"
        assert result.platform == GitPlatformType.GITLAB

    @pytest.mark.asyncio
    async def test_invalid_token(self, gitlab_service):
        mock_response = MagicMock()
        mock_response.status_code = 401

        with patch.object(gitlab_service, '_request', new_callable=AsyncMock) as mock_request:
            mock_request.side_effect = httpx.HTTPStatusError(
                "401", request=MagicMock(), response=mock_response
            )
            result = await gitlab_service.check_token_permissions(is_source=True)

        assert result.valid is False
        assert "không hợp lệ" in result.message

    @pytest.mark.asyncio
    async def test_missing_scopes(self, gitlab_service):
        mock_user_response = MagicMock()
        mock_user_response.json.return_value = {"username": "testuser"}

        mock_pat_response = MagicMock()
        mock_pat_response.json.return_value = {
            "scopes": ["read_api"]  # missing read_repository
        }

        with patch.object(gitlab_service, '_request', new_callable=AsyncMock) as mock_request:
            mock_request.side_effect = [mock_user_response, mock_pat_response]
            result = await gitlab_service.check_token_permissions(is_source=True)

        assert result.valid is False
        assert "read_repository" in result.message


class TestCheckProjectExists:
    @pytest.mark.asyncio
    async def test_project_exists(self, gitlab_service):
        with patch.object(gitlab_service, '_request', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = MagicMock()
            result = await gitlab_service.check_project_exists("group/project")

        assert result is True

    @pytest.mark.asyncio
    async def test_project_not_exists(self, gitlab_service):
        mock_response = MagicMock()
        mock_response.status_code = 404

        with patch.object(gitlab_service, '_request', new_callable=AsyncMock) as mock_request:
            mock_request.side_effect = httpx.HTTPStatusError(
                "404", request=MagicMock(), response=mock_response
            )
            result = await gitlab_service.check_project_exists("group/project")

        assert result is False
