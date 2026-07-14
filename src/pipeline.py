"""Orchestrate stage 1 (and optional stage 2 scaffold) end-to-end."""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .analyze_floorplan import analyze_floorplan
from .config import DEFAULT_FLOORPLAN, OUTPUT_DIR, PROPERTY_LABEL
from .generate_3d import generate_3d_views
from .stage2_rooms import write_stage2_manifest
from .report import write_html_report


def run_stage1(
    floorplan_path: Path | None = None,
    output_dir: Path | None = None,
    *,
    property_label: str | None = None,
    skip_images: bool = False,
    views: tuple[str, ...] | None = None,
) -> dict[str, Any]:
    floorplan_path = Path(floorplan_path or DEFAULT_FLOORPLAN)
    label = property_label or PROPERTY_LABEL
    run_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    out = Path(output_dir or (OUTPUT_DIR / run_id))
    out.mkdir(parents=True, exist_ok=True)

    # Keep a copy of the source floor plan next to results
    source_copy = out / "floorplan_source.jpeg"
    shutil.copy2(floorplan_path, source_copy)

    print(f"→ Analysing floor plan with GPT-4o\n  {floorplan_path}")
    analysis = analyze_floorplan(floorplan_path, property_label=label)
    analysis_path = out / "analysis.json"
    analysis_path.write_text(json.dumps(analysis, indent=2), encoding="utf-8")
    print(f"  Saved analysis → {analysis_path}")

    images: list[dict[str, Any]] = []
    if not skip_images:
        print("→ Generating 3D views with DALL·E 3")
        images = generate_3d_views(analysis, out, views=views)
        (out / "dalle_results.json").write_text(
            json.dumps(images, indent=2), encoding="utf-8"
        )
        print(f"  Generated {len(images)} view(s)")
    else:
        print("→ Skipping DALL·E 3 (--skip-images)")

    print("→ Preparing stage 2 room briefs (Grok Imagine)")
    stage2_path = write_stage2_manifest(analysis, out)
    print(f"  Saved stage 2 briefs → {stage2_path}")

    result = {
        "run_id": run_id,
        "property_label": label,
        "floorplan": str(floorplan_path.resolve()),
        "output_dir": str(out.resolve()),
        "analysis_path": str(analysis_path.resolve()),
        "images": images,
        "stage2_manifest": str(stage2_path.resolve()),
    }
    (out / "run_manifest.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )

    report_path = write_html_report(out, analysis, images, label)
    result["report"] = str(report_path.resolve())
    print(f"→ Report → {report_path}")
    return result
