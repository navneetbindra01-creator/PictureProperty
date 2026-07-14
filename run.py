#!/usr/bin/env python3
"""PictureProperty CLI — floor plan → GPT-4o → DALL·E 3 → stage 2 briefs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Allow running without installing the package
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.config import DEFAULT_FLOORPLAN, PROPERTY_LABEL
from src.pipeline import run_stage1
from src.stage2_rooms import generate_room_refurbs


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Analyse a floor plan with GPT-4o and build 3D views with DALL·E 3."
    )
    parser.add_argument(
        "--floorplan",
        type=Path,
        default=DEFAULT_FLOORPLAN,
        help="Path to floor plan image (default: Holyoake Walk plan)",
    )
    parser.add_argument(
        "--label",
        default=PROPERTY_LABEL,
        help="Property label for prompts and report",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output directory (default: output/<timestamp>)",
    )
    parser.add_argument(
        "--skip-images",
        action="store_true",
        help="Only run GPT-4o analysis (no DALL·E spend)",
    )
    parser.add_argument(
        "--views",
        nargs="+",
        default=None,
        help="Subset of views: isometric_cutaway exterior_street ground_floor_3d first_floor_3d",
    )
    parser.add_argument(
        "--stage2",
        action="store_true",
        help="Run stage 2 Grok Imagine refurbs (requires stage2_room_briefs.json + XAI_API_KEY)",
    )
    parser.add_argument(
        "--stage2-manifest",
        type=Path,
        default=None,
        help="Path to stage2_room_briefs.json when using --stage2",
    )
    args = parser.parse_args()

    if args.stage2:
        if not args.stage2_manifest:
            parser.error("--stage2 requires --stage2-manifest path/to/stage2_room_briefs.json")
        generate_room_refurbs(args.stage2_manifest)
        return

    views = tuple(args.views) if args.views else None
    result = run_stage1(
        floorplan_path=args.floorplan,
        output_dir=args.output,
        property_label=args.label,
        skip_images=args.skip_images,
        views=views,
    )
    print("\nDone.")
    print(json.dumps({k: result[k] for k in ("run_id", "output_dir", "report")}, indent=2))


if __name__ == "__main__":
    main()
