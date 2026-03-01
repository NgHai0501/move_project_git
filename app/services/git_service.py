"""
Git Service - Handles git clone/push mirror operations.
"""
import asyncio
import os
import shutil
import tempfile
import logging
from typing import Optional, Tuple

logger = logging.getLogger(__name__)


class GitService:
    """Service để thực hiện các git operations (clone/push mirror)."""

    def __init__(self):
        self.temp_base = tempfile.gettempdir()

    async def _run_git_command(self, args: list, cwd: Optional[str] = None) -> Tuple[int, str, str]:
        """Chạy git command async và trả về (return_code, stdout, stderr)."""
        cmd = ["git"] + args
        logger.info(f"Running: {' '.join(cmd)}")

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=cwd
        )

        stdout, stderr = await process.communicate()
        stdout_str = stdout.decode("utf-8", errors="replace").strip()
        stderr_str = stderr.decode("utf-8", errors="replace").strip()

        if process.returncode != 0:
            logger.error(f"Git command failed: {stderr_str}")
        else:
            logger.info(f"Git command success: {stdout_str[:200]}")

        return process.returncode, stdout_str, stderr_str

    async def clone_mirror(self, source_url: str, project_name: str) -> Tuple[bool, str, str]:
        """
        Clone mirror từ source.
        Returns: (success, temp_dir_path, error_message)
        """
        temp_dir = os.path.join(self.temp_base, f"git_migration_{project_name}")

        # Clean up if exists from previous attempt
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)

        try:
            return_code, stdout, stderr = await self._run_git_command(
                ["clone", "--mirror", source_url, temp_dir]
            )

            if return_code != 0:
                return False, temp_dir, f"Clone thất bại: {stderr}"

            return True, temp_dir, ""

        except Exception as e:
            return False, temp_dir, f"Lỗi clone: {str(e)}"

    async def push_mirror(self, temp_dir: str, dest_url: str) -> Tuple[bool, str]:
        """
        Push mirror lên destination.
        Returns: (success, error_message)
        """
        try:
            return_code, stdout, stderr = await self._run_git_command(
                ["push", "--mirror", dest_url],
                cwd=temp_dir
            )

            if return_code != 0:
                return False, f"Push thất bại: {stderr}"

            return True, ""

        except Exception as e:
            return False, f"Lỗi push: {str(e)}"

    async def cleanup(self, temp_dir: str) -> None:
        """Xóa thư mục tạm sau khi migration xong."""
        try:
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)
                logger.info(f"Đã xóa thư mục tạm: {temp_dir}")
        except Exception as e:
            logger.warning(f"Không thể xóa thư mục tạm {temp_dir}: {str(e)}")

    async def check_git_installed(self) -> bool:
        """Kiểm tra git đã được cài đặt chưa."""
        try:
            return_code, stdout, _ = await self._run_git_command(["--version"])
            if return_code == 0:
                logger.info(f"Git version: {stdout}")
                return True
            return False
        except Exception:
            return False
