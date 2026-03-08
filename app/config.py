import json
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent.parent
BRAND_CONFIG_PATH = BASE_DIR / "brand_config.json"
ASSETS_DIR = BASE_DIR / "assets"
CACHE_DIR = ASSETS_DIR / "cache"
OUTPUT_DIR = ASSETS_DIR / "output"

# Ensure asset directories exist
CACHE_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
GOOGLE_DRIVE_FOLDER_ID = os.getenv("GOOGLE_DRIVE_FOLDER_ID", "")
GOOGLE_CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")


def load_brand_config() -> dict:
    if BRAND_CONFIG_PATH.exists():
        with open(BRAND_CONFIG_PATH) as f:
            return json.load(f)
    return {
        "company_name": "Mi Empresa",
        "industry": "Software B2B",
        "tone": "profesional, cercano, innovador",
        "primary_color": "#1A73E8",
        "secondary_color": "#FFFFFF",
        "accent_color": "#FF6B35",
        "font_style": "bold",
        "tagline": "Construyendo el futuro juntos",
        "logo_path": "assets/logo.png",
        "website": "www.miempresa.com",
    }


def save_brand_config(config: dict) -> None:
    with open(BRAND_CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
