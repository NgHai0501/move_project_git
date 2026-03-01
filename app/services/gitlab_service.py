"""
GitLab API Service - Wrapper for GitLab REST API v4.
"""
import httpx
from typing import List, Optional, Tuple
from app.models import (
    GroupInfo, ProjectInfo, TokenCheckResult,
    GitPlatformType
)


class GitLabService:
    """Service để tương tác với GitLab API v4."""

    REQUIRED_SOURCE_SCOPES = ["read_api", "read_repository"]
    REQUIRED_DEST_SCOPES = ["api"]

    # Scope hierarchy: parent scope bao gồm các child scopes
    SCOPE_HIERARCHY = {
        "api": ["read_api", "read_repository", "write_repository", "read_user", "sudo"],
        "read_api": [],
        "read_repository": [],
        "write_repository": ["read_repository"],
    }

    def __init__(self, url: str, token: str):
        self.base_url = url.rstrip("/")
        self.api_url = f"{self.base_url}/api/v4"
        self.token = token
        self.headers = {"PRIVATE-TOKEN": token}

    async def _request(self, method: str, endpoint: str, **kwargs) -> httpx.Response:
        """Gọi GitLab API."""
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
        """Lấy tất cả trang kết quả (pagination)."""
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
                # Check if there are more pages
                total_pages = int(response.headers.get("x-total-pages", 1))
                if params["page"] >= total_pages:
                    break
                params["page"] += 1

        return all_items

    async def check_token_permissions(self, is_source: bool = True) -> TokenCheckResult:
        """Kiểm tra token có đủ quyền không."""
        try:
            # Get current user info
            response = await self._request("GET", "/user")
            user_data = response.json()
            username = user_data.get("username", "unknown")

            # Get token scopes from personal access tokens API
            # Try to get token info
            try:
                pat_response = await self._request("GET", "/personal_access_tokens/self")
                pat_data = pat_response.json()
                current_scopes = pat_data.get("scopes", [])
            except Exception:
                # If can't get scopes, assume basic access works
                current_scopes = ["unknown"]

            required = self.REQUIRED_SOURCE_SCOPES if is_source else self.REQUIRED_DEST_SCOPES
            missing = []

            if "unknown" not in current_scopes:
                for scope in required:
                    if self._scope_satisfied(scope, current_scopes):
                        continue
                    missing.append(scope)

            if missing:
                return TokenCheckResult(
                    valid=False,
                    username=username,
                    platform=GitPlatformType.GITLAB,
                    permissions=current_scopes,
                    missing_permissions=missing,
                    message=f"Token thiếu quyền: {', '.join(missing)}. "
                            f"Cần thiết lập scope: {', '.join(required)} trên GitLab."
                )

            return TokenCheckResult(
                valid=True,
                username=username,
                platform=GitPlatformType.GITLAB,
                permissions=current_scopes,
                missing_permissions=[],
                message=f"Kết nối thành công! User: {username}"
            )

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401:
                return TokenCheckResult(
                    valid=False,
                    platform=GitPlatformType.GITLAB,
                    message="Token không hợp lệ hoặc đã hết hạn."
                )
            return TokenCheckResult(
                valid=False,
                platform=GitPlatformType.GITLAB,
                message=f"Lỗi kết nối: {str(e)}"
            )
        except Exception as e:
            return TokenCheckResult(
                valid=False,
                platform=GitPlatformType.GITLAB,
                message=f"Không thể kết nối đến {self.base_url}: {str(e)}"
            )

    async def list_groups(self, parent_id: Optional[int] = None) -> List[GroupInfo]:
        """Lấy danh sách groups. Nếu parent_id=None, lấy top-level groups."""
        try:
            if parent_id:
                # Get subgroups of a specific group
                items = await self._get_all_pages(
                    f"/groups/{parent_id}/subgroups",
                    {"order_by": "name", "sort": "asc"}
                )
            else:
                # Get top-level groups
                items = await self._get_all_pages(
                    "/groups",
                    {"top_level_only": "true", "order_by": "name", "sort": "asc"}
                )

            groups = []
            for item in items:
                group = GroupInfo(
                    id=item["id"],
                    name=item["name"],
                    full_path=item["full_path"],
                    description=item.get("description", ""),
                    parent_id=item.get("parent_id"),
                    project_count=item.get("projects", 0) if isinstance(item.get("projects"), int) else 0
                )
                groups.append(group)

            return groups

        except Exception as e:
            raise Exception(f"Lỗi lấy danh sách groups từ GitLab: {str(e)}")

    async def list_groups_recursive(self) -> List[GroupInfo]:
        """Lấy tất cả groups kèm subgroups (tree structure)."""
        try:
            # Get all groups the user has access to
            all_groups = await self._get_all_pages(
                "/groups",
                {"order_by": "name", "sort": "asc", "min_access_level": 10}
            )

            group_map = {}
            for item in all_groups:
                group = GroupInfo(
                    id=item["id"],
                    name=item["name"],
                    full_path=item["full_path"],
                    description=item.get("description", ""),
                    parent_id=item.get("parent_id"),
                )
                group_map[group.id] = group

            # Build tree structure
            root_groups = []
            for group in group_map.values():
                if group.parent_id and group.parent_id in group_map:
                    group_map[group.parent_id].subgroups.append(group)
                else:
                    root_groups.append(group)

            return root_groups

        except Exception as e:
            raise Exception(f"Lỗi lấy danh sách groups: {str(e)}")

    async def list_projects(self, group_id: int) -> List[ProjectInfo]:
        """Lấy danh sách projects trong group (bao gồm empty repos)."""
        try:
            items = await self._get_all_pages(
                f"/groups/{group_id}/projects",
                {
                    "order_by": "name",
                    "sort": "asc",
                    "include_subgroups": "false",
                }
            )

            projects = []
            for item in items:
                project = ProjectInfo(
                    id=item["id"],
                    name=item["name"],
                    full_path=item.get("path_with_namespace", ""),
                    description=item.get("description", ""),
                    http_url=item.get("http_url_to_repo", ""),
                    ssh_url=item.get("ssh_url_to_repo", ""),
                    default_branch=item.get("default_branch", "main"),
                    size=item.get("statistics", {}).get("repository_size", 0) // 1024 if item.get("statistics") else 0,
                    group_path=item.get("namespace", {}).get("full_path", "")
                )
                projects.append(project)

            return projects

        except Exception as e:
            raise Exception(f"Lỗi lấy danh sách projects: {str(e)}")

    async def list_personal_projects(self) -> List[ProjectInfo]:
        """Lấy danh sách projects ở root (personal, không thuộc group hiện tại trong tree)."""
        try:
            items = await self._get_all_pages(
                "/projects",
                {
                    "membership": "true",
                    "order_by": "name",
                    "sort": "asc",
                }
            )

            # Lấy danh sách group IDs để lọc
            groups = await self._get_all_pages(
                "/groups",
                {"min_access_level": "10"}
            )
            group_paths = set()
            for g in groups:
                group_paths.add(g.get("full_path", "").lower())

            projects = []
            for item in items:
                # Lấy namespace path
                ns = item.get("namespace", {})
                ns_path = ns.get("full_path", "").lower()
                ns_kind = ns.get("kind", "")
                
                # Chỉ lấy projects có namespace type là "user" (personal)
                # hoặc projects mà namespace KHÔNG nằm trong danh sách groups
                if ns_kind == "group" and ns_path in group_paths:
                    continue  # Skip - đã hiện trong group tree rồi
                    
                project = ProjectInfo(
                    id=item["id"],
                    name=item["name"],
                    full_path=item.get("path_with_namespace", ""),
                    description=item.get("description", ""),
                    http_url=item.get("http_url_to_repo", ""),
                    ssh_url=item.get("ssh_url_to_repo", ""),
                    default_branch=item.get("default_branch", "main"),
                    size=item.get("statistics", {}).get("repository_size", 0) // 1024 if item.get("statistics") else 0,
                    group_path=ns.get("full_path", "")
                )
                projects.append(project)

            return projects

        except Exception as e:
            raise Exception(f"Lỗi lấy personal projects: {str(e)}")

    async def get_project(self, project_id: int) -> ProjectInfo:
        """Lấy thông tin chi tiết project."""
        try:
            response = await self._request("GET", f"/projects/{project_id}")
            item = response.json()

            return ProjectInfo(
                id=item["id"],
                name=item["name"],
                full_path=item.get("path_with_namespace", ""),
                description=item.get("description", ""),
                http_url=item.get("http_url_to_repo", ""),
                ssh_url=item.get("ssh_url_to_repo", ""),
                default_branch=item.get("default_branch", "main"),
                group_path=item.get("namespace", {}).get("full_path", "")
            )

        except Exception as e:
            raise Exception(f"Lỗi lấy thông tin project {project_id}: {str(e)}")

    async def create_group(self, name: str, parent_id: Optional[int] = None,
                           description: str = "") -> GroupInfo:
        """Tạo group/subgroup mới."""
        try:
            data = {
                "name": name,
                "path": name.lower().replace(" ", "-"),
                "visibility": "private",
                "description": description
            }
            if parent_id:
                data["parent_id"] = parent_id

            response = await self._request("POST", "/groups", json=data)
            item = response.json()

            return GroupInfo(
                id=item["id"],
                name=item["name"],
                full_path=item["full_path"],
                description=item.get("description", ""),
                parent_id=item.get("parent_id")
            )

        except httpx.HTTPStatusError as e:
            error_msg = e.response.json().get("message", str(e))
            raise Exception(f"Lỗi tạo group '{name}': {error_msg}")

    async def create_project(self, name: str, namespace_id: Optional[int] = None) -> ProjectInfo:
        """Tạo project mới ở destination."""
        try:
            data = {
                "name": name,
                "path": name,
                "visibility": "private",
            }
            if namespace_id:
                data["namespace_id"] = namespace_id

            response = await self._request("POST", "/projects", json=data)
            item = response.json()

            return ProjectInfo(
                id=item["id"],
                name=item["name"],
                full_path=item.get("path_with_namespace", ""),
                http_url=item.get("http_url_to_repo", ""),
                ssh_url=item.get("ssh_url_to_repo", ""),
                default_branch=item.get("default_branch", "main"),
                group_path=item.get("namespace", {}).get("full_path", "")
            )

        except httpx.HTTPStatusError as e:
            error_msg = e.response.json().get("message", str(e))
            raise Exception(f"Lỗi tạo project '{name}': {error_msg}")

    async def check_project_exists(self, project_path: str) -> bool:
        """Kiểm tra project đã tồn tại chưa."""
        try:
            import urllib.parse
            encoded_path = urllib.parse.quote(project_path, safe="")
            await self._request("GET", f"/projects/{encoded_path}")
            return True
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return False
            raise

    async def delete_project(self, project_id: int) -> bool:
        """Xóa project."""
        try:
            await self._request("DELETE", f"/projects/{project_id}")
            return True
        except Exception:
            return False

    async def delete_group(self, group_id: int) -> dict:
        """Xóa group. Trả về kết quả chi tiết."""
        try:
            # Kiểm tra group có rỗng không
            projects = await self._get_all_pages(
                f"/groups/{group_id}/projects",
                {"include_subgroups": "true"}
            )
            subgroups = await self._get_all_pages(f"/groups/{group_id}/subgroups")

            if projects or subgroups:
                return {
                    "empty": False,
                    "project_count": len(projects),
                    "subgroup_count": len(subgroups),
                    "deleted": False
                }

            # Group rỗng → xóa
            await self._request("DELETE", f"/groups/{group_id}")
            return {"empty": True, "deleted": True}
        except Exception as e:
            return {"empty": None, "deleted": False, "error": str(e)}

    async def force_delete_group(self, group_id: int) -> dict:
        """Xóa group kèm tất cả projects và subgroups bên trong."""
        try:
            # Xóa tất cả projects trước
            projects = await self._get_all_pages(
                f"/groups/{group_id}/projects",
                {"include_subgroups": "false"}
            )
            for p in projects:
                await self.delete_project(p["id"])

            # Xóa subgroups đệ quy
            subgroups = await self._get_all_pages(f"/groups/{group_id}/subgroups")
            for sg in subgroups:
                await self.force_delete_group(sg["id"])

            # Xóa group
            await self._request("DELETE", f"/groups/{group_id}")
            return {"deleted": True, "projects_deleted": len(projects)}
        except Exception as e:
            return {"deleted": False, "error": str(e)}

    def get_clone_url_with_token(self, http_url: str) -> str:
        """Tạo clone URL có embedded token."""
        # https://gitlab.com/user/repo.git -> https://oauth2:TOKEN@gitlab.com/user/repo.git
        if http_url.startswith("https://"):
            return http_url.replace("https://", f"https://oauth2:{self.token}@")
        elif http_url.startswith("http://"):
            return http_url.replace("http://", f"http://oauth2:{self.token}@")
        return http_url

    def build_clone_url(self, project_path: str) -> str:
        """Tạo clone URL từ base_url + project path (dùng URL user nhập, không dùng API response)."""
        url = f"{self.base_url}/{project_path}.git"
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
        """Lấy thống kê tổng số projects và groups."""
        try:
            # Count projects
            projects = await self._get_all_pages(
                "/projects",
                {"membership": "true", "simple": "true"}
            )
            # Count groups
            groups = await self._get_all_pages(
                "/groups",
                {"min_access_level": 10}
            )
            return {
                "total_projects": len(projects),
                "total_groups": len(groups)
            }
        except Exception:
            return {"total_projects": 0, "total_groups": 0}
