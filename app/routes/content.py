from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.config import load_brand_config
from app.services import claude_service, drive_service, image_service

router = APIRouter()


class GenerateRequest(BaseModel):
    drive_file_id: str
    topic: str
    platform: str  # "instagram" or "facebook"
    extra_context: str = ""


@router.post("/generate")
async def generate_post(req: GenerateRequest):
    """
    Full pipeline:
    1. Download Drive image to cache (or reuse cached)
    2. Generate text content with Claude (text-only, no image tokens)
    3. Compose image with Pillow locally
    4. Return content + image URL
    """
    if req.platform.lower() not in ("instagram", "facebook"):
        raise HTTPException(status_code=400, detail="platform must be 'instagram' or 'facebook'")

    # 1. Get local image path
    local_image = drive_service.download_image(req.drive_file_id)
    if local_image is None:
        raise HTTPException(
            status_code=404,
            detail="No se pudo descargar la imagen de Drive. Verifica las credenciales y el folder ID.",
        )

    # 2. Generate text with Claude (no image bytes sent)
    brand = load_brand_config()
    try:
        content = claude_service.generate_content(
            brand=brand,
            topic=req.topic,
            platform=req.platform,
            extra_context=req.extra_context,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generando contenido: {e}")

    # 3. Compose image locally with Pillow
    try:
        out_path = image_service.compose_image(
            source_path=local_image,
            short_text=content.get("short_text", req.topic),
            cta=content.get("cta", ""),
            platform=req.platform,
            brand=brand,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error componiendo imagen: {e}")

    return JSONResponse(
        content={
            "caption": content.get("caption", ""),
            "hashtags": content.get("hashtags", []),
            "cta": content.get("cta", ""),
            "short_text": content.get("short_text", ""),
            "image_url": f"/assets/output/{out_path.name}",
            "download_url": f"/assets/output/{out_path.name}",
        }
    )
