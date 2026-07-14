from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
XAI_API_KEY = os.getenv("XAI_API_KEY", "").strip()

# Models (stage 1)
# Note: many accounts no longer expose dall-e-3; gpt-image-1 is the current
# OpenAI image model (same Images API). Override via IMAGE_MODEL / DALLE_MODEL.
GPT_VISION_MODEL = os.getenv("GPT_VISION_MODEL", "gpt-4o")
IMAGE_MODEL = os.getenv("IMAGE_MODEL") or os.getenv("DALLE_MODEL") or "gpt-image-1"
DALLE_MODEL = IMAGE_MODEL  # backwards-compatible alias

# Paths
FLOORPLANS_DIR = ROOT / "floorplans"
DEFAULT_FLOORPLAN = FLOORPLANS_DIR / "samples" / "holyoake_walk_ealing_3bed.jpeg"
OUTPUT_DIR = ROOT / "output"

PROPERTY_LABEL = "Holyoake Walk, Ealing — 3 bed house"


def require_openai_key() -> str:
    if not OPENAI_API_KEY:
        raise SystemExit(
            "OPENAI_API_KEY is not set.\n"
            "  1. Copy .env.example to .env\n"
            "  2. Paste your OpenAI API key\n"
            "  3. Re-run the pipeline"
        )
    return OPENAI_API_KEY
