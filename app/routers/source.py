"""
Source Router - API endpoints for source Git platform.
Sprint 2: Thêm stats endpoint.
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import List
from app.auth import verify_credentials
from app.models import (
    GroupInfo, ProjectInfo, TokenCheckResult,
    GitPlatformType, ApiResponse
)
from app.services.gitlab_service import GitLabService
from app.services.github_service import GitHubService

router = APIRouter(prefix="/api/source", tags=["Source"])


def get_source_service(source_type: str, source_url: str, source_token: str):
    """Tạo service instance cho source."""
    if source_type == "gitlab":
        return GitLabService(source_url, source_token)
    elif source_type == "github":
        return GitHubService(source_url, source_token)
    else:
        raise HTTPException(status_code=400, detail=f"Loại platform không hợp lệ: {source_type}")


@router.get("/check", response_model=TokenCheckResult)
async def check_source_connection(
    source_type: str,
    source_url: str,
    source_token: str,
    _user: str = Depends(verify_credentials)
):
    """Kiểm tra kết nối và quyền token source."""
    service = get_source_service(source_type, source_url, source_token)
    return await service.check_token_permissions(is_source=True)


@router.get("/groups", response_model=List[GroupInfo])
async def list_source_groups(
    source_type: str,
    source_url: str,
    source_token: str,
    _user: str = Depends(verify_credentials)
):
    """Lấy danh sách groups/organizations từ source (tree structure)."""
    service = get_source_service(source_type, source_url, source_token)
    try:
        return await service.list_groups_recursive()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/projects", response_model=List[ProjectInfo])
async def list_source_root_projects(
    source_type: str,
    source_url: str,
    source_token: str,
    _user: str = Depends(verify_credentials)
):
    """Lấy danh sách projects ở root (personal, không thuộc group nào)."""
    service = get_source_service(source_type, source_url, source_token)
    try:
        return await service.list_personal_projects()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/groups/{group_id}/projects", response_model=List[ProjectInfo])
async def list_source_projects(
    group_id: int,
    source_type: str,
    source_url: str,
    source_token: str,
    _user: str = Depends(verify_credentials)
):
    """Lấy danh sách projects trong group."""
    service = get_source_service(source_type, source_url, source_token)
    try:
        return await service.list_projects(group_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats")
async def get_source_stats(
    source_type: str,
    source_url: str,
    source_token: str,
    _user: str = Depends(verify_credentials)
):
    """Lấy thống kê tổng số projects và groups ở source."""
    service = get_source_service(source_type, source_url, source_token)
    try:
        return await service.get_stats()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/projects/{project_id}")
async def delete_source_project(
    project_id: int,
    source_type: str,
    source_url: str,
    source_token: str,
    _user: str = Depends(verify_credentials)
):
    """Xóa project ở source."""
    service = get_source_service(source_type, source_url, source_token)
    try:
        if source_type == "gitlab":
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
async def delete_source_group(
    group_id: int,
    source_type: str,
    source_url: str,
    source_token: str,
    force: bool = False,
    _user: str = Depends(verify_credentials)
):
    """Xóa group ở source. force=true → xóa kèm tất cả nội dung."""
    service = get_source_service(source_type, source_url, source_token)
    try:
        if force:
            return await service.force_delete_group(group_id)
        return await service.delete_group(group_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
