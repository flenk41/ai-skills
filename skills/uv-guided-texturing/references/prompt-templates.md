# UV-Guided Texturing — Prompt Templates

Use these prompts verbatim (filling in bracketed placeholders) when calling your image generation model (`image-generator` / Nano Banana, Codex `imagegen`, or Replicate 4K).

---

## 1. Base Color (Albedo) Pass

**Input images — STRICT ORDER:**
1. `uv_layout.png` — Square UV layout (defines exact island boundaries)
2. `edge_guide.png` — Pixel-aligned convex/concave edge guide (ivory = outward edges catching light, red = inward folds in shadow)
3. `style_reference.png` — Visual style / material / palette reference

### Prompt Template

```text
Paint a flat 2D UV texture sheet filling the exact UV islands shown in Image 1 (UV layout), guided by the 3D edge structure in Image 2 (edge guide), using the exact visual style, material feel, color palette, and surface brushwork of Image 3 (style reference).

CRITICAL ALIGNMENT RULES:
- Treat this strictly as a flat 2D UV texture atlas — NO 3D perspective, NO drop shadows outside islands, NO camera framing, NO text or labels.
- Keep every UV island in the EXACT same pixel position, scale, and shape as Image 1.
- Extend each island's edge colors outward by 8–12 pixels into the flat gray background margin to prevent UV seam bleeding.
- Do NOT paint separate ribbon stripes on rounded bevels; run each surface's color continuously right up to and across connected edges.

EDGE & BRUSHWORK RULES (for [ASSET_TYPE], e.g. stylized rock / timber house / armor / creature):
- Follow Image 2's ivory lines as outward convex edges catching subtle wear/light and Image 2's red lines as recessed inward creases/ambient occlusion folds.
- [INSERT EDGE PRESET FROM BELOW]
- Carry subtle wear continuously across corners and wrap it around ends like real physical wear — never stop wear abruptly at corner joints.
- Use a natural hand-painted look with brush size roughly [BRUSH_PX] pixels (at [RESOLUTION]x[RESOLUTION]), uneven brush pressure, slight tonal variation, and broken organic edges — NEVER uniform ruler-straight lines.
- Keep lighting flat/diffuse (albedo only): bake only subtle micro-AO in deep red creases, NO directional cast shadows or harsh specular highlights.
```

### Edge Presets (pick based on User Question #2)

- **Preset A — Match the reference:**
  `Match the exact edge treatment, softness, contrast, and highlight intensity visible in Image 3 (style reference).`
- **Preset B — Thick, uneven worn brushing:**
  `Paint pronounced, thick, uneven worn edge highlights along the ivory convex ridges with chunky painterly strokes, chipped corners, varied brush pressure, and broken weathered edges; darken the red inward crevices with deep ambient occlusion.`
- **Preset C — No painted edges:**
  `Do NOT paint bright highlights or worn edge lines along the edges; keep surface coloration smooth, clean, and cohesive across planes, using Image 2 only to respect surface fold continuity.`

### Recommended Brush Size by Resolution
- `1024×1024`: `3–6 px` fine / `7–12 px` thick worn
- `2048×2048`: `6–12 px` fine / `14–24 px` thick worn
- `4096×4096`: `12–24 px` fine / `28–48 px` thick worn

---

## 2. Grayscale Height Map Pass (Step 7)

**Input image:**
1. `albedo.png` — The painted Base Color UV texture from Step 5

### Prompt Template

```text
Convert Image 1 (painted UV base color texture) into a pixel-aligned grayscale HEIGHT MAP in the EXACT same pixel coordinates and UV island shapes.

STRICT RULES:
- Pure grayscale ONLY (no color tint).
- Mid-gray (#808080) = neutral flat surface baseline (also use flat #808080 for the background outside UV islands).
- Brighter values (#909090 to #F0F0F0) = raised surface features, stone chips, wood grain ridges, stitching, embossing, bevel crests, scales.
- Darker values (#101010 to #707070) = recessed cracks, grooves, planks seams, pores, scratches, inward crevices.
- Zero pixel shift: every crack, seam, ridge, and micro-detail must align 1:1 pixel-for-pixel with Image 1.
- Smooth continuous height gradients (no harsh binary black-and-white thresholds, no lighting direction baked in).
```

---

## 3. Surgical Repaint Pass (Step 8 — Fixing Missed Spots)

**Input images:**
1. `albedo.png` — Current UV texture
2. `check_sheet.png` — Multi-angle render showing the defect
3. `style_reference.png` — Original style reference

### Prompt Template

```text
Edit Image 1 (UV texture) to fix ONLY the specific defect visible in Image 2: [DESCRIBE DEFECT, e.g. "unpainted gray patch on the back underside island" or "harsh straight seam line on the upper-left corner"].

RULES:
- Preserve 100% of all already-good UV islands in Image 1 unchanged (exact same pixels, colors, and positions).
- Repaint only the affected area to blend seamlessly with surrounding brushwork and Image 3's style.
- Extend color bleed 8–12 px past the island edge into the margin so no gray seam appears on the 3D mesh.
```
