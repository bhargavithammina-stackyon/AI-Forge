import mimetypes
import os
import re
import socket
import struct
import uuid
from datetime import datetime
from pathlib import Path

from app.core.config import settings


class FileUploadService:
    """Service for handling file uploads, validation, and storage."""

    def __init__(self):
        self.upload_dir = Path(settings.upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.max_size_bytes = settings.max_upload_mb * 1024 * 1024

    def get_file_type(self, filename: str) -> str | None:
        """Determine file type from extension: image, video, code, table, pdf, or None."""
        ext = Path(filename).suffix.lstrip(".").lower()
        
        if ext in settings.allowed_image_types_list:
            return "image"
        elif ext in settings.allowed_video_types_list:
            return "video"
        elif ext in settings.allowed_code_types_list:
            return "code"
        elif ext in settings.allowed_table_types_list:
            return "table"
        elif ext in settings.allowed_pdf_types_list:
            return "pdf"
        return None

    def sanitize_filename(self, filename: str) -> str:
        """Normalize filename to avoid control chars and traversal edge-cases."""
        cleaned = filename.replace("\\", "/").split("/")[-1].strip()
        cleaned = re.sub(r"[^A-Za-z0-9._\- ()]", "_", cleaned)
        return cleaned or "file"

    def _looks_like_pdf(self, file_content: bytes) -> bool:
        return file_content.startswith(b"%PDF-")

    def _looks_like_image(self, file_content: bytes) -> bool:
        signatures = (
            b"\xff\xd8\xff",  # jpeg
            b"\x89PNG\r\n\x1a\n",  # png
            b"GIF87a",
            b"GIF89a",
            b"RIFF",  # webp starts with RIFF....WEBP
        )
        return any(file_content.startswith(sig) for sig in signatures)

    def _looks_like_video(self, file_content: bytes) -> bool:
        # Lightweight checks for common container signatures.
        return (
            (len(file_content) > 12 and file_content[4:8] == b"ftyp")  # mp4/mov
            or file_content.startswith(b"\x1A\x45\xDF\xA3")  # webm/mkv
            or file_content.startswith(b"RIFF")  # avi
        )

    def _validate_signature(self, file_type: str, file_content: bytes) -> tuple[bool, str]:
        if not settings.enforce_file_signatures:
            return True, ""

        if file_type == "pdf" and not self._looks_like_pdf(file_content):
            return False, "Invalid PDF signature"
        if file_type == "image" and not self._looks_like_image(file_content):
            return False, "Invalid image signature"
        if file_type == "video" and not self._looks_like_video(file_content):
            return False, "Invalid video signature"
        return True, ""

    def _scan_with_clamav(self, file_content: bytes) -> tuple[bool, str]:
        """Scan binary content via ClamAV INSTREAM protocol.

        Returns (is_safe, message). If scanning is disabled, returns safe.
        """
        if not settings.enable_malware_scan:
            return True, "malware-scan-disabled"

        try:
            with socket.create_connection(
                (settings.clamav_host, settings.clamav_port),
                timeout=settings.clamav_timeout_seconds,
            ) as sock:
                sock.sendall(b"zINSTREAM\x00")
                chunk_size = 16384
                for start in range(0, len(file_content), chunk_size):
                    chunk = file_content[start : start + chunk_size]
                    sock.sendall(struct.pack(">I", len(chunk)))
                    sock.sendall(chunk)
                sock.sendall(struct.pack(">I", 0))

                response = sock.recv(4096).decode("utf-8", errors="replace").strip()
                if "FOUND" in response:
                    return False, response
                if "OK" in response:
                    return True, response
                return False, f"Unexpected ClamAV response: {response}"
        except Exception as exc:
            if settings.enforce_malware_scan:
                return False, f"Malware scan failed: {exc}"
            return True, f"malware-scan-unavailable: {exc}"

    def get_malware_scanner_status(self) -> dict:
        """Return connectivity and configuration status for the malware scanner."""
        status = {
            "enabled": settings.enable_malware_scan,
            "enforced": settings.enforce_malware_scan,
            "engine": "clamav",
            "host": settings.clamav_host,
            "port": settings.clamav_port,
        }

        if not settings.enable_malware_scan:
            status["reachable"] = False
            status["detail"] = "Malware scanner is disabled by configuration"
            return status

        try:
            with socket.create_connection(
                (settings.clamav_host, settings.clamav_port),
                timeout=settings.clamav_timeout_seconds,
            ) as sock:
                sock.sendall(b"zPING\x00")
                response = sock.recv(128).decode("utf-8", errors="replace").strip()
                status["reachable"] = "PONG" in response
                status["detail"] = response or "No response"
                return status
        except Exception as exc:
            status["reachable"] = False
            status["detail"] = str(exc)
            return status

    async def validate_file(self, filename: str, file_size: int, file_type: str | None = None) -> tuple[bool, str]:
        """Validate file before upload. Returns (is_valid, error_message)."""
        if not filename:
            return False, "Filename is required"

        if file_size <= 0:
            return False, "File size must be greater than 0"

        if file_size > self.max_size_bytes:
            return False, f"File size exceeds maximum {settings.max_upload_mb}MB"

        # Determine file type
        detected_type = self.get_file_type(filename)
        if not detected_type:
            return False, f"File type not supported. Supported: images, videos, code, tables, PDFs"

        # Validate against allowed types
        ext = Path(filename).suffix.lstrip(".").lower()
        allowed_types = (
            settings.allowed_image_types_list
            + settings.allowed_video_types_list
            + settings.allowed_code_types_list
            + settings.allowed_table_types_list
            + settings.allowed_pdf_types_list
        )
        if ext not in allowed_types:
            return False, f"File extension '{ext}' not allowed"

        return True, ""

    async def save_file(self, filename: str, file_content: bytes) -> dict | None:
        """Save uploaded file and return attachment info. Returns None on failure."""
        filename = self.sanitize_filename(filename)

        # Validate
        is_valid, error_msg = await self.validate_file(filename, len(file_content))
        if not is_valid:
            raise ValueError(error_msg)

        # Extra signature validation for binary formats.
        file_type = self.get_file_type(filename)
        if not file_type:
            raise ValueError("Unsupported file type")
        valid_signature, signature_error = self._validate_signature(file_type, file_content)
        if not valid_signature:
            raise ValueError(signature_error)

        # Optional deep malware scan (ClamAV).
        is_safe, scan_msg = self._scan_with_clamav(file_content)
        if not is_safe:
            raise ValueError(f"File blocked by malware scan: {scan_msg}")

        # Generate unique filename
        file_id = str(uuid.uuid4())
        ext = Path(filename).suffix
        unique_filename = f"{file_id}{ext}"
        file_path = self.upload_dir / unique_filename

        # Save file
        try:
            file_path.write_bytes(file_content)
        except Exception as e:
            raise RuntimeError(f"Failed to save file: {str(e)}") from e

        return {
            "file_id": file_id,
            "file_name": filename,
            "file_type": file_type,
            "file_url": f"/api/files/{file_id}",
            "file_size": len(file_content),
            "upload_time": datetime.utcnow(),
        }

    async def get_file(self, file_id: str) -> tuple[bytes, str] | None:
        """Retrieve file by ID. Returns (file_bytes, mime_type) or None if not found."""
        # Find file with matching ID
        try:
            files = list(self.upload_dir.glob(f"{file_id}.*"))
            if not files:
                return None
            
            file_path = files[0]
            file_content = file_path.read_bytes()
            mime_type = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
            return file_content, mime_type
        except Exception as e:
            raise RuntimeError(f"Failed to retrieve file: {str(e)}") from e

    async def delete_file(self, file_id: str) -> bool:
        """Delete file by ID. Returns True if deleted, False if not found."""
        try:
            files = list(self.upload_dir.glob(f"{file_id}.*"))
            if not files:
                return False
            
            file_path = files[0]
            file_path.unlink()
            return True
        except Exception as e:
            raise RuntimeError(f"Failed to delete file: {str(e)}") from e


file_service = FileUploadService()
