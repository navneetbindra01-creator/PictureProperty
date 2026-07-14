"""Stage 2 scaffold — room-by-room refurb briefs for Grok Imagine.

Stage 2 will take each room/area from the GPT-4o analysis and generate
two finishes via Grok Imagine (xAI):
  - luxury_hotel: high-end boutique hotel finish
  - tenant_basic: durable, clean finish suitable for tenants

This module prepares briefs now; image generation is wired when XAI_API_KEY
is present and the Imagine API is invoked (see generate_room_refurbs).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .config import XAI_API_KEY

STYLES = {
    "luxury_hotel": {
        "label": "Luxury hotel finish",
        "palette": "warm stone, brass, deep velvet, oak, soft ambient lighting",
        "quality": "five-star boutique hotel interior photography, editorial quality",
    },
    "tenant_basic": {
        "label": "Basic tenant finish",
        "palette": "neutral white/greige walls, durable LVT flooring, simple white goods",
        "quality": "clean letting-ready property photography, bright and practical",
    },
}


def rooms_from_analysis(analysis: dict[str, Any]) -> list[dict[str, Any]]:
    """Build room list from floors (authoritative), enriched by rooms_for_stage2."""
    staged_by_id: dict[str, dict[str, Any]] = {}
    for item in analysis.get("rooms_for_stage2") or []:
        rid = item.get("id") or item.get("name")
        if rid:
            staged_by_id[str(rid)] = item

    rooms: list[dict[str, Any]] = []
    seen: set[str] = set()

    for floor in analysis.get("floors") or []:
        floor_name = floor.get("name") or "Unknown floor"
        for room in floor.get("rooms") or []:
            rid = str(
                room.get("id")
                or f"{floor_name}_{room.get('name', 'room')}".lower().replace(" ", "_")
            )
            staged = staged_by_id.get(rid, {})
            rooms.append(
                {
                    "id": rid,
                    "name": room.get("name") or staged.get("name"),
                    "floor": floor_name,
                    "type": room.get("type") or staged.get("type"),
                    "dimensions_metric": room.get("dimensions_metric"),
                    "dimensions_imperial": room.get("dimensions_imperial"),
                    "features": room.get("features") or [],
                    "refurb_brief_luxury": staged.get("refurb_brief_luxury")
                    or f"Luxury hotel refurb of {room.get('name')}: high-end materials, soft lighting, curated furniture.",
                    "refurb_brief_tenant": staged.get("refurb_brief_tenant")
                    or f"Practical tenant-ready finish for {room.get('name')}: neutral palette, durable surfaces, bright and clean.",
                }
            )
            seen.add(rid)
        for outdoor in floor.get("outdoor") or []:
            rid = str(
                outdoor.get("id")
                or outdoor.get("name", "outdoor").lower().replace(" ", "_")
            )
            staged = staged_by_id.get(rid, {})
            rooms.append(
                {
                    "id": rid,
                    "name": outdoor.get("name") or staged.get("name"),
                    "floor": floor_name,
                    "type": "outdoor",
                    "dimensions_metric": outdoor.get("dimensions_metric"),
                    "dimensions_imperial": outdoor.get("dimensions_imperial"),
                    "features": [],
                    "refurb_brief_luxury": staged.get("refurb_brief_luxury")
                    or f"Luxury landscaped {outdoor.get('name')}",
                    "refurb_brief_tenant": staged.get("refurb_brief_tenant")
                    or f"Low-maintenance practical {outdoor.get('name')}",
                }
            )
            seen.add(rid)

    # Any stage2-only extras not already covered
    for rid, staged in staged_by_id.items():
        if rid in seen:
            continue
        rooms.append(
            {
                "id": rid,
                "name": staged.get("name"),
                "floor": staged.get("floor"),
                "type": staged.get("type"),
                "dimensions_metric": staged.get("dimensions_metric"),
                "dimensions_imperial": staged.get("dimensions_imperial"),
                "features": staged.get("features") or [],
                "refurb_brief_luxury": staged.get("refurb_brief_luxury")
                or f"Luxury hotel refurb of {staged.get('name')}",
                "refurb_brief_tenant": staged.get("refurb_brief_tenant")
                or f"Practical tenant-ready finish for {staged.get('name')}",
            }
        )
    return rooms


def build_imagine_prompt(room: dict[str, Any], style_key: str) -> str:
    style = STYLES[style_key]
    brief = (
        room.get("refurb_brief_luxury")
        if style_key == "luxury_hotel"
        else room.get("refurb_brief_tenant")
    )
    dims = room.get("dimensions_metric") or room.get("dimensions_imperial") or ""
    features = ", ".join(room.get("features") or []) or "standard fittings"
    return (
        f"Interior photograph of a newly refurbished {room.get('name')} "
        f"({room.get('type', 'room')}) on the {room.get('floor', 'property')}. "
        f"Room size approx {dims}. Features: {features}. "
        f"Finish style: {style['label']}. {brief}. "
        f"Colour and materials: {style['palette']}. "
        f"{style['quality']}. Eye-level camera, natural daylight, no people, no text."
    )


def write_stage2_manifest(analysis: dict[str, Any], output_dir: Path) -> Path:
    """Write room briefs + Imagine prompts ready for stage 2 execution."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    rooms = rooms_from_analysis(analysis)
    items = []
    for room in rooms:
        items.append(
            {
                "room": room,
                "prompts": {
                    style_key: build_imagine_prompt(room, style_key)
                    for style_key in STYLES
                },
                "status": "pending",
                "outputs": {},
            }
        )
    manifest = {
        "stage": 2,
        "description": "Room-by-room Grok Imagine refurbs (luxury hotel vs tenant basic)",
        "xai_key_configured": bool(XAI_API_KEY),
        "styles": STYLES,
        "rooms": items,
    }
    path = output_dir / "stage2_room_briefs.json"
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return path


