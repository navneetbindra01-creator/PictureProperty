"""Finalize stage 2: update manifest + write HTML gallery from named JPGs."""
from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output" / "20260714_055640"
STAGE2 = OUT / "stage2"
MANIFEST = OUT / "stage2_room_briefs.json"

STYLES = ("luxury_hotel", "tenant_basic")
STYLE_LABELS = {
    "luxury_hotel": "Luxury hotel finish",
    "tenant_basic": "Basic tenant finish",
}


def main() -> None:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    missing = []
    for item in data["rooms"]:
        rid = item["room"]["id"]
        outputs = {}
        for style in STYLES:
            name = f"{rid}__{style}.jpg"
            path = STAGE2 / name
            if path.is_file():
                outputs[style] = {
                    "path": str(path.resolve()),
                    "relative": f"stage2/{name}",
                    "generator": "grok-imagine (session image_gen)",
                }
            else:
                missing.append(name)
        item["outputs"] = outputs
        item["status"] = "complete" if len(outputs) == 2 else "partial"
    data["stage2_status"] = "complete" if not missing else "partial"
    data["missing"] = missing
    MANIFEST.write_text(json.dumps(data, indent=2), encoding="utf-8")

    cards = []
    for item in data["rooms"]:
        room = item["room"]
        dims = room.get("dimensions_metric") or room.get("dimensions_imperial") or ""
        figures = []
        for style in STYLES:
            out = item.get("outputs", {}).get(style)
            if not out:
                continue
            figures.append(
                f"""
                <figure>
                  <img src="{html.escape(out['relative'])}" alt="{html.escape(room.get('name','') + ' ' + style)}" />
                  <figcaption>{html.escape(STYLE_LABELS[style])}</figcaption>
                </figure>
                """
            )
        cards.append(
            f"""
            <section class="card">
              <h2>{html.escape(str(room.get('name')))} <span class="muted">— {html.escape(str(room.get('floor','')))}</span></h2>
              <p class="muted">{html.escape(str(dims))} · {html.escape(str(room.get('type','')))}</p>
              <div class="pair">{''.join(figures)}</div>
            </section>
            """
        )

    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>PictureProperty Stage 2 — Room refurbs</title>
  <style>
    :root {{
      --bg: #0f1419; --card: #1a2332; --text: #e7ecf3;
      --muted: #9aa8bc; --accent: #6cb6ff; --border: #2a3548;
      --lux: #d4a574; --tenant: #7dcea0;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; font-family: "Segoe UI", system-ui, sans-serif;
      background: var(--bg); color: var(--text); line-height: 1.5;
    }}
    header {{
      padding: 2rem 1.5rem 1rem; border-bottom: 1px solid var(--border);
      background: linear-gradient(180deg, #152033, var(--bg));
    }}
    header h1 {{ margin: 0 0 0.25rem; font-size: 1.55rem; }}
    header p {{ margin: 0; color: var(--muted); }}
    main {{ max-width: 1100px; margin: 0 auto; padding: 1.25rem; display: grid; gap: 1.1rem; }}
    .card {{
      background: var(--card); border: 1px solid var(--border);
      border-radius: 12px; padding: 1.1rem 1.25rem;
    }}
    h2 {{ margin: 0 0 0.2rem; font-size: 1.15rem; }}
    .muted {{ color: var(--muted); font-weight: 400; font-size: 0.92rem; }}
    .pair {{
      display: grid; grid-template-columns: 1fr 1fr; gap: 0.85rem; margin-top: 0.75rem;
    }}
    @media (max-width: 720px) {{ .pair {{ grid-template-columns: 1fr; }} }}
    figure {{
      margin: 0; background: #121a27; border-radius: 10px; overflow: hidden;
      border: 1px solid var(--border);
    }}
    figure img {{ display: block; width: 100%; height: auto; aspect-ratio: 4/3; object-fit: cover; }}
    figcaption {{ padding: 0.5rem 0.7rem; font-size: 0.85rem; color: var(--muted); }}
    figure:first-child figcaption {{ color: var(--lux); }}
    figure:last-child figcaption {{ color: var(--tenant); }}
    a {{ color: var(--accent); }}
  </style>
</head>
<body>
  <header>
    <h1>Stage 2 — Room refurbs</h1>
    <p>Holyoake Walk, Ealing · Grok Imagine · luxury hotel vs tenant basic ·
      <a href="report.html">Stage 1 report</a></p>
  </header>
  <main>
    {''.join(cards)}
  </main>
</body>
</html>
"""
    report = OUT / "stage2_report.html"
    report.write_text(doc, encoding="utf-8")
    print(f"manifest → {MANIFEST}")
    print(f"report   → {report}")
    print(f"status   → {data['stage2_status']} missing={missing}")


if __name__ == "__main__":
    main()
