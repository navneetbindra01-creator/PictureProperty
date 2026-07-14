"""Write a simple local HTML report of analysis + 3D renders."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any


def write_html_report(
    output_dir: Path,
    analysis: dict[str, Any],
    images: list[dict[str, Any]],
    property_label: str,
) -> Path:
    output_dir = Path(output_dir)
    rooms_html = []
    for floor in analysis.get("floors") or []:
        rooms_html.append(f"<h3>{html.escape(str(floor.get('name', 'Floor')))}</h3>")
        if floor.get("gross_internal_area_note"):
            rooms_html.append(
                f"<p class='muted'>{html.escape(str(floor['gross_internal_area_note']))}</p>"
            )
        rooms_html.append("<ul>")
        for room in floor.get("rooms") or []:
            dims = room.get("dimensions_metric") or room.get("dimensions_imperial") or ""
            rooms_html.append(
                "<li><strong>{}</strong> — {} <span class='muted'>{}</span></li>".format(
                    html.escape(str(room.get("name", ""))),
                    html.escape(str(dims)),
                    html.escape(str(room.get("type", ""))),
                )
            )
        for outdoor in floor.get("outdoor") or []:
            dims = outdoor.get("dimensions_metric") or outdoor.get("dimensions_imperial") or ""
            rooms_html.append(
                "<li><strong>{}</strong> — {} <span class='muted'>outdoor</span></li>".format(
                    html.escape(str(outdoor.get("name", ""))),
                    html.escape(str(dims)),
                )
            )
        rooms_html.append("</ul>")

    gallery = []
    for img in images:
        path = Path(img["path"]).name if img.get("path") else ""
        if not path:
            continue
        gallery.append(
            f"""
            <figure>
              <img src="{html.escape(path)}" alt="{html.escape(img.get('view', ''))}" />
              <figcaption>{html.escape(img.get('view', '').replace('_', ' ').title())}</figcaption>
            </figure>
            """
        )

    summary = html.escape(str(analysis.get("property_summary") or ""))
    layout = html.escape(str(analysis.get("layout_narrative") or ""))
    massing = html.escape(str(analysis.get("exterior_massing") or ""))
    gia = analysis.get("approx_gia_sqm")
    gia_ft = analysis.get("approx_gia_sqft")

    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>PictureProperty — {html.escape(property_label)}</title>
  <style>
    :root {{
      --bg: #0f1419;
      --card: #1a2332;
      --text: #e7ecf3;
      --muted: #9aa8bc;
      --accent: #6cb6ff;
      --border: #2a3548;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; font-family: "Segoe UI", system-ui, sans-serif;
      background: var(--bg); color: var(--text); line-height: 1.55;
    }}
    header {{
      padding: 2rem 1.5rem 1rem; border-bottom: 1px solid var(--border);
      background: linear-gradient(180deg, #152033, var(--bg));
    }}
    header h1 {{ margin: 0 0 0.25rem; font-size: 1.6rem; }}
    header p {{ margin: 0; color: var(--muted); }}
    main {{ max-width: 1100px; margin: 0 auto; padding: 1.5rem; }}
    .grid {{ display: grid; gap: 1.25rem; }}
    .card {{
      background: var(--card); border: 1px solid var(--border);
      border-radius: 12px; padding: 1.25rem 1.4rem;
    }}
    h2 {{ margin: 0 0 0.75rem; font-size: 1.15rem; color: var(--accent); }}
    h3 {{ margin: 1rem 0 0.4rem; font-size: 1rem; }}
    .muted {{ color: var(--muted); font-size: 0.92rem; }}
    .stats {{ display: flex; flex-wrap: wrap; gap: 0.75rem; margin: 0.75rem 0; }}
    .stat {{
      background: #121a27; border: 1px solid var(--border);
      border-radius: 8px; padding: 0.5rem 0.85rem; font-size: 0.9rem;
    }}
    .gallery {{
      display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      gap: 1rem;
    }}
    figure {{ margin: 0; background: #121a27; border-radius: 10px; overflow: hidden;
      border: 1px solid var(--border); }}
    figure img {{ display: block; width: 100%; height: auto; }}
    figcaption {{ padding: 0.6rem 0.8rem; font-size: 0.88rem; color: var(--muted); }}
    .fp {{ max-width: 360px; background: #fff; border-radius: 8px; padding: 0.5rem; }}
    .fp img {{ width: 100%; height: auto; display: block; }}
    ul {{ margin: 0.25rem 0 0.5rem 1.1rem; padding: 0; }}
    a {{ color: var(--accent); }}
  </style>
</head>
<body>
  <header>
    <h1>PictureProperty</h1>
    <p>{html.escape(property_label)} — GPT-4o analysis + DALL·E 3 3D model</p>
  </header>
  <main class="grid">
    <section class="card">
      <h2>Floor plan source</h2>
      <div class="fp"><img src="floorplan_source.jpeg" alt="Source floor plan" /></div>
      <div class="stats">
        <div class="stat">GIA ≈ {html.escape(str(gia))} m²</div>
        <div class="stat">GIA ≈ {html.escape(str(gia_ft))} sq ft</div>
        <div class="stat">Storeys: {html.escape(str(analysis.get('storeys', '—')))}</div>
      </div>
      <p>{summary}</p>
    </section>

    <section class="card">
      <h2>Layout</h2>
      <p>{layout}</p>
      <p class="muted">{massing}</p>
      {''.join(rooms_html)}
    </section>

    <section class="card">
      <h2>3D model views (DALL·E 3)</h2>
      <div class="gallery">
        {''.join(gallery) if gallery else '<p class="muted">No images generated in this run.</p>'}
      </div>
    </section>

    <section class="card">
      <h2>Stage 2 (next)</h2>
      <p>Room-by-room refurb briefs are in
        <code>stage2_room_briefs.json</code> — luxury hotel finish vs basic tenant finish,
        ready for Grok Imagine.</p>
      <p class="muted">Raw analysis: <a href="analysis.json">analysis.json</a></p>
    </section>
  </main>
</body>
</html>
"""
    path = output_dir / "report.html"
    path.write_text(doc, encoding="utf-8")
    # Also dump pretty analysis snippet for debugging
    (output_dir / "analysis.pretty.json").write_text(
        json.dumps(analysis, indent=2), encoding="utf-8"
    )
    return path
