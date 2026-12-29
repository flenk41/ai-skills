---
name: ui-styles-and-figma-toolkit
description: >-
  Practical UI visual style guide and Figma asset/plugin workflow covering 7 core
  interface styles (Liquid Glass UI, Bento Grid UI, Spatial UI, Claymorphism,
  Neumorphism, Glassmorphism, and Maximalism) plus a curated Figma plugin toolkit
  (Artboard Mockups, Craftwork Assets, Beautiful Shadows, Icons8, Tabler Icons,
  Insert Big Image). Use when choosing a UI visual direction, implementing one of
  these 7 aesthetic styles in HTML/CSS/React/Figma, building multi-layered soft
  shadows, or recommending Figma plugins for mockups, icons, 3D assets, and
  high-resolution image imports.
---

# UI Styles & Figma Design Toolkit

Select an intentional visual language from the 7 core UI styles, apply authentic surface/depth tokens without accessibility regressions, and speed up Figma production with proven plugins.

> **Progressive disclosure:** Load [`references/css-recipes.md`](./references/css-recipes.md) when you need copy-pasteable CSS variables, multi-layer shadow stacks, or component recipes for a specific style.

---

## 1. The 7 UI Visual Styles (Decision Matrix)

Choose **one primary visual language** that matches the product's domain, user context, and brand personality.

| Style | Visual Signature | Best Used For | Key Guardrail |
|---|---|---|---|
| **Liquid Glass UI** | Refractive translucent glass cards & icons over rich photography/wallpapers, crisp specular rim highlights, subtle inner light bend, adaptive light typography | Mobile widgets, OS-level overlays, weather/media/reminders apps, iOS / visionOS-inspired experiences | Guarantee text legibility over busy photos via dark/tinted scrim + `backdrop-filter`; always provide `prefers-reduced-transparency` fallback |
| **Bento Grid UI** | Modular asymmetric rounded tiles of varied aspect ratios (1×1, 2×1, 1×2, 2×2) holding KPIs, sparklines, device previews, avatars, and brand marks inside a tight color family | SaaS landing pages, product feature showcases, executive analytics summaries, portfolios | Keep a strict 12-column grid, consistent outer/inner border radius (`R_outer = R_inner + gap`), and max 1–2 accent hues |
| **Spatial UI Design** | Floating dark translucent glass windows in 3D/ambient space, detached vertical left navigation dock, circular gauges, glowing blue active toggles, ambient depth | Smart-home dashboards, XR / visionOS apps, media & hardware control centers, automotive/cockpit UIs | Maintain generous hit targets (`>= 44px`), high-contrast white primary telemetry (`>= 7:1`), and restrained glow only on active states |
| **Claymorphism** | Puffed, friendly 3D matte clay surfaces with large corner radii (`20–32px`), dual inner shadows (top-left bright highlight + bottom-right soft shade) and soft tinted outer shadow | Consumer fintech, gamified/kids/education apps, playful mobile onboarding, interactive 3D cards | Avoid stacking clay on clay; pair clay interactive elements against clean flat or gently tinted backgrounds |
| **Neumorphism (Soft UI)** | Monochromatic extruded/debossed surfaces emerging from the same cool-light base (`#E6EEF8`), dual opposite drop shadows (white top-left, cool blue-grey bottom-right), recessed tracks | Fitness trackers, audio/equalizer controls, smart thermostats, tactile single-focus mobile widgets | **Highest accessibility risk:** never rely on soft shadows alone to indicate buttons or inputs — add crisp icons, color accents on active controls, and `>= 4.5:1` label contrast |
| **Glassmorphism** | Frosted translucent panels (`backdrop-filter: blur(16–24px)`), crisp `1px` translucent white borders, layered over vivid multi-color 3D gradient spheres or mesh backdrops | Hero feature cards, promotional banners, creative/web3/AI product launches, modal overlays | Limit simultaneous heavy `backdrop-filter` layers (max 2–4 visible cards) to keep 60fps scrolling on mobile |
| **Maximalism (Playful Neo-Brutalism)** | Expressive high-energy layouts with thick dark outlines (`1.5–2px solid #111`), acid-lime/neon CTA fills, stacked rotated cards, hand-drawn doodles/stickers, chunky illustrations, bold type contrast | Creator/NFT marketplaces, Gen-Z social apps, indie brands, youth e-commerce, editorial campaigns | Control visual chaos with a rigid underlying grid and clear single primary CTA per viewport |

