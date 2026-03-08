from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pathlib import Path

from app.config import load_brand_config, save_brand_config

router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).parent.parent / "templates"))


@router.get("/brand", response_class=HTMLResponse)
async def brand_page(request: Request):
    brand = load_brand_config()
    return templates.TemplateResponse("brand.html", {"request": request, "brand": brand})


@router.post("/brand")
async def update_brand(
    request: Request,
    company_name: str = Form(...),
    industry: str = Form(...),
    tone: str = Form(...),
    primary_color: str = Form(...),
    secondary_color: str = Form(...),
    accent_color: str = Form("#FF6B35"),
    tagline: str = Form(...),
    website: str = Form(""),
):
    config = {
        "company_name": company_name,
        "industry": industry,
        "tone": tone,
        "primary_color": primary_color,
        "secondary_color": secondary_color,
        "accent_color": accent_color,
        "font_style": "bold",
        "tagline": tagline,
        "logo_path": load_brand_config().get("logo_path", "assets/logo.png"),
        "website": website,
    }
    save_brand_config(config)
    return RedirectResponse(url="/brand?saved=1", status_code=303)
