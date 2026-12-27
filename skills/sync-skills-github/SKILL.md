---
name: sync-skills-github
description: >-
  Syncs local AI agent skills (Antigravity, Codex, Claude Code, and installed
  skill collections) into the local GitHub skills repository, regenerates
  INDEX.md and README.md stats, runs a strict privacy/secret leak guard so
  personal memory never leaves the machine, and commits/pushes updates to
  GitHub. Use when the user asks to sync, update, backup, or push local skills
  to GitHub (e.g., "обнови скилы на GitHub", "синхронизируй скилы с гитхабом",
  "sync skills to github").
---

# Sync Local Skills to GitHub

Synchronize your active local skills into the GitHub skills repository (`skills/<name>/SKILL.md`) while strictly excluding personal memory, backups, caches, and secrets.

## Safety Invariants

- **Skills only**: never stage or push personal memory (`brain/`, `*memory*`, `*.zip`), notes, `.env`, keys, or plugin runtime caches.
- **Never bypass `.gitignore`**: never run `git add -f`.
- **Privacy Guard is mandatory**: if the privacy check reports any violation, stop and resolve it before committing or pushing.
- **Confirm before destructive remote actions**: never force-push (`git push --force`).

## Workflow

Locate the helper script at [scripts/sync-skills.ps1](./scripts/sync-skills.ps1). Determine `<repo-path>` (the local clone of your GitHub skills repo, e.g., `d:\AI Skills`, or pass `-RepoPath`).

### 1. Preview Changes (Dry Run)

Always start with a dry run to see which skills will be added, updated, or removed:

```powershell
powershell -ExecutionPolicy Bypass -File "<path-to-this-skill>\scripts\sync-skills.ps1" -RepoPath "<repo-path>" -DryRun
```

Review the summary (`Added`, `Updated`, `Removed`, `Unchanged`) and confirm no unwanted skills are included.

### 2. Sync & Regenerate Index

Run the sync without `-Push` first to update `skills/`, regenerate `INDEX.md`, refresh summary counts in `README.md`, and run the Privacy & Secret Leak Guard:

```powershell
powershell -ExecutionPolicy Bypass -File "<path-to-this-skill>\scripts\sync-skills.ps1" -RepoPath "<repo-path>"
```

Optional flags:
- `-SkipCollections` — sync only user/core skill directories (skip large plugin collections like `ecc`, `sumi`, `awesome-skills`).
- `-SyncSelfToLocal` — copy any local edits made to `skills/sync-skills-github` back to your local agent skill folders.

### 3. Inspect Git Diff

Check what changed before publishing:

```powershell
git -C "<repo-path>" status --short
git -C "<repo-path>" diff --stat
```

Verify that only `skills/`, `INDEX.md`, `README.md`, or `.gitignore` appear.

### 4. Commit and Push to GitHub

Run with `-Push` to re-verify the Privacy Guard, stage only allowed paths (`skills`, `INDEX.md`, `README.md`, `.gitignore`), commit, and push to `origin`:

```powershell
powershell -ExecutionPolicy Bypass -File "<path-to-this-skill>\scripts\sync-skills.ps1" -RepoPath "<repo-path>" -Push
```

You can provide a custom commit message with `-CommitMessage "sync: add new video skills"`.

### 5. Verify Result

Confirm the working tree is clean and remote is updated:

```powershell
git -C "<repo-path>" status
git -C "<repo-path>" log -1 --oneline
```

## Source Priority & Deduplication

When the same skill name exists in multiple local directories, the first source wins:

1. **Core (Antigravity)**: `~/.gemini/config/plugins/personal-brain/skills`
2. **AI-Delegator**: `~/.gemini/config/plugins/ai-delegator/skills`
3. **Codex**: `~/.codex/skills` (excluding `.system` and denylisted junk)
4. **Claude Code (User)**: `~/.claude/skills` (excluding folders without `SKILL.md`)
5. **Claude Collections** (latest cached version): `sumi`, `ecc`, `awesome-skills`, `claude-dcp`

## Local Machine Overrides (Optional)

Create a gitignored `.sync-skills.local.json` file in `<repo-path>` to customize paths or extra privacy checks without committing local paths:

```json
{
  "repoPath": "D:\\AI Skills",
  "extraSources": [
    { "category": "Custom", "path": "D:\\my-custom-skills" }
  ],
  "extraExcludeSkillNames": ["some-temp-skill"],
  "forbiddenContentPatterns": ["my-private-project-codename"]
}
```