---

## 2. Style Composition & Mixing Rules

1. **Separate layout architecture from surface material.**
   - **Bento Grid** is primarily a *layout* pattern — it pairs cleanly with **Liquid Glass**, **Spatial Dark**, **Flat Minimal**, or **Maximalist** cards.
   - **Liquid Glass**, **Glassmorphism**, **Claymorphism**, and **Neumorphism** are *surface/depth* treatments — pick only one per interface.
2. **Never clash incompatible depth models.**
   - Do not combine **Neumorphism** + **Maximalism** (soft low-contrast shadows conflict with hard black strokes).
   - Do not combine **Claymorphism** + **Glassmorphism** on sibling cards.
3. **Depth realism via multi-layered shadows.**
   - Replace single harsh `box-shadow: 0 4px 12px rgba(0,0,0,0.2)` with 3–5 layered directional shadows (tight ambient contact shadow + medium diffused shadow + wide soft atmospheric shadow) tinted subtly toward the surface hue.
4. **Non-negotiable accessibility gates.**
   - Body copy & labels: `>= 4.5:1` contrast (WCAG AA); large KPI numbers & icons: `>= 3:1`.
   - Respect `@media (prefers-reduced-transparency: reduce)` (increase surface opacity to `>= 0.88` on Liquid Glass / Glassmorphism / Spatial panels) and `@media (prefers-reduced-motion: reduce)`.

---

## 3. Figma Design & Asset Plugin Toolkit

When working in Figma or advising on UI production workflows, reach for these specialized plugins instead of building raw assets from scratch:

| Plugin | Purpose | When to Use |
|---|---|---|
| **Artboard Mockups** *(Artboard Mockups and Animations)* | Drop frames & animations into realistic 3D device (iPhone, foldables, laptops) and apparel mockups | Hero device renders inside Bento Grid tiles, Dribbble/Behance case studies, client pitch decks, animated UI previews |
| **Craftwork Assets** | Curated 2D & 3D illustrations, avatars, clay-style icons, and backgrounds (Free + Paid packs) | Populating Claymorphism apps, Bento Grid feature tiles, onboarding screens, and Maximalist hero cards |
| **Beautiful Shadows** | Interactive light-source tool that generates smooth, realistic multi-layered directional drop shadows | Replacing muddy single-layer shadows on cards, modals, Claymorphism elements, and elevated controls |
| **Icons8** | Unified library of icons (e.g. iOS glyphs, filled/outline packs in custom sizes/formats), illustrations, and photos with AI search | Fast prototyping across iOS/Liquid Glass mocks, marketing visuals, and mixed media layouts |
| **Tabler Icons** | Open-source library of ~5,000+ crisp, consistent stroke SVG icons across all UI categories | Production SaaS interfaces, Spatial UI control panels, Bento dashboards, and developer tools needing uniform stroke weight |
| **Insert Big Image** | Imports oversized/high-resolution JPEG/PNG images (including `@2x` mode) directly onto the canvas without Figma's automatic 4096px downscaling | High-res editorial photography, long full-page screenshots, detailed wallpaper backdrops for Liquid Glass / Spatial UI |

---

## 4. Quick Execution Workflow

1. **Read the brief:** Identify product category, target audience, light vs. dark environment, and brand energy.
2. **Select the style pair:** Pick layout structure (e.g., Bento Grid or Spatial Dock) + surface treatment (e.g., Liquid Glass, Claymorphism, Soft UI, or Maximalism).
3. **Pull exact CSS/Tailwind tokens:** Read the matching section in [`references/css-recipes.md`](./references/css-recipes.md) (do not invent noisy ad-hoc shadows or muddy glass colors).
4. **Source clean assets:** Recommend or use consistent icon strokes (**Tabler Icons** / **Icons8**), 3D/2D illustrations (**Craftwork Assets**), layered directional shadows (**Beautiful Shadows**), lossless imagery (**Insert Big Image**), and 3D presentation frames (**Artboard Mockups**).
5. **Run visual & contrast check:** Verify text readability over translucent/colored surfaces, uniform corner radius nesting, and clean responsive stacking.
