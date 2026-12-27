# AI Skills

Curated, deduplicated collection of AI agent skills (`SKILL.md`) synced from local Antigravity, Codex, and Claude Code environments.

> **Skills only.** Personal memory, notes, backups, plugin caches, and credentials are strictly excluded via `.gitignore` and an automated privacy guard before every push.

## Repository Structure

```text
.
├── skills/                     # Deduplicated skills (<skill-name>/SKILL.md)
│   ├── sync-skills-github/     # Built-in skill to sync local skills -> GitHub
│   └── ...
├── INDEX.md                    # Auto-generated catalog grouped by source
├── README.md
└── .gitignore
```

<!-- SKILLS_SUMMARY_START -->
## Skills Summary

**Total unique skills:** 497 _(synced 2026-12-27)_

| Source | Count |
|---|---:|
| Core (Antigravity) | 20 |
| AI-Delegator | 3 |
| Codex | 20 |
| Claude Code (User) | 101 |
| Sumi Design | 45 |
| ECC | 281 |
| Awesome Skills | 25 |
| Claude DCP | 2 |
<!-- SKILLS_SUMMARY_END -->

See the full categorized catalog in [INDEX.md](./INDEX.md).

## Sync Local Skills to GitHub

Use the built-in [`sync-skills-github`](./skills/sync-skills-github/SKILL.md) skill or run its script directly on Windows (PowerShell 5.1+):

```powershell
# 1. Preview changes (dry run, no files modified)
powershell -ExecutionPolicy Bypass -File ".\skills\sync-skills-github\scripts\sync-skills.ps1" -DryRun

# 2. Sync local skills into this repo, regenerate INDEX.md, and run privacy checks
powershell -ExecutionPolicy Bypass -File ".\skills\sync-skills-github\scripts\sync-skills.ps1"

# 3. Sync, verify privacy guard, commit, and push to GitHub
powershell -ExecutionPolicy Bypass -File ".\skills\sync-skills-github\scripts\sync-skills.ps1" -Push
```

### Optional Local Overrides (`.sync-skills.local.json`)

Create a gitignored `.sync-skills.local.json` file in the repository root to customize extra local skill sources, denylisted skill names, or machine-specific privacy patterns without committing local paths.
