"""
Destination Router - API endpoints for destination Git platform.
Sprint 2: Thêm stats endpoint.
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import List
from app.auth import verify_credentials
from app.models import (
    GroupInfo, ProjectInfo, TokenCheckResult, CreateGroupRequest,
    GitPlatformType, ApiResponse
)
from app.services.gitlab_service import GitLabService
from app.services.github_service import GitHubService

router = APIRouter(prefix="/api/dest", tags=["Destination"])


def get_dest_service(dest_type: str, dest_url: str, dest_token: str):
    """Tạo service instance cho destination."""
    if dest_type == "gitlab":
        return GitLabService(dest_url, dest_token)
    elif dest_type == "github":
        return GitHubService(dest_url, dest_token)
    else:
        raise HTTPException(status_code=400, detail=f"Loại platform không hợp lệ: {dest_type}")


@router.get("/check", response_model=TokenCheckResult)
async def check_dest_connection(
    dest_type: str,
    dest_url: str,
    dest_token: str,
    _user: str = Depends(verify_credentials)
):
    """Kiểm tra kết nối và quyền token destination."""
    service = get_dest_service(dest_type, dest_url, dest_token)
    return await service.check_token_permissions(is_source=False)


@router.get("/groups", response_model=List[GroupInfo])
async def list_dest_groups(
    dest_type: str,
    dest_url: str,
    dest_token: str,
    _user: str = Depends(verify_credentials)
):
    """Lấy danh sách groups/organizations từ destination."""
    service = get_dest_service(dest_type, dest_url, dest_token)
    try:
        return await service.list_groups_recursive()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/projects", response_model=List[ProjectInfo])
async def list_dest_root_projects(
    dest_type: str,
    dest_url: str,
    dest_token: str,
    _user: str = Depends(verify_credentials)
):
    """Lấy danh sách projects ở root (personal, không thuộc group nào)."""
    service = get_dest_service(dest_type, dest_url, dest_token)
    try:
        return await service.list_personal_projects()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/groups", response_model=GroupInfo)
async def create_dest_group(
    request: CreateGroupRequest,
    dest_type: str,
    dest_url: str,
    dest_token: str,
    _user: str = Depends(verify_credentials)
):
    """Tạo group/subgroup mới ở destination."""
    service = get_dest_service(dest_type, dest_url, dest_token)
    try:
        return await service.create_group(
            name=request.name,
            parent_id=request.parent_id,
            description=request.description or ""
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/groups/{group_id}/projects", response_model=List[ProjectInfo])
async def list_dest_projects(
    group_id: int,
    dest_type: str,
    dest_url: str,
    dest_token: str,
    _user: str = Depends(verify_credentials)
):
    """Lấy danh sách projects trong group ở destination."""
    service = get_dest_service(dest_type, dest_url, dest_token)
    try:
        return await service.list_projects(group_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats")
async def get_dest_stats(
    dest_type: str,
    dest_url: str,
    dest_token: str,
    _user: str = Depends(verify_credentials)
):
    """Lấy thống kê tổng số projects và groups ở destination."""
    service = get_dest_service(dest_type, dest_url, dest_token)
    try:
        return await service.get_stats()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/projects/{project_id}")
async def delete_dest_project(
    project_id: int,
    dest_type: str,
    dest_url: str,
    dest_token: str,
    _user: str = Depends(verify_credentials)
):
    """Xóa project ở destination."""
    service = get_dest_service(dest_type, dest_url, dest_token)
    try:
        if dest_type == "gitlab":
            success = await service.delete_project(project_id)
        else:
            raise HTTPException(status_code=400, detail="GitHub cần owner/repo_name, dùng endpoint khác")
        if success:
            return {"success": True, "message": f"Đã xóa project ID {project_id}"}
        return {"success": False, "message": "Không thể xóa project"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/groups/{group_id}")
async def delete_dest_group(
    group_id: int,
    dest_type: str,
    dest_url: str,
    dest_token: str,
    force: bool = False,
    _user: str = Depends(verify_credentials)
):
    """Xóa group ở destination. force=true → xóa kèm tất cả nội dung."""
    service = get_dest_service(dest_type, dest_url, dest_token)
    try:
        if force:
            return await service.force_delete_group(group_id)
        return await service.delete_group(group_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
