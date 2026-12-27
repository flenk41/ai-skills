---
name: design-taste-frontend
description: Anti-slop frontend skill for landing pages, portfolios, and redesigns. The agent reads the brief, infers the right design direction, and ships interfaces that do not look templated. Real design systems when applicable, audit-first on redesigns, strict pre-flight check.
trust_tier: 0
trust_tier_label: "Advisory"
trust_tier_path: "Progressive disclosure: core in SKILL.md, detailed reference in references/full-guide.md"
---

# tasteskill: Anti-Slop Frontend Skill

> Landing pages, portfolios, and redesigns. Not dashboards, not data tables, not multi-step product UI.
> Every rule below is **contextual**. Read the brief first, then pull only the matching sections from `references/full-guide.md`.

## 0. Brief Inference (Read the Room First)
1. Identify **page kind**, **vibe words**, **references**, **audience**, **existing brand assets**, and **quiet constraints** (accessibility, regulated, trust-first — these override aesthetic preference).
2. Output a one-line **Design Read** before generating code:
   `Reading this as: <page kind> for <audience>, with a <vibe> language, leaning toward <design system or aesthetic family>.`
3. If genuinely ambiguous, ask **one** clarifying question — never a questionnaire dump.
4. **Anti-Default Discipline:** avoid generic LLM defaults (AI-purple gradients, centered hero over dark mesh, 3 equal feature cards, glassmorphism everywhere, infinite micro-animations, default Inter + slate-900).

## 1. The Three Dials
- `DESIGN_VARIANCE: 8` (1 = symmetric, 10 = artsy chaos)
- `MOTION_INTENSITY: 6` (1 = static, 10 = cinematic/physics)
- `VISUAL_DENSITY: 4` (1 = gallery/airy, 10 = cockpit/packed)

Adjust conversationally based on the brief:
- Minimalist / editorial / Linear-style: `5-6 / 3-4 / 2-3`
- Premium consumer / Apple-y: `7-8 / 5-7 / 3-4`
- Agency / experimental / Awwwards: `9-10 / 8-10 / 3-4`
- Trust-first / public-sector / regulated: `3-4 / 2-3 / 4-5`

## 2. Design System vs Aesthetic Direction
- **Official design system** (Fluent, Material 3, Carbon, Polaris, Atlaskit, Primer, GOV.UK, USWDS, Bootstrap, Radix, shadcn/ui, Tailwind v4): install and use the official package; one system per project; never ship uncustomized defaults.
- **Aesthetic direction** (Glassmorphism, Bento, Brutalism, Editorial, Dark Tech, Aurora, Kinetic Type): implement honestly with native CSS / Tailwind and respect `prefers-reduced-motion` and `prefers-reduced-transparency`.

## Detailed Reference (Load On Demand)
Full typography rules, layout architectures, motion patterns, color/contrast discipline, redesign audit workflow, and pre-flight checklist are stored in:
- [`references/full-guide.md`](./references/full-guide.md) — read only the sections needed for the active task (use line ranges or search instead of loading the entire 87 KB guide at once).
