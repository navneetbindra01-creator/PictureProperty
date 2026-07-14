"""Stage 1a — GPT-4o vision analysis of a 2D floor plan."""

from __future__ import annotations

import base64
import json
import mimetypes
import re
from pathlib import Path
from typing import Any

from openai import OpenAI

from .config import GPT_VISION_MODEL, require_openai_key

ANALYSIS_SCHEMA_HINT = """
Return ONLY valid JSON (no markdown fences) with this shape:
{
  "property_summary": "1-2 sentence overview",
  "storeys": 2,
  "approx_gia_sqm": 75,
  "approx_gia_sqft": 807,
  "orientation_notes": "compass / North arrow notes if present",
  "floors": [
    {
      "name": "Ground Floor",
      "gross_internal_area_note": "391 sq ft",
      "rooms": [
        {
          "id": "gf_reception",
          "name": "Reception",
          "type": "living_room",
          "dimensions_imperial": "20'6 x 11'6",
          "dimensions_metric": "6.3m x 3.5m",
          "features": ["bay window", "door to garden"],
          "adjacencies": ["kitchen", "stairs", "entrance"],
          "notes": ""
        }
      ],
      "circulation": ["stairs up at front left", "entrance hall"],
      "outdoor": [
        {
          "id": "garden",
          "name": "Garden",
          "dimensions_imperial": "32'4 x 21'",
          "dimensions_metric": "9.9m x 6.4m",
          "notes": "rear garden with hatched area on plan"
        }
      ]
    }
  ],
  "layout_narrative": "How the home flows room-to-room for a 3D artist",
  "exterior_massing": "Describe the likely 2-storey terraced/semi form, roof, facade openings implied by the plan",
  "dalle_prompts": {
    "isometric_cutaway": "Detailed prompt for an isometric 3D cutaway of the whole house showing both floors and garden...",
    "exterior_street": "Detailed prompt for a photoreal exterior 3/4 view of the house...",
    "ground_floor_3d": "Detailed prompt for a 3D dollhouse view of ground floor only...",
    "first_floor_3d": "Detailed prompt for a 3D dollhouse view of first floor only..."
  },
  "rooms_for_stage2": [
    {
      "id": "gf_reception",
      "name": "Reception",
      "floor": "Ground Floor",
      "type": "living_room",
      "refurb_brief_luxury": "Short brief for a luxury hotel finish",
      "refurb_brief_tenant": "Short brief for a clean durable tenant finish"
    }
  ]
}
"""

SYSTEM_PROMPT = """You are an expert residential architect and property visualiser.
You analyse UK estate-agent floor plans (imperial + metric dimensions) and produce
structured data that will drive DALL·E 3 photoreal / architectural 3D renders.

Be precise about room names, sizes, adjacencies, stairs, doors, and outdoor space.
When drafting dalle_prompts:
- Specify camera angle, lighting, materials, architectural style (London suburban terraced/semi).
- Insist on accurate relative room proportions from the plan.
- No text, labels, watermarks, or floor-plan overlays in the generated image.
- Prefer clean architectural visualisation quality, daylight, soft shadows.
"""


def _image_data_url(path: Path) -> str:
    mime, _ = mimetypes.guess_type(path.name)
    if mime is None:
        mime = "image/jpeg"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _extract_json(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start : end + 1])
        raise


def analyze_floorplan(
    image_path: Path,
    *,
    property_label: str = "",
    model: str | None = None,
) -> dict[str, Any]:
    """Send the floor plan image to GPT-4o and return structured analysis."""
    client = OpenAI(api_key=require_openai_key())
    image_path = Path(image_path)
    if not image_path.is_file():
        raise FileNotFoundError(f"Floor plan not found: {image_path}")

    user_text = (
        f"Analyse this UK property floor plan"
        f"{f' for: {property_label}' if property_label else ''}.\n"
        "Extract every room/area with dimensions, note stairs and garden, "
        "and craft high-quality DALL·E 3 prompts for a 3D model of the home.\n"
        f"{ANALYSIS_SCHEMA_HINT}"
    )

    response = client.chat.completions.create(
        model=model or GPT_VISION_MODEL,
        temperature=0.2,
        max_tokens=4096,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": user_text},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": _image_data_url(image_path),
                            "detail": "high",
                        },
                    },
                ],
            },
        ],
    )

    content = response.choices[0].message.content or ""
    analysis = _extract_json(content)
    analysis["_meta"] = {
        "model": model or GPT_VISION_MODEL,
        "source_image": str(image_path.resolve()),
        "property_label": property_label,
        "usage": {
            "prompt_tokens": getattr(response.usage, "prompt_tokens", None),
            "completion_tokens": getattr(response.usage, "completion_tokens", None),
            "total_tokens": getattr(response.usage, "total_tokens", None),
        },
    }
    return analysis
