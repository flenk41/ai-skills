---
name: uv-guided-texturing
description: >-
  UV-guided AI texturing and full PBR surface-layer pipeline for 3D game assets
  in Blender (rocks, props, buildings, trees, outfits, characters, creatures).
  Splits the job: Blender code builds clean non-overlapping UVs and a
  convex/concave Edge Guide map (ivory outward edges, red inward folds), while
  an image model (Nano Banana, Codex imagegen, or Replicate 4K) paints Base
  Color and a pixel-aligned grayscale Height map directly onto the UV sheet,
  followed by Normal, Roughness, and Gloss generation plus 6-angle visual
  verification and surgical repaint. Use whenever the user asks to texture a 3D
  model, create AAA/stylized game-asset textures, paint UVs from a reference
  image, or run the UV-guided texturing workflow.
---

# UV-Guided Texturing (Code = Where, Image Model = How)

Paint production-ready, non-stretched textures onto any 3D Blender asset in one shot from any style reference (game screenshot, photo, concept art, toy).

**Core principle:**
- **Code (Blender)** knows *where every face and edge is*, but cannot paint artistically.
- **Image models** are great at painting style, but do not know 3D geometry on a flat UV sheet.
- **Solution:** Export BOTH a clean non-overlapping **UV layout** AND a pixel-aligned **Convex/Concave Edge Guide** from Blender, send them with the **Style Reference** (in exact order) to the image model, then derive PBR surface layers and visually verify every angle.

## Mandatory Upfront Intake (Ask Exactly Two Questions Before Painting)

Before generating any texture, inspect the user's style reference image and ask these **two concise questions** (skip only if the user already specified both):

1. **Surface Layers:**
   - **Option 1:** Just the painted Base Color (Albedo)
   - **Option 2 (Recommended for game assets):** All PBR layers — Base Color + grayscale Height → Normal (OpenGL for Blender or DirectX for Unreal Engine 5), Roughness, and Gloss
2. **Painted Edges** *(describe what you observe in their style reference first, e.g. "I see soft, pale highlights along the edges in your reference. Should I match them?")*:
   - **Option 1:** Match the reference
   - **Option 2:** Thick, uneven worn brushing (painterly stylized wear)
   - **Option 3:** No painted edges (clean smooth surfaces)

Wait for the user's choice, then execute Steps 1–8 automatically.

## 8-Step Pipeline

### Step 1: Model with Small Rounded / Beveled Edges
- Build or inspect the 3D asset in Blender (combine with `blender-image-to-3d`, `sculpt-models`, `model-characters`, or `blender-character-workflow` when modeling from scratch).
- Give hard geometric edges small rounded/beveled transitions so highlights catch light naturally and paint wraps cleanly across corners.

### Step 2: Non-Overlapping UV Unwrap (Connected Planes)
- Unwrap every piece into `[0, 1]` square UV space with **zero overlaps** and generous island padding (`margin >= 0.012`).
- **Critical quality fix (never separate bevel stripes):** Keep beveled/rounded corner strips **connected** to their adjacent planar faces on the UV map rather than isolating thin bevel ribbons as separate islands. Color must run continuously right up to and over every edge.

### Step 3: Export UV Layout + Convex/Concave Edge Guide (Secret Sauce)
Run [scripts/generate_uv_and_edge_guide.py](./scripts/generate_uv_and_edge_guide.py) inside Blender (via Blender MCP or headless CLI) to produce two pixel-aligned square PNGs at identical resolution (`2048` standard, `4096` for close-up hero assets):

```bash
blender --background asset.blend --python scripts/generate_uv_and_edge_guide.py -- \
  --object "AssetMesh" --out-dir "./tex_work" --size 2048 --edge-style match
```

What the script generates:
1. `uv_layout.png` — Flat face-orientation UV map on neutral mid-gray (`#7A7278`), zero overlaps.
2. `edge_guide.png` — Exact same UV layout and pixel coordinates marking 3D geometry turns:
   - **Warm ivory (`#FFF7D6`) with golden-ochre halo** where outward (convex) edges stick out and catch light — wrapping **across corners and around ends** (never stopping abruptly at corner joints).
   - **Red (`#D94452`)** where inward (concave) folds/creases fall into shadow.
   - **Organic uneven width** (jittered brush size in pixels, never mechanical ruler lines).

### Step 4: Style Reference
- Collect the user's style reference image (game screenshot, photo, concept art, or toy). The same single image can serve as both shape reference (Step 1) and style reference (Step 5).

### Step 5: Paint the Whole UV Sheet (Exact Image Order)
Send **three images to the image model in this exact order**:
1. `uv_layout.png` (UV layout)
2. `edge_guide.png` (Edge guide — omit only if the user chose "No painted edges", or instruct the model to ignore wear marks)
3. `style_reference.png` (Style reference)

