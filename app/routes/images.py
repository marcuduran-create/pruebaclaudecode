import mimetypes
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse, JSONResponse

from app.config import CACHE_DIR
from app.services import drive_service

router = APIRouter()


@router.get("/drive/images")
async def list_drive_images():
    """Return list of images from Google Drive folder."""
    files = drive_service.list_images()
    result = []
    for f in files:
        result.append(
            {
                "id": f["id"],
                "name": f["name"],
                "thumbnail": f.get("thumbnailLink", ""),
            }
        )
    return JSONResponse(content=result)


@router.get("/drive/download/{file_id}")
async def download_drive_image(file_id: str):
    """Download a Drive image to local cache and return it."""
    local_path = drive_service.download_image(file_id)
    if local_path is None or not local_path.exists():
        return JSONResponse(content={"error": "Could not download image"}, status_code=404)
    return FileResponse(str(local_path), media_type="image/jpeg")


@router.get("/assets/output/{filename}")
async def serve_output(filename: str):
    """Serve generated output images."""
    from app.config import OUTPUT_DIR
    path = OUTPUT_DIR / filename
    if not path.exists():
        return JSONResponse(content={"error": "Not found"}, status_code=404)
    return FileResponse(str(path), media_type="image/jpeg")
