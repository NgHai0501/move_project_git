"""
Migration Service - Orchestrates the migration process.
Xử lý tuần tự (1 repo/lần), ghi log, progress tracking.
Sprint 2: Clone trước → tạo project sau, cleanup khi fail, undo support.
"""
import asyncio
import logging
import os
from datetime import datetime
from typing import List, Optional, Dict

from app.models import (
    MigrationRequest, MigrationStatus, ProjectMigrationStatus,
    ProjectMigrationStatusEnum, ConflictResolution, ProjectInfo,
    GitPlatformType
)
from app.services.gitlab_service import GitLabService
from app.services.github_service import GitHubService
from app.services.git_service import GitService

logger = logging.getLogger(__name__)


class MigrationService:
    """Service điều phối quá trình migration."""

    def __init__(self):
        self.status = MigrationStatus()
        self.git_service = GitService()
        self._source_service = None
        self._dest_service = None
        self._migration_request: Optional[MigrationRequest] = None
        self._conflict_event = asyncio.Event()
        self._conflict_resolution: Optional[ConflictResolution] = None
        self._log_file = None
        self._log_entries: List[str] = []
        # Sprint 2: Track migrated projects for undo
        self._migrated_projects: List[Dict] = []

    def _get_service(self, platform_type: GitPlatformType, url: str, token: str):
        """Tạo service instance dựa trên loại platform."""
        if platform_type == GitPlatformType.GITLAB:
            return GitLabService(url, token)
        elif platform_type == GitPlatformType.GITHUB:
            return GitHubService(url, token)
        else:
            raise ValueError(f"Platform không được hỗ trợ: {platform_type}")

    def _init_log_file(self):
        """Tạo file log cho migration session."""
        log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
        os.makedirs(log_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_path = os.path.join(log_dir, f"migration_{timestamp}.log")
        self._log_file = log_path

        # Setup file handler
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setLevel(logging.INFO)
        formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        self._add_log(f"=== Bắt đầu Migration Session ===")
        self._add_log(f"Source: {self._migration_request.source_type} - {self._migration_request.source_url}")
        self._add_log(f"Destination: {self._migration_request.dest_type} - {self._migration_request.dest_url}")
        self._add_log(f"Số project cần move: {len(self._migration_request.project_ids)}")

    def _add_log(self, message: str, level: str = "INFO"):
        """Thêm log entry vào bộ nhớ và file."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        entry = f"[{timestamp}] {message}"
        self._log_entries.append(entry)

        if level == "ERROR":
            logger.error(message)
        elif level == "WARNING":
            logger.warning(message)
        else:
            logger.info(message)

    def get_status(self) -> MigrationStatus:
        """Lấy trạng thái hiện tại."""
        return self.status

    def get_logs(self) -> List[str]:
        """Lấy danh sách log entries."""
        return self._log_entries

    def is_running(self) -> bool:
        """Kiểm tra migration đang chạy không."""
        return self.status.is_running

    def get_migrated_projects(self) -> List[Dict]:
        """Lấy danh sách projects đã migrate thành công (cho undo)."""
        return self._migrated_projects

    async def start_migration(self, request: MigrationRequest) -> bool:
        """Bắt đầu migration (chạy background)."""
        if self.status.is_running:
            return False

        self._migration_request = request
        self._source_service = self._get_service(
            request.source_type, request.source_url, request.source_token
        )
        self._dest_service = self._get_service(
            request.dest_type, request.dest_url, request.dest_token
        )

        # Reset status
        self.status = MigrationStatus(
            is_running=True,
            total=len(request.project_ids),
            completed=0,
            projects=[]
        )
        self._log_entries = []
        self._migrated_projects = []

        # Initialize log file
        self._init_log_file()

        # Start migration in background
        asyncio.create_task(self._run_migration())
        return True

    async def _run_migration(self):
        """Chạy migration tuần tự cho từng project."""
        try:
            # Fetch project details from source
            self._add_log("Đang lấy thông tin projects từ source...")
            projects = []
            for pid in self._migration_request.project_ids:
                try:
                    project = await self._source_service.get_project(pid)
                    projects.append(project)
                    self.status.projects.append(
                        ProjectMigrationStatus(
                            project_id=project.id,
                            project_name=project.name,
                            project_full_path=project.full_path,
                            status=ProjectMigrationStatusEnum.PENDING
                        )
                    )
                except Exception as e:
                    self._add_log(f"Lỗi lấy thông tin project ID {pid}: {str(e)}", "ERROR")
                    self.status.projects.append(
                        ProjectMigrationStatus(
                            project_id=pid,
                            project_name=f"Unknown (ID: {pid})",
                            project_full_path="",
                            status=ProjectMigrationStatusEnum.ERROR,
                            error_message=str(e)
                        )
                    )
                    self.status.completed += 1

            self._add_log(f"Tìm thấy {len(projects)} projects để migrate")

            # Process each project sequentially
            for i, project in enumerate(projects):
                project_status = self._find_project_status(project.id)
                if not project_status:
                    continue

                self.status.current_project = project.name
                self._add_log(f"--- [{i+1}/{len(projects)}] Bắt đầu: {project.full_path} ---")

                await self._migrate_single_project(project, project_status)

                self.status.completed += 1
                self._add_log(f"--- [{i+1}/{len(projects)}] Kết thúc: {project.full_path} → {project_status.status.value} ---")

            # Generate summary
            self._generate_summary()

        except Exception as e:
            self._add_log(f"Lỗi nghiêm trọng: {str(e)}", "ERROR")
        finally:
            self.status.is_running = False
            self.status.current_project = None
            self._add_log("=== Kết thúc Migration Session ===")

    async def _migrate_single_project(self, project: ProjectInfo,
                                       project_status: ProjectMigrationStatus):
        """
        Sprint 2 - Flow mới:
        ① Clone mirror từ source
        ② Check exists ở dest
        ③ Tạo project ở dest
        ④ Push mirror
        ⑤ Cleanup temp dir
        Nếu clone fail → không tạo project trống
        Nếu push fail → xóa project ở dest
        """
        temp_dir = None
        dest_project = None
        snapshot_dir = None
        resolution = None

        try:
            # Step 1: Clone mirror từ source TRƯỚC
            project_status.status = ProjectMigrationStatusEnum.CLONING
            self._add_log(f"📥 Đang clone '{project.name}' từ source...")

            source_clone_url = self._source_service.build_clone_url(project.full_path)
            success, temp_dir, error = await self.git_service.clone_mirror(
                source_clone_url, project.name
            )

            if not success:
                project_status.status = ProjectMigrationStatusEnum.ERROR
                project_status.error_message = error
                self._add_log(f"❌ Clone thất bại: {error}", "ERROR")
                if temp_dir:
                    await self.git_service.cleanup(temp_dir)
                return

            self._add_log(f"✅ Clone thành công: {project.name}")

            # Step 2: Check if project exists at destination
            exists = await self._check_dest_project_exists(project)

            if exists:
                self._add_log(f"⚠️ Project '{project.name}' đã tồn tại ở destination!", "WARNING")
                project_status.status = ProjectMigrationStatusEnum.CONFLICT
                self.status.has_conflicts = True

                # Wait for user to resolve conflict
                self._add_log(f"⏳ Đang chờ user xử lý conflict cho '{project.name}'...")
                self._conflict_event.clear()
                await self._conflict_event.wait()

                resolution = self._conflict_resolution
                self._conflict_resolution = None
                self.status.has_conflicts = False  # Reset ngay sau khi resolve

                if resolution == ConflictResolution.SKIP:
                    project_status.status = ProjectMigrationStatusEnum.SKIPPED
                    self._add_log(f"⚠️ Bỏ qua '{project.name}' theo yêu cầu user")
                    await self.git_service.cleanup(temp_dir)
                    return
                elif resolution == ConflictResolution.OVERWRITE:
                    self._add_log(f"🔄 Ghi đè '{project.name}' theo yêu cầu user")

                    # Sprint 5: Snapshot project cũ trước khi xóa
                    self._add_log(f"📸 Đang lưu snapshot project cũ...")
                    # CRITICAL: dùng DEST path, không dùng source path
                    dest_path = self._build_dest_path(project.name)
                    snapshot_url = self._dest_service.build_clone_url(dest_path)
                    snap_ok, snapshot_dir, snap_err = await self.git_service.clone_mirror(
                        snapshot_url, f"snapshot_{project.id}"
                    )
                    if snap_ok:
                        self._add_log(f"✅ Đã lưu snapshot: {snapshot_dir}")
                    else:
                        self._add_log(f"⚠️ Không lưu được snapshot: {snap_err}", "WARNING")
                        snapshot_dir = None

                    # Delete existing project at destination
                    await self._delete_dest_project(project)

            # Step 3: Create project at destination
            dest_project = await self._create_dest_project(project)
            if not dest_project:
                project_status.status = ProjectMigrationStatusEnum.ERROR
                project_status.error_message = "Không thể tạo project ở destination"
                await self.git_service.cleanup(temp_dir)
                return

            # Step 4: Push mirror to destination
            # BUG #5 FIX: dùng build_clone_url thay vì get_clone_url_with_token(dest_project.http_url)
            # để tránh URL container ID trong Docker
            project_status.status = ProjectMigrationStatusEnum.PUSHING
            self._add_log(f"📤 Đang push '{project.name}' lên destination...")

            dest_clone_url = self._dest_service.build_clone_url(dest_project.full_path)
            success, error = await self.git_service.push_mirror(temp_dir, dest_clone_url)

            if not success:
                project_status.status = ProjectMigrationStatusEnum.ERROR
                project_status.error_message = error
                self._add_log(f"❌ Push thất bại: {error}", "ERROR")

                # BUG #2 FIX: Cleanup project trống ở dest khi push fail
                self._add_log(f"🗑️ Đang xóa project trống ở destination...")
                await self._cleanup_failed_dest_project(dest_project)

                await self.git_service.cleanup(temp_dir)
                return

            # Step 5: Cleanup temp dir
            await self.git_service.cleanup(temp_dir)

            project_status.status = ProjectMigrationStatusEnum.DONE
            # Tạo dest_url từ user URL thay vì API response
            dest_url = f"{self._dest_service.base_url}/{dest_project.full_path}"
            project_status.dest_url = dest_url
            self._add_log(f"✅ Hoàn thành: {project.name} → {dest_url}")

            # Track for undo
            undo_data = {
                "project_id": project.id,
                "project_name": project.name,
                "dest_project_id": dest_project.id,
                "dest_full_path": dest_project.full_path,
                "dest_url": dest_url,
                "dest_group_id": self._migration_request.dest_group_id,
                "dest_group_path": self._migration_request.dest_group_path,
                "migrated_at": datetime.now().isoformat(),
                "was_overwrite": exists and resolution == ConflictResolution.OVERWRITE if exists else False,
                "snapshot_dir": snapshot_dir if exists and resolution == ConflictResolution.OVERWRITE else None
            }
            self._migrated_projects.append(undo_data)

        except Exception as e:
            project_status.status = ProjectMigrationStatusEnum.ERROR
            project_status.error_message = str(e)
            self._add_log(f"❌ Lỗi migrate '{project.name}': {str(e)}", "ERROR")
            if temp_dir:
                await self.git_service.cleanup(temp_dir)

    async def _cleanup_failed_dest_project(self, dest_project: ProjectInfo):
        """Xóa project trống ở dest khi push fail."""
        try:
            if isinstance(self._dest_service, GitLabService):
                await self._dest_service.delete_project(dest_project.id)
                self._add_log(f"🗑️ Đã xóa project trống: {dest_project.full_path}")
            elif isinstance(self._dest_service, GitHubService):
                parts = dest_project.full_path.split("/")
                if len(parts) >= 2:
                    await self._dest_service.delete_project(parts[0], parts[1])
                    self._add_log(f"🗑️ Đã xóa repo trống: {dest_project.full_path}")
        except Exception as e:
            # Log warning but continue migration (Q3 answer)
            self._add_log(f"⚠️ Không thể xóa project trống ở dest: {str(e)}", "WARNING")

    async def _check_dest_project_exists(self, project: ProjectInfo) -> bool:
        """Kiểm tra project đã tồn tại ở destination chưa."""
        try:
            if isinstance(self._dest_service, GitLabService):
                dest_path = self._build_dest_path(project.name)
                return await self._dest_service.check_project_exists(dest_path)
            elif isinstance(self._dest_service, GitHubService):
                owner = self._migration_request.dest_group_path or ""
                if not owner:
                    # Get current user
                    result = await self._dest_service.check_token_permissions()
                    owner = result.username or ""
                return await self._dest_service.check_project_exists(owner, project.name)
        except Exception:
            return False

    async def _delete_dest_project(self, project: ProjectInfo):
        """Xóa project ở destination (khi ghi đè)."""
        try:
            if isinstance(self._dest_service, GitLabService):
                dest_path = self._build_dest_path(project.name)
                import urllib.parse
                encoded = urllib.parse.quote(dest_path, safe="")
                response = await self._dest_service._request("GET", f"/projects/{encoded}")
                project_data = response.json()
                await self._dest_service.delete_project(project_data["id"])
                self._add_log(f"🗑️ Đã xóa project cũ ở destination: {dest_path}")
                # Wait a bit for deletion to propagate
                await asyncio.sleep(2)
            elif isinstance(self._dest_service, GitHubService):
                owner = self._migration_request.dest_group_path or ""
                if not owner:
                    result = await self._dest_service.check_token_permissions()
                    owner = result.username or ""
                await self._dest_service.delete_project(owner, project.name)
                self._add_log(f"🗑️ Đã xóa repo cũ ở destination: {owner}/{project.name}")
                await asyncio.sleep(2)
        except Exception as e:
            self._add_log(f"⚠️ Không thể xóa project cũ: {str(e)}", "WARNING")

    async def _create_dest_project(self, project: ProjectInfo) -> Optional[ProjectInfo]:
        """Tạo project mới ở destination."""
        try:
            if isinstance(self._dest_service, GitLabService):
                namespace_id = self._migration_request.dest_group_id
                return await self._dest_service.create_project(
                    project.name, namespace_id
                )
            elif isinstance(self._dest_service, GitHubService):
                org_name = self._migration_request.dest_group_path
                return await self._dest_service.create_project(
                    project.name, org_name if org_name else None
                )
        except Exception as e:
            self._add_log(f"❌ Lỗi tạo project '{project.name}': {str(e)}", "ERROR")
            return None

    def _build_dest_path(self, project_name: str) -> str:
        """Xây dựng path đầy đủ ở destination."""
        if self._migration_request.dest_group_path:
            return f"{self._migration_request.dest_group_path}/{project_name}"
        return project_name

    def _find_project_status(self, project_id: int) -> Optional[ProjectMigrationStatus]:
        """Tìm status object theo project ID."""
        for ps in self.status.projects:
            if ps.project_id == project_id:
                return ps
        return None

    def resolve_conflict(self, project_id: int, resolution: ConflictResolution):
        """User xử lý conflict."""
        self._conflict_resolution = resolution
        # Reset has_conflicts ngay khi user resolve → tránh polling show modal lần 2
        self.status.has_conflicts = False
        self._add_log(
            f"User chọn {'ghi đè' if resolution == ConflictResolution.OVERWRITE else 'bỏ qua'} "
            f"cho project ID {project_id}"
        )
        self._conflict_event.set()

    def _generate_summary(self):
        """Tạo tổng kết migration."""
        done = sum(1 for p in self.status.projects if p.status == ProjectMigrationStatusEnum.DONE)
        skipped = sum(1 for p in self.status.projects if p.status == ProjectMigrationStatusEnum.SKIPPED)
        errors = sum(1 for p in self.status.projects if p.status == ProjectMigrationStatusEnum.ERROR)

        summary = f"✅ Thành công: {done} | ⚠️ Bỏ qua: {skipped} | ❌ Lỗi: {errors} | Tổng: {self.status.total}"
        self.status.summary = summary
        self._add_log(f"=== TỔNG KẾT: {summary} ===")

        # List error projects
        error_projects = [p for p in self.status.projects if p.status == ProjectMigrationStatusEnum.ERROR]
        if error_projects:
            self._add_log("--- Danh sách project bị lỗi ---")
            for p in error_projects:
                self._add_log(f"  ❌ {p.project_name}: {p.error_message}")

    # ==============================================================================
    # UNDO Feature
    # ==============================================================================

    async def undo_all(self) -> dict:
        """Undo tất cả projects đã migrate trong session này."""
        if not self._migrated_projects:
            return {"success": False, "message": "Không có project nào để undo"}

        results = {"success": True, "undone": [], "failed": []}

        for mp in self._migrated_projects[:]:  # Copy list to iterate safely
            try:
                await self._undo_single(mp)
                results["undone"].append(mp["project_name"])
                self._migrated_projects.remove(mp)
                self._add_log(f"↩️ Undo thành công: {mp['project_name']}")
            except Exception as e:
                results["failed"].append({"name": mp["project_name"], "error": str(e)})
                self._add_log(f"❌ Undo thất bại: {mp['project_name']}: {str(e)}", "ERROR")

        if results["failed"]:
            results["success"] = False
            results["message"] = f"Undo: {len(results['undone'])} thành công, {len(results['failed'])} thất bại"
        else:
            results["message"] = f"Đã undo {len(results['undone'])} projects thành công"

        return results

    async def undo_project(self, project_id: int) -> dict:
        """Undo 1 project đã migrate."""
        mp = next((p for p in self._migrated_projects if p["project_id"] == project_id), None)
        if not mp:
            return {"success": False, "message": f"Không tìm thấy project ID {project_id} trong danh sách đã migrate"}

        try:
            await self._undo_single(mp)
            self._migrated_projects.remove(mp)
            self._add_log(f"↩️ Undo thành công: {mp['project_name']}")
            return {"success": True, "message": f"Đã undo '{mp['project_name']}' thành công"}
        except Exception as e:
            self._add_log(f"❌ Undo thất bại: {mp['project_name']}: {str(e)}", "ERROR")
            return {"success": False, "message": f"Undo thất bại: {str(e)}"}

    async def _undo_single(self, migrated_project: dict):
        """Undo 1 project: xóa, nếu overwrite thì restore snapshot."""
        # Xóa project hiện tại ở dest
        if isinstance(self._dest_service, GitLabService):
            await self._dest_service.delete_project(migrated_project["dest_project_id"])
        elif isinstance(self._dest_service, GitHubService):
            parts = migrated_project["dest_full_path"].split("/")
            if len(parts) >= 2:
                await self._dest_service.delete_project(parts[0], parts[1])
            else:
                raise Exception(f"Invalid path: {migrated_project['dest_full_path']}")

        # Sprint 5: Nếu có snapshot → khôi phục bản gốc
        snapshot_dir = migrated_project.get("snapshot_dir")
        if snapshot_dir and os.path.exists(snapshot_dir):
            self._add_log(f"📸 Đang khôi phục bản gốc từ snapshot...")
            # Đợi GitLab xử lý delete xong
            await asyncio.sleep(5)
            try:
                # Tạo lại project ở dest đúng group
                if isinstance(self._dest_service, GitLabService):
                    namespace_id = migrated_project.get("dest_group_id")
                    dest_project = await self._dest_service.create_project(
                        migrated_project["project_name"], namespace_id
                    )
                elif isinstance(self._dest_service, GitHubService):
                    org_name = migrated_project.get("dest_group_path")
                    dest_project = await self._dest_service.create_project(
                        migrated_project["project_name"], org_name if org_name else None
                    )
                else:
                    dest_project = None

                if dest_project:
                    # Push snapshot → dest
                    dest_clone_url = self._dest_service.build_clone_url(dest_project.full_path)
                    success, error = await self.git_service.push_mirror(snapshot_dir, dest_clone_url)
                    if success:
                        self._add_log(f"✅ Đã khôi phục bản gốc: {migrated_project['project_name']}")
                    else:
                        self._add_log(f"❌ Khôi phục snapshot thất bại: {error}", "ERROR")
                else:
                    self._add_log(f"❌ Không thể tạo lại project để khôi phục", "ERROR")
            except Exception as e:
                self._add_log(f"❌ Lỗi khôi phục snapshot: {str(e)}", "ERROR")
            finally:
                # Dọn snapshot
                await self.git_service.cleanup(snapshot_dir)
