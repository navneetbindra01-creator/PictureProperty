# PictureProperty

Drop a **floor plan** into the project, and the tool will:

1. **Read the plan** (GPT-4o) — identify rooms, sizes, garden, and layout  
2. **Build 3D views of the home** (OpenAI image models)  
3. **Imagine each room and the garden refurbished** in two finishes:
   - **Luxury hotel** — boutique high-end finish  
   - **Basic tenant** — clean, durable letting-ready finish  

## What you provide

1. Put your floor plan image in the `floorplans/` folder  
   (JPG, JPEG, or PNG — estate-agent style plans work best)  
2. Add your API keys to a local `.env` file (never commit this file)

```
floorplans/
  my-house-plan.jpg    ← your plan
```

Optional: keep the sample Holyoake Walk listing under `floorplans/` as a reference.

## Setup

```powershell
git clone https://github.com/navneetbindra01-creator/PictureProperty.git
cd PictureProperty
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` and set:

```
OPENAI_API_KEY=sk-...          # required — floor plan analysis + 3D views
XAI_API_KEY=xai-...            # optional — programmatic Grok Imagine (stage 2)
```

> **Security:** `.env` is git-ignored. Never paste API keys into code or commit them.

## Run

### Full pipeline (recommended)

Point at your floor plan and run stage 1:

```powershell
python run.py --floorplan floorplans\my-house-plan.jpg --label "My house, My street"
```

This produces under `output/<timestamp>/`:

| Output | Description |
|--------|-------------|
| `analysis.json` | Rooms, dimensions, layout narrative |
| `3d_*.png` | Isometric cutaway, exterior, floor dollhouse views |
| `report.html` | Stage 1 report — open in a browser |
| `stage2_room_briefs.json` | Per-room refurb briefs + Imagine prompts |

### Stage 2 — imagine refurbished rooms & garden

After stage 1, generate luxury vs tenant finishes for every room/area:

```powershell
python run.py --stage2 --stage2-manifest output\<timestamp>\stage2_room_briefs.json
```

Or, in a Grok Build session, ask to **“run stage 2”** — images can be produced with Grok Imagine without a separate key.

Open `stage2_report.html` for a side-by-side gallery.

### Useful flags

```powershell
# Analysis only (no image spend)
python run.py --floorplan floorplans\plan.jpg --skip-images

# Only some 3D views
python run.py --floorplan floorplans\plan.jpg --views isometric_cutaway exterior_street
```

## Project layout

```
PictureProperty/
  floorplans/          ← put floor plans here
  src/                 ← analysis, 3D generation, stage 2 briefs
  scripts/             ← helpers (continue stage 1, finalize stage 2)
  run.py               ← CLI entrypoint
  .env.example         ← template for keys (safe to commit)
  .env                 ← your secrets (local only, git-ignored)
  output/              ← generated results (git-ignored)
```

## Sample data

The repo includes a saved Rightmove-style example:

- **3 bedroom house, Holyoake Walk, Ealing, W5**  
- Floor plan: `floorplans/3 bedroom house for sale in Holyoake Walk, Ealing, W5_files/513cb36999889bfc7d7f1afc99daacfd.jpeg`

Default run without arguments uses that plan.

## Notes

- Stage 1 uses **GPT-4o** (vision) + **gpt-image-1** by default (override with `IMAGE_MODEL` / `DALLE_MODEL` in `.env`).  
- Stage 2 uses **Grok Imagine** for room and garden visualisations.  
- Generated images and reports stay in `output/` and are not committed.
