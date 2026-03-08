"""
Claude service — text-only content generation.
Uses claude-haiku for low cost. Never sends images to Claude.
Single API call returns caption + hashtags + CTA as JSON.
"""
import json
import re
from typing import Optional

import anthropic

from app.config import ANTHROPIC_API_KEY

_client: Optional[anthropic.Anthropic] = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    return _client


PLATFORM_LIMITS = {
    "instagram": {"caption_chars": 150, "hashtags": "5-8", "tone_note": "visual, inspirador"},
    "facebook": {"caption_chars": 300, "hashtags": "3-5", "tone_note": "informativo, cercano"},
}


def generate_content(
    brand: dict,
    topic: str,
    platform: str,
    extra_context: str = "",
) -> dict:
    """
    Generate social media content for a given topic and platform.

    Returns:
        {
            "caption": str,
            "hashtags": list[str],
            "cta": str,
            "short_text": str,   # 1-line overlay text for the image
        }
    """
    limits = PLATFORM_LIMITS.get(platform.lower(), PLATFORM_LIMITS["instagram"])

    extra = f"\nContexto adicional: {extra_context}" if extra_context else ""

    prompt = f"""Eres un experto en marketing digital para {brand['company_name']}, empresa de {brand['industry']}.
Tono de marca: {brand['tone']}.
Tagline: "{brand['tagline']}".
Web: {brand.get('website', '')}.{extra}

Crea contenido para {platform.upper()} sobre el tema: {topic}

Requisitos:
- caption: máximo {limits['caption_chars']} caracteres, tono {limits['tone_note']}
- hashtags: exactamente {limits['hashtags']} hashtags relevantes al sector y al tema (incluir # delante)
- cta: llamada a la acción breve (1 frase)
- short_text: frase muy corta (máx 6 palabras) para overlay sobre la imagen

Responde ÚNICAMENTE con JSON válido, sin texto adicional:
{{
  "caption": "...",
  "hashtags": ["#tag1", "#tag2"],
  "cta": "...",
  "short_text": "..."
}}"""

    client = _get_client()
    message = client.messages.create(
        model="claude-haiku-4-5",
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = message.content[0].text.strip()

    # Extract JSON even if Claude added surrounding text
    match = re.search(r"\{[\s\S]*\}", raw)
    if match:
        raw = match.group(0)

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        data = {
            "caption": raw[:limits["caption_chars"]],
            "hashtags": [],
            "cta": "",
            "short_text": topic[:30],
        }

    # Ensure hashtags is a list of strings
    if isinstance(data.get("hashtags"), list):
        data["hashtags"] = [str(h) for h in data["hashtags"]]
    else:
        data["hashtags"] = []

    return data