Use the prompt templates in [references/prompt-templates.md](./references/prompt-templates.md). Key rules that make one-shot painting work:
- Paint the **entire square** as a flat UV texture sheet, matching every island's exact pixel boundaries with slight color bleed into the neutral background margin (prevents dark seam lines).
- Specify **brush size in pixels** (scaled to texture resolution), **uneven brush pressure**, and **broken organic edges** so highlights look hand-painted rather than ruler-straight.
- Carry edge wear **across corners and around ends** naturally.
- **Resolution rule:** Use `2048×2048` for general props/background assets and **`4096×4096`** (e.g., Nano Banana / Replicate 4K model) for close-up hero assets to avoid blurriness up close.
- Compatible backends: Antigravity `image-generator` (Nano Banana), Codex `imagegen`, or Replicate (e.g. Nano Banana 2.1 at 4K).

Save the output as `albedo.png` (verify exact square resolution matches `uv_layout.png`).

### Step 6: Put It Back On the Model
- Assign `albedo.png` to the mesh's Principled BSDF `Base Color` using the exact same UV map. Verify alignment immediately.

### Step 7: Surface Layers — Height → Normal, Roughness, Gloss (If Selected)
Base color alone looks flat under moving lights. When the user selected full PBR layers:
1. Send **`albedo.png`** back to the image model using the Height Map prompt from [references/prompt-templates.md](./references/prompt-templates.md) to generate a pixel-aligned grayscale **`height.png`** (bright = raised bumps/ridges, dark = recessed cracks/crevices, exact same UV island positions).
2. Run [scripts/derive_pbr_maps.py](./scripts/derive_pbr_maps.py) to deterministically derive game-ready PBR maps from `height.png` + `albedo.png`:

```bash
python scripts/derive_pbr_maps.py \
  --height "./tex_work/height.png" \
  --albedo "./tex_work/albedo.png" \
  --out-dir "./tex_work" \
  --normal-format opengl \
  --strength 2.5 \
  --material stone
```

- Use `--normal-format opengl` (`+Y`) for **Blender / Godot / Unity** and `--normal-format directx` (`-Y`) for **Unreal Engine 5**.
- Wire into Blender Principled BSDF with **exact color spaces**:
  - `albedo.png` → `sRGB` → `Base Color`
  - `normal.png` → **`Non-Color`** → `Normal Map` node → `Normal`
  - `roughness.png` → **`Non-Color`** → `Roughness`
  - `height.png` → **`Non-Color`** → optional `Bump` / `Displacement` (subtle)
  - `gloss.png` → saved alongside for Gloss/Smoothness engines (`1 - roughness`)

### Step 8: Multi-Angle Visual Verification & Surgical Repaint
Never declare a textured asset done without inspecting every angle:
1. Run [scripts/render_turntable_check.py](./scripts/render_turntable_check.py) in Blender to render a 6-angle studio contact sheet (`front`, `back`, `left`, `right`, `top`, `3/4 hero`):

```bash
blender --background asset.blend --python scripts/render_turntable_check.py -- \
  --object "AssetMesh" --out "./tex_work/check_sheet.png"
```

2. Visually inspect `check_sheet.png` for:
   - Unpainted gray patches or background bleed onto faces
   - Stretched UVs or abrupt hard seams across corners
   - Ruler-straight artificial edge stripes (fix by repainting with uneven pressure/broken strokes)
   - Flat/plastic specular response (adjust roughness range or normal strength)
3. If any spot was missed or looks wrong, repaint **only that localized UV region** (passing `albedo.png` + a cropped/highlighted mask or targeted repaint prompt) and re-render `check_sheet.png` to confirm the fix.

## Quality Fixes Quick Checklist (Lessons Learned)

| Symptom | Root Cause | Fix |
|---|---|---|
| Paint misses important 3D edges | Image model only saw flat UV layout | Always pass convex/concave `edge_guide.png` as image #2 |
| Edges look like ruler-straight stripes | Model drew uniform geometric outlines | Prompt explicit brush size in pixels, uneven pressure, broken edges |
| Bevels look like separate disconnected strips | Bevel loops split into standalone UV islands | Keep rounded corners connected to adjacent planes during unwrap |
| Edge wear stops dead at corners | Guide only highlighted mid-edge segments | Mark convexity across vertices/bevels so wear wraps around ends |
| Asset looks flat when lights move | Base Color only | Generate pixel-aligned `height.png` → derive `normal`, `roughness`, `gloss` |
| Blurry close-up hero asset | Low-res 1K texture | Paint at `4096×4096` (4K) for close-ups |
