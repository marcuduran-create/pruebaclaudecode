"""
Google Drive service — fetches brand images from a shared Drive folder.
Images are cached locally to avoid repeated downloads.
Auth: service account credentials (credentials.json).
"""
import os
from pathlib import Path
from typing import Optional

from app.config import CACHE_DIR, GOOGLE_CREDENTIALS_FILE, GOOGLE_DRIVE_FOLDER_ID

_drive_client = None


def _get_drive_client():
    global _drive_client
    if _drive_client is not None:
        return _drive_client

    creds_path = Path(GOOGLE_CREDENTIALS_FILE)
    if not creds_path.exists():
        return None

    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build

        creds = service_account.Credentials.from_service_account_file(
            str(creds_path),
            scopes=["https://www.googleapis.com/auth/drive.readonly"],
        )
        _drive_client = build("drive", "v3", credentials=creds, cache_discovery=False)
        return _drive_client
    except Exception as e:
        print(f"[Drive] Error building client: {e}")
        return None


def list_images(folder_id: Optional[str] = None) -> list[dict]:
    """Return list of image metadata from the Drive folder."""
    folder = folder_id or GOOGLE_DRIVE_FOLDER_ID
    if not folder:
        return []

    client = _get_drive_client()
    if client is None:
        return []

    try:
        query = (
            f"'{folder}' in parents"
            " and mimeType contains 'image/'"
            " and trashed = false"
        )
        result = (
            client.files()
            .list(
                q=query,
                fields="files(id, name, mimeType, thumbnailLink, size)",
                pageSize=50,
            )
            .execute()
        )
        return result.get("files", [])
    except Exception as e:
        print(f"[Drive] Error listing images: {e}")
        return []


def download_image(file_id: str) -> Optional[Path]:
    """Download a Drive file to local cache. Returns local path or None."""
    cached = CACHE_DIR / f"{file_id}.jpg"
    if cached.exists():
        return cached

    client = _get_drive_client()
    if client is None:
        return None

    try:
        from googleapiclient.http import MediaIoBaseDownload
        import io

        request = client.files().get_media(fileId=file_id)
        buf = io.BytesIO()
        downloader = MediaIoBaseDownload(buf, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()

        # Convert to JPEG via Pillow to normalise format + reduce size
        from PIL import Image

        buf.seek(0)
        img = Image.open(buf).convert("RGB")
        # Cap at 2000px on longest side to keep cache small
        img.thumbnail((2000, 2000), Image.LANCZOS)
        img.save(cached, "JPEG", quality=88, optimize=True)
        return cached
    except Exception as e:
        print(f"[Drive] Error downloading {file_id}: {e}")
        return None


def get_thumbnail_url(file: dict) -> str:
    """Return thumbnail URL for a Drive file dict (from list_images)."""
    return file.get("thumbnailLink", "")