def generate_room_refurbs(manifest_path: Path) -> dict[str, Any]:
    """
    Stage 2 image generation via xAI Images API (Grok Imagine).

    Prefer running through the Grok Build session (`image_gen` tools) when
    available — that path was used for the Holyoake Walk demo. With XAI_API_KEY
    set, this function calls https://api.x.ai/v1/images/generations.
    """
    import base64
    import time
    from urllib.request import urlopen

    from openai import OpenAI

    manifest_path = Path(manifest_path)
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    out_dir = manifest_path.parent / "stage2"
    out_dir.mkdir(parents=True, exist_ok=True)

    if not XAI_API_KEY:
        raise SystemExit(
            "Stage 2 needs XAI_API_KEY in .env for programmatic Grok Imagine,\n"
            "or run via Grok Build session tools (image_gen).\n"
            f"Briefs: {manifest_path}"
        )

    client = OpenAI(api_key=XAI_API_KEY, base_url="https://api.x.ai/v1")
    completed = 0
    for item in data.get("rooms") or []:
        room = item.get("room") or {}
        rid = room.get("id") or "room"
        outputs = dict(item.get("outputs") or {})
        for style, prompt in (item.get("prompts") or {}).items():
            dest = out_dir / f"{rid}__{style}.jpg"
            if dest.is_file() and style in outputs:
                continue
            print(f"  Grok Imagine → {rid} / {style}")
            try:
                resp = client.images.generate(
                    model="grok-imagine-image",
                    prompt=prompt,
                    n=1,
                )
            except Exception:
                # Fallback model name used by some xAI accounts
                resp = client.images.generate(
                    model="grok-2-image",
                    prompt=prompt,
                    n=1,
                )
            img = resp.data[0]
            url = getattr(img, "url", None)
            b64 = getattr(img, "b64_json", None)
            if url:
                dest.write_bytes(urlopen(url).read())
            elif b64:
                dest.write_bytes(base64.b64decode(b64))
            else:
                raise RuntimeError(f"No image payload for {rid}/{style}")
            outputs[style] = {
                "path": str(dest.resolve()),
                "relative": f"stage2/{dest.name}",
                "generator": "xai-images-api",
            }
            completed += 1
            time.sleep(0.8)
        item["outputs"] = outputs
        item["status"] = "complete" if len(outputs) >= 2 else "partial"

    data["stage2_status"] = "complete"
    manifest_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"Generated/updated {completed} image(s) → {out_dir}")
    return data
