"""
Pydantic models for request/response data structures.
"""
from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum


# ==============================================================================
# Enums
# ==============================================================================

class GitPlatformType(str, Enum):
    """Loại Git platform."""
    GITLAB = "gitlab"
    GITHUB = "github"


class ProjectMigrationStatusEnum(str, Enum):
    """Trạng thái migration của từng project."""
    PENDING = "pending"       # Chờ xử lý
    CLONING = "cloning"       # Đang clone từ source
    PUSHING = "pushing"       # Đang push lên destination
    DONE = "done"             # Hoàn thành ✅
    CONFLICT = "conflict"     # Project đã tồn tại, chờ user quyết định
    SKIPPED = "skipped"       # User chọn bỏ qua ⚠️
    ERROR = "error"           # Lỗi ❌


class ConflictResolution(str, Enum):
    """Cách xử lý conflict."""
    OVERWRITE = "overwrite"   # Ghi đè
    SKIP = "skip"             # Bỏ qua


# ==============================================================================
# Git Platform Models
# ==============================================================================

class GitPlatformConfig(BaseModel):
    """Cấu hình kết nối Git platform."""
    type: GitPlatformType
    url: str
    token: str


class GroupInfo(BaseModel):
    """Thông tin group/organization."""
    id: int
    name: str
    full_path: str
    description: Optional[str] = ""
    parent_id: Optional[int] = None
    subgroups: List["GroupInfo"] = []
    project_count: Optional[int] = 0


class ProjectInfo(BaseModel):
    """Thông tin project/repository."""
    id: int
    name: str
    full_path: str
    description: Optional[str] = ""
    http_url: str
    ssh_url: Optional[str] = ""
    default_branch: Optional[str] = "main"
    size: Optional[int] = 0  # Size in KB
    group_path: Optional[str] = ""


# ==============================================================================
# Migration Models
# ==============================================================================

class MigrationRequest(BaseModel):
    """Yêu cầu bắt đầu migration."""
    project_ids: List[int] = Field(..., description="Danh sách ID project cần move")
    source_type: GitPlatformType
    source_url: str
    source_token: str
    dest_type: GitPlatformType
    dest_url: str
    dest_token: str
    dest_group_id: Optional[int] = Field(
        None,
        description="ID group đích. None = root level"
    )
    dest_group_path: Optional[str] = Field(
        None,
        description="Path group đích"
    )


class ProjectMigrationStatus(BaseModel):
    """Trạng thái migration của 1 project."""
    project_id: int
    project_name: str
    project_full_path: str
    status: ProjectMigrationStatusEnum = ProjectMigrationStatusEnum.PENDING
    error_message: Optional[str] = None
    dest_url: Optional[str] = None


class MigrationStatus(BaseModel):
    """Trạng thái tổng thể của migration job."""
    is_running: bool = False
    total: int = 0
    completed: int = 0
    current_project: Optional[str] = None
    projects: List[ProjectMigrationStatus] = []
    has_conflicts: bool = False
    summary: Optional[str] = None


class ConflictResolutionRequest(BaseModel):
    """Yêu cầu xử lý conflict."""
    project_id: int
    resolution: ConflictResolution


# ==============================================================================
# API Response Models
# ==============================================================================

class TokenCheckResult(BaseModel):
    """Kết quả kiểm tra token."""
    valid: bool
    username: Optional[str] = None
    platform: GitPlatformType
    permissions: List[str] = []
    missing_permissions: List[str] = []
    message: str = ""


class CreateGroupRequest(BaseModel):
    """Yêu cầu tạo group mới."""
    name: str
    parent_id: Optional[int] = None
    description: Optional[str] = ""


class ApiResponse(BaseModel):
    """Response chung cho API."""
    success: bool
    message: str = ""
    data: Optional[dict] = None
