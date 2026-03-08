from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import BASE_DIR, load_brand_config
from app.routes import brand, content, images

app = FastAPI(title="Social Media Content Generator")

# Static files
app.mount(
    "/static",
    StaticFiles(directory=str(BASE_DIR / "app" / "static")),
    name="static",
)

# Output images served directly
app.mount(
    "/assets",
    StaticFiles(directory=str(BASE_DIR / "assets")),
    name="assets",
)

templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))

# Routers
app.include_router(brand.router)
app.include_router(images.router)
app.include_router(content.router)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    brand_cfg = load_brand_config()
    return templates.TemplateResponse(
        "index.html", {"request": request, "brand": brand_cfg}
    )


@app.get("/generator", response_class=HTMLResponse)
async def generator_page(request: Request):
    brand_cfg = load_brand_config()
    return templates.TemplateResponse(
        "generator.html", {"request": request, "brand": brand_cfg}
    )
