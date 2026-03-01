"""
Tests for GitHub Service.
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import httpx
from app.services.github_service import GitHubService
from app.models import GitPlatformType


@pytest.fixture
def github_service():
    return GitHubService("https://github.com", "ghp_test_token")


@pytest.fixture
def github_enterprise_service():
    return GitHubService("https://github.company.com", "ghp_test_token")


class TestGitHubServiceInit:
    def test_init_github_com(self, github_service):
        assert github_service.base_url == "https://github.com"
        assert github_service.api_url == "https://api.github.com"
        assert github_service.headers["Authorization"] == "Bearer ghp_test_token"

    def test_init_github_enterprise(self, github_enterprise_service):
        assert github_enterprise_service.api_url == "https://github.company.com/api/v3"


class TestGetCloneUrlWithToken:
    def test_https_url(self, github_service):
        url = "https://github.com/org/repo.git"
        result = github_service.get_clone_url_with_token(url)
        assert result == "https://x-access-token:ghp_test_token@github.com/org/repo.git"

    def test_http_url(self, github_service):
        url = "http://github.com/org/repo.git"
        result = github_service.get_clone_url_with_token(url)
        assert result == "http://x-access-token:ghp_test_token@github.com/org/repo.git"


class TestCheckTokenPermissions:
    @pytest.mark.asyncio
    async def test_valid_token(self, github_service):
        mock_response = MagicMock()
        mock_response.json.return_value = {"login": "testuser"}
        mock_response.headers = {"x-oauth-scopes": "repo, read:org"}

        with patch.object(github_service, '_request', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response
            result = await github_service.check_token_permissions(is_source=True)

        assert result.valid is True
        assert result.username == "testuser"
        assert result.platform == GitPlatformType.GITHUB

    @pytest.mark.asyncio
    async def test_invalid_token(self, github_service):
        mock_response = MagicMock()
        mock_response.status_code = 401

        with patch.object(github_service, '_request', new_callable=AsyncMock) as mock_request:
            mock_request.side_effect = httpx.HTTPStatusError(
                "401", request=MagicMock(), response=mock_response
            )
            result = await github_service.check_token_permissions(is_source=True)

        assert result.valid is False
        assert "không hợp lệ" in result.message

    @pytest.mark.asyncio
    async def test_missing_scopes(self, github_service):
        mock_response = MagicMock()
        mock_response.json.return_value = {"login": "testuser"}
        mock_response.headers = {"x-oauth-scopes": "repo"}  # missing read:org

        with patch.object(github_service, '_request', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response
            result = await github_service.check_token_permissions(is_source=True)

        assert result.valid is False


class TestCheckProjectExists:
    @pytest.mark.asyncio
    async def test_project_exists(self, github_service):
        with patch.object(github_service, '_request', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = MagicMock()
            result = await github_service.check_project_exists("owner", "repo")

        assert result is True

    @pytest.mark.asyncio
    async def test_project_not_exists(self, github_service):
        mock_response = MagicMock()
        mock_response.status_code = 404

        with patch.object(github_service, '_request', new_callable=AsyncMock) as mock_request:
            mock_request.side_effect = httpx.HTTPStatusError(
                "404", request=MagicMock(), response=mock_response
            )
            result = await github_service.check_project_exists("owner", "repo")

        assert result is False


class TestCreateGroup:
    @pytest.mark.asyncio
    async def test_create_org_not_supported(self, github_service):
        with pytest.raises(Exception, match="không hỗ trợ"):
            await github_service.create_group("new-org")
