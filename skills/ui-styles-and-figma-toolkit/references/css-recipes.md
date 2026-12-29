# CSS & Design Token Recipes for the 7 UI Styles

Load only the section(s) matching the active style. All recipes respect WCAG contrast and `prefers-reduced-transparency`.

---

## 1. Liquid Glass UI (Refractive Translucent Widgets)

```css
.liquid-glass {
  position: relative;
  border-radius: 28px;
  background: linear-gradient(
    135deg,
    rgba(255, 255, 255, 0.24) 0%,
    rgba(255, 255, 255, 0.08) 55%,
    rgba(255, 255, 255, 0.16) 100%
  );
  backdrop-filter: blur(22px) saturate(180%) brightness(1.06);
  -webkit-backdrop-filter: blur(22px) saturate(180%) brightness(1.06);
  border: 1px solid rgba(255, 255, 255, 0.34);
  box-shadow:
    inset 0 1px 1px rgba(255, 255, 255, 0.55),
    inset 0 -1px 2px rgba(0, 0, 0, 0.14),
    0 12px 32px rgba(0, 0, 0, 0.22);
  color: #ffffff;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.28);
}

@media (prefers-reduced-transparency: reduce) {
  .liquid-glass {
    background: rgba(24, 24, 28, 0.90);
    backdrop-filter: none;
  }
}
```

---

## 2. Bento Grid UI (Modular Asymmetric Tiles)

```css
.bento-grid {
  --bento-gap: 16px;
  --bento-radius-inner: 20px;
  display: grid;
  grid-template-columns: repeat(12, minmax(0, 1fr));
  grid-auto-rows: minmax(140px, auto);
  gap: var(--bento-gap);
  padding: var(--bento-gap);
  background: #14112b;
  border-radius: calc(var(--bento-radius-inner) + var(--bento-gap));
}

.bento-tile {
  border-radius: var(--bento-radius-inner);
  padding: 20px;
  background: #f4f2ff;
  color: #171336;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.bento-tile--accent {
  background: linear-gradient(145deg, #5d3df5 0%, #3d24c4 100%);
  color: #ffffff;
}

/* Example spans */
.span-4 { grid-column: span 4; }
.span-5 { grid-column: span 5; }
.span-3 { grid-column: span 3; }
.span-6 { grid-column: span 6; }
.row-2  { grid-row: span 2; }

@media (max-width: 768px) {
  .bento-grid { grid-template-columns: 1fr; }
  .span-3, .span-4, .span-5, .span-6 { grid-column: span 1; }
  .row-2 { grid-row: span 1; }
}
```

---

## 3. Spatial UI Design (Dark Ambient Glass & Floating Dock)

```css
.spatial-window {
  border-radius: 28px;
  background: rgba(24, 28, 38, 0.68);
  backdrop-filter: blur(28px) saturate(150%);
  -webkit-backdrop-filter: blur(28px) saturate(150%);
  border: 1px solid rgba(255, 255, 255, 0.14);
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.18),
    0 24px 64px rgba(0, 0, 0, 0.48);
  color: #f4f7fb;
}

.spatial-card {
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.08);
  padding: 16px;
}

.spatial-pill--active {
  background: #3b82f6;
  color: #ffffff;
  box-shadow: 0 0 20px rgba(59, 130, 246, 0.45);
}

.spatial-dock {
  border-radius: 999px;
  padding: 10px 8px;
  background: rgba(22, 26, 34, 0.72);
  backdrop-filter: blur(24px);
  border: 1px solid rgba(255, 255, 255, 0.14);
}
```

---

## 4. Claymorphism (Puffed 3D Matte Tactile Surfaces)

```css
.clay-card {
  border-radius: 28px;
  background: #6c5ce7;
  color: #ffffff;
  box-shadow:
    10px 14px 28px rgba(108, 92, 231, 0.32),
    inset -6px -8px 14px rgba(54, 41, 148, 0.38),
    inset 6px 8px 14px rgba(255, 255, 255, 0.34);
}

.clay-button {
  border-radius: 20px;
  background: #ff6b9d;
  color: #ffffff;
  border: none;
  box-shadow:
    6px 10px 20px rgba(255, 107, 157, 0.34),
    inset -4px -6px 10px rgba(186, 44, 96, 0.35),
    inset 4px 6px 10px rgba(255, 255, 255, 0.42);
  transition: transform 140ms ease;
}

.clay-button:active {
  transform: translateY(2px) scale(0.98);
}
```

---

## 5. Neumorphism / Soft UI (Monochromatic Extruded & Debossed)

```css
:root {
  --neo-bg: #eaf1fa;
  --neo-light: #ffffff;
  --neo-dark: #c5d3e6;
  --neo-ink: #1e2a3b;
  --neo-accent: #4c7cf3;
}

.neo-surface {
  background: var(--neo-bg);
  color: var(--neo-ink);
  border-radius: 24px;
  box-shadow:
    10px 10px 22px var(--neo-dark),
    -10px -10px 22px var(--neo-light);
}

.neo-inset {
  background: var(--neo-bg);
  border-radius: 16px;
  box-shadow:
    inset 5px 5px 10px var(--neo-dark),
    inset -5px -5px 10px var(--neo-light);
}

/* Accessibility guardrail: crisp focus ring + distinct active color */
.neo-button:focus-visible {
  outline: 2px solid var(--neo-accent);
  outline-offset: 3px;
}
```

---

## 6. Glassmorphism (Frosted Overlay Over Vivid Mesh)

```css
.glass-panel {
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.14);
  backdrop-filter: blur(20px) saturate(160%);
  -webkit-backdrop-filter: blur(20px) saturate(160%);
  border: 1px solid rgba(255, 255, 255, 0.28);
  box-shadow: 0 16px 40px rgba(17, 12, 46, 0.24);
  color: #ffffff;
}
```

---

## 7. Maximalism (Playful Neo-Brutalist UI)

```css
.max-card {
  background: #ffffff;
  color: #111111;
  border: 2px solid #111111;
  border-radius: 20px;
  box-shadow: 4px 5px 0 #111111;
}

.max-cta {
  background: #d8ff2e;
  color: #111111;
  font-weight: 700;
  border: 2px solid #111111;
  border-radius: 14px;
  padding: 12px 20px;
  box-shadow: 3px 4px 0 #111111;
  transition: transform 120ms ease, box-shadow 120ms ease;
}

.max-cta:hover {
  transform: translate(-1px, -1px);
  box-shadow: 5px 6px 0 #111111;
}
```

---

## 8. Multi-Layered "Beautiful Shadows" Elevation Tokens

Use smooth, light-source-consistent multi-layer shadows instead of harsh single-layer drop shadows:

```css
:root {
  --shadow-soft-sm:
    0 1px 2px rgba(16, 24, 40, 0.04),
    0 3px 6px rgba(16, 24, 40, 0.04),
    0 8px 16px rgba(16, 24, 40, 0.05);

  --shadow-soft-md:
    0 1px 2px rgba(16, 24, 40, 0.03),
    0 4px 8px rgba(16, 24, 40, 0.04),
    0 12px 24px rgba(16, 24, 40, 0.05),
    0 24px 48px rgba(16, 24, 40, 0.06);

  --shadow-soft-lg:
    0 2px 4px rgba(16, 24, 40, 0.03),
    0 8px 16px rgba(16, 24, 40, 0.04),
    0 20px 40px rgba(16, 24, 40, 0.06),
    0 40px 80px rgba(16, 24, 40, 0.08);
}
```
