"""Stage 1b — OpenAI image generation of 3D home visualisations from analysis prompts.

Uses the Images API (gpt-image-1 by default; dall-e-3 if your account still has it).
"""

from __future__ import annotations

import base64
import time
from pathlib import Path
from typing import Any
from urllib.request import urlretrieve

from openai import OpenAI

from .config import IMAGE_MODEL, require_openai_key

# Default views we always try to generate
DEFAULT_VIEWS = (
    "isometric_cutaway",
    "exterior_street",
    "ground_floor_3d",
    "first_floor_3d",
)

VIEW_FALLBACK_TEMPLATES = {
    "isometric_cutaway": (
        "Architectural isometric cutaway 3D model of a British two-storey house "
        "at Holyoake Walk, Ealing: ground floor reception and kitchen opening to "
        "rear garden, first floor three bedrooms and bathroom, staircase at the front. "
        "Accurate room proportions, soft daylight, clean white walls, natural timber floors, "
        "no text, no labels, no floor plan drawings, high-end real-estate visualisation."
    ),
    "exterior_street": (
        "Photoreal 3/4 exterior view of a modest London suburban two-storey terraced or "
        "semi-detached house on a quiet residential walk in Ealing, brick facade, white "
        "window frames, front door, pitched roof, neat frontage, soft overcast British daylight, "
        "no text, architectural photography."
    ),
    "ground_floor_3d": (
        "3D dollhouse cutaway of the ground floor only of a London house: entrance, stairs up, "
        "kitchen on the left, large reception room opening to rear garden, realistic furniture, "
        "daylight, no text labels."
    ),
    "first_floor_3d": (
        "3D dollhouse cutaway of the first floor only of a London house: landing, three bedrooms, "
        "family bathroom with bath, realistic furniture, soft daylight, no text labels."
    ),
}


def _resolve_prompts(analysis: dict[str, Any]) -> dict[str, str]:
    prompts = dict(analysis.get("dalle_prompts") or {})
    suffix = (
        " Style: premium architectural visualisation. "
        "Absolutely no text, captions, watermarks, logos, dimension labels, "
        "or 2D floor-plan overlays in the image."
    )
    resolved: dict[str, str] = {}
    for key in DEFAULT_VIEWS:
        base = (prompts.get(key) or VIEW_FALLBACK_TEMPLATES[key]).strip()
        if "no text" not in base.lower():
            base = base.rstrip(".") + "." + suffix
        resolved[key] = base[:3900]
    return resolved


def _is_gpt_image(model: str) -> bool:
    return model.startswith("gpt-image") or model.startswith("chatgpt-image")


def _save_image(item: Any, dest: Path) -> str | None:
    """Save image from url or b64_json; return url if present."""
    url = getattr(item, "url", None)
    b64 = getattr(item, "b64_json", None)
    if url:
        urlretrieve(url, dest)
        return url
    if b64:
        dest.write_bytes(base64.b64decode(b64))
    return url


def generate_3d_views(
    analysis: dict[str, Any],
    output_dir: Path,
    *,
    model: str | None = None,
    size: str | None = None,
    quality: str | None = None,
    views: tuple[str, ...] | None = None,
) -> list[dict[str, Any]]:
    """Generate 3D visualisations for each view; write PNGs to output_dir."""
    client = OpenAI(api_key=require_openai_key())
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    model_name = model or IMAGE_MODEL
    prompts = _resolve_prompts(analysis)
    selected = views or DEFAULT_VIEWS
    results: list[dict[str, Any]] = []

    # gpt-image-* supports 1024x1024 / 1536x1024 / 1024x1536 and quality low|medium|high
    # classic dall-e-3 used 1024x1024 / 1792x1024 / 1024x1792 and quality standard|hd
    if size is None:
        size = "1536x1024" if _is_gpt_image(model_name) else "1792x1024"
    if quality is None:
        quality = "high" if _is_gpt_image(model_name) else "hd"

    for i, view in enumerate(selected):
        prompt = prompts.get(view)
        if not prompt:
            continue
        print(f"  [{i + 1}/{len(selected)}] {model_name} → {view} ...")
        kwargs: dict[str, Any] = {
            "model": model_name,
            "prompt": prompt,
            "size": size,
            "n": 1,
        }
        if quality:
            kwargs["quality"] = quality

        try:
            response = client.images.generate(**kwargs)
        except Exception as first_err:
            # Retry once without quality if the parameter is rejected
            if quality and "quality" in str(first_err).lower():
                kwargs.pop("quality", None)
                response = client.images.generate(**kwargs)
            else:
                raise

        item = response.data[0]
        filename = f"3d_{view}.png"
        dest = output_dir / filename
        url = _save_image(item, dest)
        revised = getattr(item, "revised_prompt", None)
        results.append(
            {
                "view": view,
                "prompt": prompt,
                "revised_prompt": revised,
                "url": url,
                "path": str(dest.resolve()) if dest.exists() else None,
                "size": size,
                "quality": quality,
                "model": model_name,
            }
        )
        if i < len(selected) - 1:
            time.sleep(1.0)

    return results
