"""
Migration Router - API endpoints for migration operations.
Sprint 2: Thêm undo endpoints + migrated projects list.
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import List, Dict
from app.auth import verify_credentials
from app.models import (
    MigrationRequest, MigrationStatus, ConflictResolutionRequest,
    ApiResponse
)
from app.services.migration_service import MigrationService

router = APIRouter(prefix="/api/migration", tags=["Migration"])

# Singleton migration service instance
migration_service = MigrationService()


@router.post("/start", response_model=ApiResponse)
async def start_migration(
    request: MigrationRequest,
    _user: str = Depends(verify_credentials)
):
    """Bắt đầu migration (chạy background task)."""
    global migration_service

    if migration_service.is_running():
        raise HTTPException(
            status_code=409,
            detail="Đang có một migration đang chạy. Vui lòng đợi hoàn thành."
        )

    # Create new migration service instance for new session
    migration_service = MigrationService()
    started = await migration_service.start_migration(request)

    if started:
        return ApiResponse(
            success=True,
            message=f"Đã bắt đầu migration {len(request.project_ids)} projects"
        )
    else:
        raise HTTPException(status_code=500, detail="Không thể bắt đầu migration")


@router.get("/status", response_model=MigrationStatus)
async def get_migration_status(
    _user: str = Depends(verify_credentials)
):
    """Lấy trạng thái migration hiện tại."""
    return migration_service.get_status()


@router.post("/resolve-conflict", response_model=ApiResponse)
async def resolve_conflict(
    request: ConflictResolutionRequest,
    _user: str = Depends(verify_credentials)
):
    """User xử lý conflict (ghi đè hoặc bỏ qua)."""
    try:
        migration_service.resolve_conflict(request.project_id, request.resolution)
        action = "ghi đè" if request.resolution.value == "overwrite" else "bỏ qua"
        return ApiResponse(
            success=True,
            message=f"Đã chọn {action} cho project ID {request.project_id}"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/logs", response_model=List[str])
async def get_migration_logs(
    _user: str = Depends(verify_credentials)
):
    """Lấy danh sách log entries."""
    return migration_service.get_logs()


@router.get("/migrated", response_model=List[Dict])
async def get_migrated_projects(
    _user: str = Depends(verify_credentials)
):
    """Lấy danh sách projects đã migrate thành công (cho undo)."""
    return migration_service.get_migrated_projects()


@router.post("/undo-all")
async def undo_all(
    _user: str = Depends(verify_credentials)
):
    """Undo tất cả projects đã migrate trong session này."""
    if migration_service.is_running():
        raise HTTPException(status_code=409, detail="Migration đang chạy, không thể undo")
    return await migration_service.undo_all()


@router.post("/undo/{project_id}")
async def undo_project(
    project_id: int,
    _user: str = Depends(verify_credentials)
):
    """Undo 1 project đã migrate."""
    if migration_service.is_running():
        raise HTTPException(status_code=409, detail="Migration đang chạy, không thể undo")
    return await migration_service.undo_project(project_id)
