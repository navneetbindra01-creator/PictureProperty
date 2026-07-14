"""Continue stage 1 from an existing GPT-4o analysis (generate images + report)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config import PROPERTY_LABEL
from src.generate_3d import generate_3d_views
from src.report import write_html_report
from src.stage2_rooms import write_stage2_manifest


def main() -> None:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "output/20260714_055640")
    if not out.is_absolute():
        out = ROOT / out
    analysis_path = out / "analysis.json"
    analysis = json.loads(analysis_path.read_text(encoding="utf-8"))
    print(f"Loaded analysis from {analysis_path}")
    print("Generating 3D views...")
    images = generate_3d_views(analysis, out)
    (out / "dalle_results.json").write_text(json.dumps(images, indent=2), encoding="utf-8")
    print(f"Generated {len(images)} view(s)")
    stage2 = write_stage2_manifest(analysis, out)
    print(f"stage2 → {stage2}")
    report = write_html_report(out, analysis, images, PROPERTY_LABEL)
    print(f"report → {report}")
    for img in images:
        print(f"  {img['view']}: {img.get('path')}")


if __name__ == "__main__":
    main()
