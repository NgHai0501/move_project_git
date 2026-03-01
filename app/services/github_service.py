"""
GitHub API Service - Wrapper for GitHub REST API v3.
"""
import httpx
from typing import List, Optional
from app.models import (
    GroupInfo, ProjectInfo, TokenCheckResult,
    GitPlatformType
)


class GitHubService:
    """Service để tương tác với GitHub REST API v3."""

    REQUIRED_SOURCE_SCOPES = ["repo", "read:org"]
    REQUIRED_DEST_SCOPES = ["repo", "admin:org"]

    # Scope hierarchy: parent scope bao gồm các child scopes
    SCOPE_HIERARCHY = {
        "repo": ["repo:status", "repo_deployment", "public_repo", "repo:invite"],
        "admin:org": ["write:org", "read:org"],
        "write:org": ["read:org"],
        "admin:repo_hook": ["write:repo_hook", "read:repo_hook"],
        "admin:public_key": ["write:public_key", "read:public_key"],
        "admin:gpg_key": ["write:gpg_key", "read:gpg_key"],
        "user": ["read:user", "user:email", "user:follow"],
    }

    def __init__(self, url: str, token: str):
        self.base_url = url.rstrip("/")
        # GitHub API URL
        if "github.com" in self.base_url:
            self.api_url = "https://api.github.com"
        else:
            # GitHub Enterprise
            self.api_url = f"{self.base_url}/api/v3"
        self.token = token
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28"
        }

    async def _request(self, method: str, endpoint: str, **kwargs) -> httpx.Response:
        """Gọi GitHub API."""
        async with httpx.AsyncClient(verify=False, timeout=30.0) as client:
            response = await client.request(
                method,
                f"{self.api_url}{endpoint}",
                headers=self.headers,
                **kwargs
            )
            response.raise_for_status()
            return response

    async def _get_all_pages(self, endpoint: str, params: dict = None) -> list:
        """Lấy tất cả trang kết quả (pagination via Link header)."""
        if params is None:
            params = {}
        params["per_page"] = 100
        params["page"] = 1
        all_items = []

        async with httpx.AsyncClient(verify=False, timeout=30.0) as client:
            while True:
                response = await client.get(
                    f"{self.api_url}{endpoint}",
                    headers=self.headers,
                    params=params
                )
                response.raise_for_status()
                items = response.json()
                if not items:
                    break
                all_items.extend(items)

                # Check Link header for next page
                link_header = response.headers.get("link", "")
                if 'rel="next"' not in link_header:
                    break
                params["page"] += 1

        return all_items

    async def check_token_permissions(self, is_source: bool = True) -> TokenCheckResult:
        """Kiểm tra token có đủ quyền không."""
        try:
            response = await self._request("GET", "/user")
            user_data = response.json()
            username = user_data.get("login", "unknown")

            # GitHub returns scopes in X-OAuth-Scopes header
            current_scopes_str = response.headers.get("x-oauth-scopes", "")
            current_scopes = [s.strip() for s in current_scopes_str.split(",") if s.strip()]

            required = self.REQUIRED_SOURCE_SCOPES if is_source else self.REQUIRED_DEST_SCOPES
            missing = []

            for scope in required:
                if self._scope_satisfied(scope, current_scopes):
                    continue
                missing.append(scope)

            if missing:
                return TokenCheckResult(
                    valid=False,
                    username=username,
                    platform=GitPlatformType.GITHUB,
                    permissions=current_scopes,
                    missing_permissions=missing,
                    message=f"Token thiếu quyền: {', '.join(missing)}. "
                            f"Cần thiết lập scope: {', '.join(required)} trên GitHub."
                )

            return TokenCheckResult(
                valid=True,
                username=username,
                platform=GitPlatformType.GITHUB,
                permissions=current_scopes,
                missing_permissions=[],
                message=f"Kết nối thành công! User: {username}"
            )

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401:
                return TokenCheckResult(
                    valid=False,
                    platform=GitPlatformType.GITHUB,
                    message="Token không hợp lệ hoặc đã hết hạn."
                )
            return TokenCheckResult(
                valid=False,
                platform=GitPlatformType.GITHUB,
                message=f"Lỗi kết nối: {str(e)}"
            )
        except Exception as e:
            return TokenCheckResult(
                valid=False,
                platform=GitPlatformType.GITHUB,
                message=f"Không thể kết nối đến {self.base_url}: {str(e)}"
            )

    async def list_groups(self, parent_id: Optional[int] = None) -> List[GroupInfo]:
        """Lấy danh sách organizations (tương đương groups trên GitHub)."""
        try:
            items = await self._get_all_pages("/user/orgs")

            groups = []
            for item in items:
                group = GroupInfo(
                    id=item["id"],
                    name=item["login"],
                    full_path=item["login"],
                    description=item.get("description", "") or "",
                )
                groups.append(group)

            # Also add user's personal namespace
            user_response = await self._request("GET", "/user")
            user_data = user_response.json()
            personal = GroupInfo(
                id=user_data["id"],
                name=f"{user_data['login']} (cá nhân)",
                full_path=user_data["login"],
                description="Namespace cá nhân",
            )
            groups.insert(0, personal)

            return groups

        except Exception as e:
            raise Exception(f"Lỗi lấy danh sách organizations từ GitHub: {str(e)}")

    async def list_groups_recursive(self) -> List[GroupInfo]:
        """GitHub không có subgroups, trả về flat list."""
        return await self.list_groups()

    async def list_projects(self, group_id: int) -> List[ProjectInfo]:
        """Lấy danh sách repos trong organization hoặc user."""
        try:
            # First, determine if this is a user or org
            # Try organization first
            try:
                # Get org info by ID
                orgs = await self._get_all_pages("/user/orgs")
                org_login = None
                is_user = False

                for org in orgs:
                    if org["id"] == group_id:
                        org_login = org["login"]
                        break

                if org_login:
                    items = await self._get_all_pages(
                        f"/orgs/{org_login}/repos",
                        {"sort": "name", "direction": "asc"}
                    )
                else:
                    # It's a user namespace
                    is_user = True
                    items = await self._get_all_pages(
                        "/user/repos",
                        {"sort": "name", "direction": "asc", "affiliation": "owner"}
                    )

            except Exception:
                items = await self._get_all_pages(
                    "/user/repos",
                    {"sort": "name", "direction": "asc", "affiliation": "owner"}
                )

            projects = []
            for item in items:
                project = ProjectInfo(
                    id=item["id"],
                    name=item["name"],
                    full_path=item["full_name"],
                    description=item.get("description", "") or "",
                    http_url=item.get("clone_url", ""),
                    ssh_url=item.get("ssh_url", ""),
                    default_branch=item.get("default_branch", "main"),
                    size=item.get("size", 0),
                    group_path=item.get("owner", {}).get("login", "")
                )
                projects.append(project)

            return projects

        except Exception as e:
            raise Exception(f"Lỗi lấy danh sách repos: {str(e)}")

    async def list_personal_projects(self) -> List[ProjectInfo]:
        """Lấy danh sách repos personal (không thuộc org)."""
        try:
            items = await self._get_all_pages(
                "/user/repos",
                {"sort": "name", "direction": "asc", "affiliation": "owner", "type": "owner"}
            )

            # Lấy danh sách org để lọc
            orgs = await self._get_all_pages("/user/orgs")
            org_logins = {org["login"].lower() for org in orgs}

            projects = []
            for item in items:
                owner_login = item.get("owner", {}).get("login", "").lower()
                if owner_login in org_logins:
                    continue
                project = ProjectInfo(
                    id=item["id"],
                    name=item["name"],
                    full_path=item["full_name"],
                    description=item.get("description", "") or "",
                    http_url=item.get("clone_url", ""),
                    ssh_url=item.get("ssh_url", ""),
                    default_branch=item.get("default_branch", "main"),
                    size=item.get("size", 0),
                    group_path=""
                )
                projects.append(project)

            return projects

        except Exception as e:
            raise Exception(f"Lỗi lấy personal repos: {str(e)}")

    async def get_project(self, project_id: int) -> ProjectInfo:
        """Lấy thông tin chi tiết repo."""
        try:
            # GitHub API doesn't support get by ID directly for repos easily
            # We need to use the repositories endpoint
            response = await self._request("GET", f"/repositories/{project_id}")
            item = response.json()

            return ProjectInfo(
                id=item["id"],
                name=item["name"],
                full_path=item["full_name"],
                description=item.get("description", "") or "",
                http_url=item.get("clone_url", ""),
                ssh_url=item.get("ssh_url", ""),
                default_branch=item.get("default_branch", "main"),
                group_path=item.get("owner", {}).get("login", "")
            )

        except Exception as e:
            raise Exception(f"Lỗi lấy thông tin repo {project_id}: {str(e)}")

    async def create_group(self, name: str, parent_id: Optional[int] = None,
                           description: str = "") -> GroupInfo:
        """Tạo organization mới (cần admin:org scope)."""
        try:
            # Note: GitHub API doesn't allow creating organizations via API
            # for github.com. Only GitHub Enterprise supports this.
            # For github.com, org must be created manually.
            raise Exception(
                "GitHub.com không hỗ trợ tạo organization qua API. "
                "Vui lòng tạo organization trực tiếp trên GitHub.com, "
                "sau đó refresh danh sách."
            )
        except Exception as e:
            raise Exception(f"Lỗi tạo organization: {str(e)}")

    async def create_project(self, name: str, org_name: Optional[str] = None) -> ProjectInfo:
        """Tạo repo mới."""
        try:
            if org_name:
                # Create in organization
                data = {
                    "name": name,
                    "private": True,
                    "auto_init": False
                }
                response = await self._request("POST", f"/orgs/{org_name}/repos", json=data)
            else:
                # Create in user namespace
                data = {
                    "name": name,
                    "private": True,
                    "auto_init": False
                }
                response = await self._request("POST", "/user/repos", json=data)

            item = response.json()

            return ProjectInfo(
                id=item["id"],
                name=item["name"],
                full_path=item["full_name"],
                http_url=item.get("clone_url", ""),
                ssh_url=item.get("ssh_url", ""),
                default_branch=item.get("default_branch", "main"),
                group_path=item.get("owner", {}).get("login", "")
            )

        except httpx.HTTPStatusError as e:
            error_data = e.response.json()
            error_msg = error_data.get("message", str(e))
            raise Exception(f"Lỗi tạo repo '{name}': {error_msg}")

    async def check_project_exists(self, owner: str, repo_name: str) -> bool:
        """Kiểm tra repo đã tồn tại chưa."""
        try:
            await self._request("GET", f"/repos/{owner}/{repo_name}")
            return True
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return False
            raise

    async def delete_project(self, owner: str, repo_name: str) -> bool:
        """Xóa repo."""
        try:
            await self._request("DELETE", f"/repos/{owner}/{repo_name}")
            return True
        except Exception:
            return False

    async def delete_group(self, group_id: int) -> dict:
        """GitHub: không hỗ trợ xóa organization qua API thông thường."""
        return {
            "empty": None,
            "deleted": False,
            "error": "GitHub không hỗ trợ xóa Organization qua API. Vui lòng xóa trực tiếp trên GitHub."
        }

    async def force_delete_group(self, group_id: int) -> dict:
        """GitHub: không hỗ trợ xóa organization."""
        return await self.delete_group(group_id)

    def get_clone_url_with_token(self, http_url: str) -> str:
        """Tạo clone URL có embedded token."""
        if http_url.startswith("https://"):
            return http_url.replace("https://", f"https://x-access-token:{self.token}@")
        elif http_url.startswith("http://"):
            return http_url.replace("http://", f"http://x-access-token:{self.token}@")
        return http_url

    def build_clone_url(self, project_full_name: str) -> str:
        """Tạo clone URL từ base_url + project path (dùng URL user nhập, không dùng API response)."""
        url = f"{self.base_url}/{project_full_name}.git"
        return self.get_clone_url_with_token(url)

    def _scope_satisfied(self, required_scope: str, current_scopes: list) -> bool:
        """Kiểm tra scope có được thỏa mãn không (bao gồm parent scope)."""
        # Direct match
        if required_scope in current_scopes:
            return True
        # Check if any current scope is a parent that covers the required scope
        for cs in current_scopes:
            if cs in self.SCOPE_HIERARCHY:
                if required_scope in self.SCOPE_HIERARCHY[cs]:
                    return True
        return False

    async def get_stats(self) -> dict:
        """Lấy thống kê tổng số repos và organizations."""
        try:
            repos = await self._get_all_pages(
                "/user/repos",
                {"affiliation": "owner,collaborator,organization_member"}
            )
            orgs = await self._get_all_pages("/user/orgs")
            return {
                "total_projects": len(repos),
                "total_groups": len(orgs) + 1  # +1 for personal namespace
            }
        except Exception:
            return {"total_projects": 0, "total_groups": 0}
