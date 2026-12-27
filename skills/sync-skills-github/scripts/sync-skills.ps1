<#
.SYNOPSIS
    Syncs local AI skills (Antigravity, Codex, Claude Code, and collections) into
    a GitHub skills repository, updates INDEX.md & README.md, runs a strict
    privacy/secret leak guard, and optionally commits & pushes to GitHub.
.NOTES
    Compatible with Windows PowerShell 5.1 and PowerShell 7+.
#>
[CmdletBinding()]
param(
    [string]$RepoPath = "",
    [switch]$DryRun,
    [switch]$Push,
    [switch]$SkipCollections,
    [switch]$SyncSelfToLocal,
    [string]$CommitMessage = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

function Write-Info([string]$msg) { Write-Host "[sync] $msg" -ForegroundColor Cyan }
function Write-Ok([string]$msg)   { Write-Host "[ok]   $msg" -ForegroundColor Green }
function Write-Warn([string]$msg) { Write-Host "[warn] $msg" -ForegroundColor Yellow }
function Write-Err([string]$msg)  { Write-Host "[FAIL] $msg" -ForegroundColor Red }

# ---------------------------------------------------------------------------
# 1. Resolve repository path and optional local gitignored config
# ---------------------------------------------------------------------------
function Resolve-RepoPath([string]$ExplicitPath) {
    if (-not [string]::IsNullOrWhiteSpace($ExplicitPath)) {
        return (Resolve-Path -LiteralPath $ExplicitPath).Path
    }
    # If invoked from <repo>\skills\sync-skills-github\scripts\sync-skills.ps1
    $candidate = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..\..\..")).Path
    if ((Test-Path -LiteralPath (Join-Path $candidate ".git")) -or
        (Test-Path -LiteralPath (Join-Path $candidate "README.md"))) {
        if ((Split-Path -Leaf (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))) -eq "skills") {
            return $candidate
        }
    }
    # Check standard local defaults
    $defaults = @(
        "D:\AI Skills",
        (Join-Path $env:USERPROFILE "AI Skills"),
        (Join-Path $env:USERPROFILE "ai-skills")
    )
    foreach ($d in $defaults) {
        if (Test-Path -LiteralPath $d) { return (Resolve-Path -LiteralPath $d).Path }
    }
    throw "Could not auto-detect RepoPath. Pass -RepoPath '<path-to-ai-skills-repo>'."
}

$RepoRoot = Resolve-RepoPath $RepoPath
$SkillsTargetRoot = Join-Path $RepoRoot "skills"
$LocalConfigPath = Join-Path $RepoRoot ".sync-skills.local.json"

$localConfig = $null
if (Test-Path -LiteralPath $LocalConfigPath) {
    try {
        $localConfig = Get-Content -LiteralPath $LocalConfigPath -Raw -Encoding UTF8 | ConvertFrom-Json
        Write-Info "Loaded local config: .sync-skills.local.json"
    } catch {
        Write-Warn "Failed to parse .sync-skills.local.json: $_"
    }
}

Write-Info "Repository root: $RepoRoot"
if ($DryRun) { Write-Warn "DRY RUN mode enabled - no files will be modified." }

# ---------------------------------------------------------------------------
# 2. Helpers: denylist, file filtering, hashing, frontmatter parsing
# ---------------------------------------------------------------------------
$DenylistPatterns = @(
    # Duplicate/legacy artifacts
    "*-alt-*", ".legacy-*", ".*",
    # Irrelevant vendor/bioinformatics/app-dump skill packs
    "boltz-*", "ngs-*", "*-phewas-skill", "scrna-seq-qc",
    "alphafold-skill", "bgee-skill", "bindingdb-skill", "biorxiv-skill",
    "biostudies-*", "cbioportal-skill", "cellxgene-skill", "chebi-skill",
    "chembl-skill", "civic-skill", "clinicaltrials-skill", "clinvar-*",
    "efo-ontology-skill", "encode-skill", "ensembl-skill", "epigraphdb-skill",
    "eqtl-*", "eva-skill", "genebass-*", "gnomad-*", "gtex-*", "gwas-*",
    "hmdb-skill", "human-protein-atlas-skill", "ipd-skill", "locus-to-gene-*",
    "metabolights-skill", "mgnify-skill", "ncbi-*", "opentargets-skill",
    "pharmgkb-skill", "pride-skill", "proteomexchange-skill", "pubchem-*",
    "quickgo-skill", "rcsb-pdb-skill", "reactome-skill", "research-router-skill",
    "rhea-skill", "rnacentral-skill", "string-skill", "uniprot-skill",
    "shopify-*", "twilio-*", "zoom-*", "build-zoom-*", "setup-zoom-*",
    "jianying.*", "jingying.*", "capcut-*", "canvas-node-cli",
    "timeline-draft-cli", "lark-doc", "adobe-*", "canva-*",
    "dropbox-*", "*-dropbox-*", "airtable-*", "mixpanel-*", "circleci-*",
    "zotero"
)

if ($localConfig -and $localConfig.PSObject.Properties.Name -contains "extraExcludeSkillNames") {
    foreach ($pat in $localConfig.extraExcludeSkillNames) {
        if (-not [string]::IsNullOrWhiteSpace($pat)) { $DenylistPatterns += $pat }
    }
}

$ExcludedDirNames = [System.Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
@(
    ".git", "node_modules", "__pycache__", ".venv", "venv",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", "dist"
) | ForEach-Object { [void]$ExcludedDirNames.Add($_) }

$ExcludedFileWildcards = @(
    "*.bak", "*.orig", "*.tmp", "*.zip", "*.tar", "*.gz", "*.tgz", "*.7z", "*.rar",
    "*.db", "*.sqlite", "*.sqlite3", "*.pem", "*.key", "*.p12", "*.pfx",
    ".env", ".env.*", "Thumbs.db", ".DS_Store", "desktop.ini", "*.pyc"
)

function Test-SkillExcluded([string]$Name) {
    foreach ($pat in $DenylistPatterns) {
        if ($Name -like $pat) { return $true }
    }
    return $false
}

function Test-FileExcluded([string]$FileName) {
    foreach ($pat in $ExcludedFileWildcards) {
        if ($FileName -like $pat) { return $true }
    }
    return $false
}

function Get-LatestPluginSkillsDir([string]$BaseDir) {
    if (-not (Test-Path -LiteralPath $BaseDir)) { return $null }
    $versions = Get-ChildItem -LiteralPath $BaseDir -Directory -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending
    foreach ($v in $versions) {
        $skillsSub = Join-Path $v.FullName "skills"
        if (Test-Path -LiteralPath $skillsSub) { return $skillsSub }
    }
    return $null
}

function Get-RelativeCleanFiles([string]$DirPath) {
    $result = @{}
    if (-not (Test-Path -LiteralPath $DirPath)) { return $result }
    $rootNorm = $DirPath.TrimEnd('\') + '\'
    $queue = New-Object System.Collections.Generic.Queue[string]
    $queue.Enqueue($DirPath)
    while ($queue.Count -gt 0) {
        $cur = $queue.Dequeue()
        foreach ($sub in (Get-ChildItem -LiteralPath $cur -Directory -Force -ErrorAction SilentlyContinue)) {
            if ($ExcludedDirNames.Contains($sub.Name)) { continue }
            $queue.Enqueue($sub.FullName)
        }
        foreach ($f in (Get-ChildItem -LiteralPath $cur -File -Force -ErrorAction SilentlyContinue)) {
            if (Test-FileExcluded $f.Name) { continue }
            $rel = $f.FullName.Substring($rootNorm.Length)
            $result[$rel] = $f.FullName
        }
    }
    return $result
}

function Get-FileSha256([string]$Path) {
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $stream = [System.IO.File]::OpenRead($Path)
        try {
            $bytes = $sha.ComputeHash($stream)
            return ([System.BitConverter]::ToString($bytes)).Replace("-", "")
        } finally {
            $stream.Dispose()
        }
    } finally {
        $sha.Dispose()
    }
}

function Parse-SkillMetadata([string]$SkillMdPath, [string]$FallbackName) {
    $name = $FallbackName
    $desc = ""
    if (-not (Test-Path -LiteralPath $SkillMdPath)) {
        return [PSCustomObject]@{ Name = $name; Description = $desc }
    }
    $text = [System.IO.File]::ReadAllText($SkillMdPath, [System.Text.Encoding]::UTF8)
    $lines = $text -split "\r?\n"
    if ($lines.Count -gt 2 -and $lines[0].Trim() -eq "---") {
        $inDescBlock = $false
        $descParts = @()
        for ($i = 1; $i -lt $lines.Count; $i++) {
            $line = $lines[$i]
            if ($line.Trim() -eq "---") { break }
            if ($inDescBlock) {
                if ($line -match '^\s+(.+)$') {
                    $descParts += $Matches[1].Trim()
                    continue
                } else {
                    $inDescBlock = $false
                }
            }
            if ($line -match '^\s*name\s*:\s*(.+)$') {
                $val = $Matches[1].Trim().Trim('"').Trim("'")
                if (-not [string]::IsNullOrWhiteSpace($val)) { $name = $val }
            } elseif ($line -match '^\s*description\s*:\s*(.*)$') {
                $raw = $Matches[1].Trim()
                if ($raw -eq ">" -or $raw -eq ">-" -or $raw -eq "|" -or $raw -eq "|-") {
                    $inDescBlock = $true
                } else {
                    $descParts += $raw.Trim('"').Trim("'")
                }
            }
        }
        $desc = ($descParts -join " ").Trim()
    }
    # Clean markdown pipes and whitespace
    $desc = ($desc -replace '\s+', ' ').Replace('|', '\/')
    if ($desc.Length -gt 140) { $desc = $desc.Substring(0, 137).TrimEnd() + "..." }
    return [PSCustomObject]@{ Name = $name; Description = $desc }
}

# ---------------------------------------------------------------------------
# 3. Discover local skill sources (ordered by priority; first source wins)
# ---------------------------------------------------------------------------
$userHome = $env:USERPROFILE
$sources = New-Object System.Collections.Generic.List[object]

$sources.Add([PSCustomObject]@{
    Category = "Core (Antigravity)"
    Path     = Join-Path $userHome ".gemini\config\plugins\personal-brain\skills"
})
$sources.Add([PSCustomObject]@{
    Category = "AI-Delegator"
    Path     = Join-Path $userHome ".gemini\config\plugins\ai-delegator\skills"
})
$sources.Add([PSCustomObject]@{
    Category = "Codex"
    Path     = Join-Path $userHome ".codex\skills"
})
$sources.Add([PSCustomObject]@{
    Category = "Claude Code (User)"
    Path     = Join-Path $userHome ".claude\skills"
})

if ($localConfig -and $localConfig.PSObject.Properties.Name -contains "extraSources") {
    foreach ($es in $localConfig.extraSources) {
        if ($es.path) {
            $sources.Add([PSCustomObject]@{
                Category = if ($es.category) { $es.category } else { "Custom" }
                Path     = $es.path
            })
        }
    }
}

if (-not $SkipCollections) {
    $pluginCache = Join-Path $userHome ".claude\plugins\cache"
    $collectionDefs = @(
        @{ Category = "Sumi Design";    Base = Join-Path $pluginCache "sumi-marketplace\sumi" },
        @{ Category = "ECC";            Base = Join-Path $pluginCache "ecc\ecc" },
        @{ Category = "Awesome Skills"; Base = Join-Path $pluginCache "local-plugins\awesome-skills" },
        @{ Category = "Claude DCP";     Base = Join-Path $pluginCache "local-plugins\claude-dcp" }
    )
    foreach ($cd in $collectionDefs) {
        $resolved = Get-LatestPluginSkillsDir $cd.Base
        if ($resolved) {
            $sources.Add([PSCustomObject]@{
                Category = $cd.Category
                Path     = $resolved
            })
        }
    }
}

# Collect unique skills across all sources
$collected = [ordered]@{}
$categoryOrder = New-Object System.Collections.Generic.List[string]
foreach ($src in $sources) {
    if (-not $categoryOrder.Contains($src.Category)) { $categoryOrder.Add($src.Category) }
    if (-not (Test-Path -LiteralPath $src.Path)) { continue }
    $dirs = Get-ChildItem -LiteralPath $src.Path -Directory -Force -ErrorAction SilentlyContinue |
        Sort-Object Name
    foreach ($d in $dirs) {
        if (Test-SkillExcluded $d.Name) { continue }
        $skillMd = Join-Path $d.FullName "SKILL.md"
        if (-not (Test-Path -LiteralPath $skillMd)) { continue }
        $key = $d.Name.ToLowerInvariant()
        if (-not $collected.Contains($key)) {
            $collected[$key] = [PSCustomObject]@{
                Name     = $d.Name
                Category = $src.Category
                Source   = $d.FullName
            }
        }
    }
}

# Ensure sync-skills-github itself is always preserved if present in repo
$selfInRepo = Join-Path $SkillsTargetRoot "sync-skills-github"
if (-not $collected.Contains("sync-skills-github") -and (Test-Path -LiteralPath (Join-Path $selfInRepo "SKILL.md"))) {
    $collected["sync-skills-github"] = [PSCustomObject]@{
        Name     = "sync-skills-github"
        Category = "Core (Antigravity)"
        Source   = $selfInRepo
    }
}

Write-Info "Discovered $($collected.Count) unique local skills across $($sources.Count) sources."

# Optionally sync sync-skills-github from repo back to local agent folders FIRST
# so repo edits are never overwritten by older local copies.
if ($SyncSelfToLocal -and -not $DryRun -and (Test-Path -LiteralPath $selfInRepo)) {
    $localTargets = @(
        (Join-Path $userHome ".gemini\config\plugins\personal-brain\skills\sync-skills-github"),
        (Join-Path $userHome ".claude\skills\sync-skills-github"),
        (Join-Path $userHome ".codex\skills\sync-skills-github")
    )
    foreach ($t in $localTargets) {
        $parent = Split-Path -Parent $t
        if (Test-Path -LiteralPath $parent) {
            New-Item -ItemType Directory -Path $t -Force | Out-Null
            Copy-Item -Path (Join-Path $selfInRepo "*") -Destination $t -Recurse -Force
            Write-Ok "Updated local skill copy: $t"
        }
    }
}

# ---------------------------------------------------------------------------
# 4. Sync skills into <RepoRoot>\skills\ using SHA-256 comparison
# ---------------------------------------------------------------------------
if (-not $DryRun -and -not (Test-Path -LiteralPath $SkillsTargetRoot)) {
    New-Item -ItemType Directory -Path $SkillsTargetRoot -Force | Out-Null
}

$addedSkills = New-Object System.Collections.Generic.List[string]
$updatedSkills = New-Object System.Collections.Generic.List[string]
$removedSkills = New-Object System.Collections.Generic.List[string]
$unchangedCount = 0

foreach ($entry in $collected.Values) {
    $destDir = Join-Path $SkillsTargetRoot $entry.Name
    $srcPathNorm = (Resolve-Path -LiteralPath $entry.Source).Path
    $destExists = Test-Path -LiteralPath $destDir
    if ($destExists -and ((Resolve-Path -LiteralPath $destDir).Path -ieq $srcPathNorm)) {
        $unchangedCount++
        continue
    }

    $srcFiles = Get-RelativeCleanFiles $entry.Source
    $dstFiles = if ($destExists) { Get-RelativeCleanFiles $destDir } else { @{} }

    $skillChanged = $false
    if (-not $destExists) {
        $addedSkills.Add($entry.Name)
        $skillChanged = $true
        if (-not $DryRun) {
            New-Item -ItemType Directory -Path $destDir -Force | Out-Null
            foreach ($rel in $srcFiles.Keys) {
                $dstFile = Join-Path $destDir $rel
                $parent = Split-Path -Parent $dstFile
                if (-not (Test-Path -LiteralPath $parent)) {
                    New-Item -ItemType Directory -Path $parent -Force | Out-Null
                }
                Copy-Item -LiteralPath $srcFiles[$rel] -Destination $dstFile -Force
            }
        }
    } else {
        # Copy new or changed files
        foreach ($rel in $srcFiles.Keys) {
            $dstFile = Join-Path $destDir $rel
            $needCopy = $false
            if (-not $dstFiles.ContainsKey($rel)) {
                $needCopy = $true
            } else {
                $srcLen = (Get-Item -LiteralPath $srcFiles[$rel]).Length
                $dstLen = (Get-Item -LiteralPath $dstFile).Length
                if ($srcLen -ne $dstLen) {
                    $needCopy = $true
                } elseif ((Get-FileSha256 $srcFiles[$rel]) -ne (Get-FileSha256 $dstFile)) {
                    $needCopy = $true
                }
            }
            if ($needCopy) {
                $skillChanged = $true
                if (-not $DryRun) {
                    $parent = Split-Path -Parent $dstFile
                    if (-not (Test-Path -LiteralPath $parent)) {
                        New-Item -ItemType Directory -Path $parent -Force | Out-Null
                    }
                    Copy-Item -LiteralPath $srcFiles[$rel] -Destination $dstFile -Force
                }
            }
        }
        # Remove stale files inside skill dir
        foreach ($rel in $dstFiles.Keys) {
            if (-not $srcFiles.ContainsKey($rel)) {
                $skillChanged = $true
                if (-not $DryRun) {
                    Remove-Item -LiteralPath $dstFiles[$rel] -Force
                }
            }
        }
        # Also remove any excluded files/dirs that might be lingering in dest
        if (-not $DryRun) {
            Get-ChildItem -LiteralPath $destDir -Recurse -File -Force -ErrorAction SilentlyContinue |
                Where-Object { Test-FileExcluded $_.Name } |
                ForEach-Object { $skillChanged = $true; Remove-Item -LiteralPath $_.FullName -Force }
        }
        if ($skillChanged) { $updatedSkills.Add($entry.Name) } else { $unchangedCount++ }
    }
}

# Remove skills deleted locally from repo/skills
if (Test-Path -LiteralPath $SkillsTargetRoot) {
    foreach ($existing in (Get-ChildItem -LiteralPath $SkillsTargetRoot -Directory -Force)) {
        $key = $existing.Name.ToLowerInvariant()
        if ($key -eq "sync-skills-github") { continue }
        if (-not $collected.Contains($key)) {
            $removedSkills.Add($existing.Name)
            if (-not $DryRun) {
                Remove-Item -LiteralPath $existing.FullName -Recurse -Force
            }
        }
    }
}

Write-Ok "Sync summary: +$($addedSkills.Count) added, ~$($updatedSkills.Count) updated, -$($removedSkills.Count) removed, =$unchangedCount unchanged."
if ($addedSkills.Count -gt 0 -and $addedSkills.Count -le 30) {
    Write-Host "  Added:   $($addedSkills -join ', ')"
}
if ($updatedSkills.Count -gt 0 -and $updatedSkills.Count -le 30) {
    Write-Host "  Updated: $($updatedSkills -join ', ')"
}
if ($removedSkills.Count -gt 0 -and $removedSkills.Count -le 30) {
    Write-Host "  Removed: $($removedSkills -join ', ')"
}

# ---------------------------------------------------------------------------
# 5. Regenerate INDEX.md and README.md summary section
# ---------------------------------------------------------------------------
$byCategory = [ordered]@{}
foreach ($cat in $categoryOrder) { $byCategory[$cat] = New-Object System.Collections.Generic.List[object] }
foreach ($entry in ($collected.Values | Sort-Object Name)) {
    if (-not $byCategory.Contains($entry.Category)) {
        $byCategory[$entry.Category] = New-Object System.Collections.Generic.List[object]
    }
    $mdPath = if ($DryRun) { Join-Path $entry.Source "SKILL.md" } else { Join-Path (Join-Path $SkillsTargetRoot $entry.Name) "SKILL.md" }
    $meta = Parse-SkillMetadata $mdPath $entry.Name
    $byCategory[$entry.Category].Add([PSCustomObject]@{
        DirName     = $entry.Name
        Name        = $meta.Name
        Description = $meta.Description
    })
}

$today = (Get-Date).ToString("yyyy-MM-dd")
$indexLines = New-Object System.Collections.Generic.List[string]
$indexLines.Add("# AI Skills Index")
$indexLines.Add("")
$indexLines.Add("Total unique skills: **$($collected.Count)** (last synced: $today).")
$indexLines.Add("")
$indexLines.Add("## Categories")
$indexLines.Add("")
foreach ($cat in $byCategory.Keys) {
    $items = $byCategory[$cat]
    if ($items.Count -eq 0) { continue }
    $anchor = ($cat.ToLowerInvariant() -replace '[^a-z0-9\s-]', '' -replace '\s+', '-')
    $indexLines.Add("- [$cat](#$anchor) ($($items.Count))")
}
$indexLines.Add("")
foreach ($cat in $byCategory.Keys) {
    $items = $byCategory[$cat]
    if ($items.Count -eq 0) { continue }
    $indexLines.Add("## $cat ($($items.Count))")
    $indexLines.Add("")
    $indexLines.Add("| Skill | Description |")
    $indexLines.Add("|---|---|")
    foreach ($item in ($items | Sort-Object DirName)) {
        $link = "[``$($item.DirName)``](skills/$($item.DirName)/SKILL.md)"
        $indexLines.Add("| $link | $($item.Description) |")
    }
    $indexLines.Add("")
}

if (-not $DryRun) {
    [System.IO.File]::WriteAllText((Join-Path $RepoRoot "INDEX.md"), ($indexLines -join "`n") + "`n", $utf8NoBom)
    Write-Ok "Regenerated INDEX.md ($($collected.Count) skills)."

    $readmePath = Join-Path $RepoRoot "README.md"
    if (Test-Path -LiteralPath $readmePath) {
        $readmeText = [System.IO.File]::ReadAllText($readmePath, [System.Text.Encoding]::UTF8)
        $summaryLines = New-Object System.Collections.Generic.List[string]
        $summaryLines.Add("<!-- SKILLS_SUMMARY_START -->")
        $summaryLines.Add("## Skills Summary")
        $summaryLines.Add("")
        $summaryLines.Add("**Total unique skills:** $($collected.Count) _(synced $today)_")
        $summaryLines.Add("")
        $summaryLines.Add("| Source | Count |")
        $summaryLines.Add("|---|---:|")
        foreach ($cat in $byCategory.Keys) {
            $cnt = $byCategory[$cat].Count
            if ($cnt -gt 0) { $summaryLines.Add("| $cat | $cnt |") }
        }
        $summaryLines.Add("<!-- SKILLS_SUMMARY_END -->")
        $replacement = $summaryLines -join "`n"
        if ($readmeText -match '(?s)<!-- SKILLS_SUMMARY_START -->.*?<!-- SKILLS_SUMMARY_END -->') {
            $updatedReadme = [regex]::Replace($readmeText, '(?s)<!-- SKILLS_SUMMARY_START -->.*?<!-- SKILLS_SUMMARY_END -->', $replacement)
            [System.IO.File]::WriteAllText($readmePath, $updatedReadme, $utf8NoBom)
            Write-Ok "Updated README.md summary table."
        }
    }
}

# ---------------------------------------------------------------------------
# 6. Privacy & Secret Leak Guard (ALWAYS runs before push)
# ---------------------------------------------------------------------------
function Invoke-PrivacyGuard([string]$Root) {
    $violations = New-Object System.Collections.Generic.List[string]

    # 6a. Top-level allowlist check (ignore .git, .github, and gitignored local config)
    $allowedRootDirs = @(".git", ".github", "skills")
    $allowedRootFiles = @(".gitignore", "README.md", "INDEX.md", "LICENSE", ".sync-skills.local.json")
    foreach ($item in (Get-ChildItem -LiteralPath $Root -Force)) {
        if ($item.PSIsContainer) {
            if ($allowedRootDirs -notcontains $item.Name) {
                $violations.Add("Unexpected root directory: $($item.Name)")
            }
        } else {
            if ($allowedRootFiles -notcontains $item.Name) {
                $violations.Add("Unexpected root file: $($item.Name)")
            }
        }
    }

    # 6b. Scan all files under skills/ and root docs
    $currentUserPathRegex = '(?i)C:[\\/]Users[\\/]' + [regex]::Escape($env:USERNAME) + '[\\/]'
    $secretRegexes = @(
        @{ Label = "GitHub token";      Pattern = '\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b|\bgithub_pat_[A-Za-z0-9_]{20,}\b' },
        @{ Label = "Anthropic/OAI key"; Pattern = '\bsk-(ant|proj)-[A-Za-z0-9_-]{24,}\b' },
        @{ Label = "AWS access key";    Pattern = '\bAKIA[0-9A-Z]{16}\b' },
        @{ Label = "Private key block"; Pattern = '-----BEGIN (RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----\r?\n[A-Za-z0-9+/=]{20,}' },
        @{ Label = "Local user path";   Pattern = $currentUserPathRegex }
    )

    if ($localConfig -and $localConfig.PSObject.Properties.Name -contains "forbiddenContentPatterns") {
        foreach ($fp in $localConfig.forbiddenContentPatterns) {
            if (-not [string]::IsNullOrWhiteSpace($fp)) {
                $secretRegexes += @{ Label = "Local private pattern"; Pattern = [regex]::Escape($fp) }
            }
        }
    }

    $binaryExts = [System.Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
    @(".png",".jpg",".jpeg",".gif",".webp",".ico",".ttf",".otf",".woff",".woff2",".pdf",".mp4",".mp3",".wav",".exe",".dll",".pyc",".svg") |
        ForEach-Object { [void]$binaryExts.Add($_) }

    $filesToScan = New-Object System.Collections.Generic.List[System.IO.FileInfo]
    foreach ($f in @("README.md", "INDEX.md", ".gitignore")) {
        $p = Join-Path $Root $f
        if (Test-Path -LiteralPath $p) { $filesToScan.Add((Get-Item -LiteralPath $p)) }
    }
    $skillsDir = Join-Path $Root "skills"
    if (Test-Path -LiteralPath $skillsDir) {
        Get-ChildItem -LiteralPath $skillsDir -Recurse -File -Force -ErrorAction SilentlyContinue | ForEach-Object {
            $filesToScan.Add($_)
        }
    }

    foreach ($file in $filesToScan) {
        $rel = $file.FullName.Substring($Root.TrimEnd('\').Length + 1)
        if (Test-FileExcluded $file.Name) {
            $violations.Add("Forbidden file in repo: $rel")
            continue
        }
        if ($file.Length -gt 2MB -or $binaryExts.Contains($file.Extension)) { continue }
        $content = [System.IO.File]::ReadAllText($file.FullName, [System.Text.Encoding]::UTF8)
        foreach ($rx in $secretRegexes) {
            if ([regex]::IsMatch($content, $rx.Pattern)) {
                $violations.Add("$($rx.Label) matched in: $rel")
            }
        }
    }

    return $violations
}

if (-not $DryRun) {
    Write-Info "Running Privacy & Secret Leak Guard..."
    $violations = @(Invoke-PrivacyGuard $RepoRoot)
    if ($violations.Count -gt 0) {
        Write-Err "Privacy Guard BLOCKED sync/push ($($violations.Count) issue(s)):"
        foreach ($v in $violations) { Write-Err "  - $v" }
        exit 1
    }
    Write-Ok "Privacy & Secret Leak Guard passed (0 issues)."
}

# ---------------------------------------------------------------------------
# 7. Optional Git Commit & Push
# ---------------------------------------------------------------------------
if ($Push) {
    if ($DryRun) {
        Write-Warn "Skipping git commit/push because -DryRun is set."
        exit 0
    }
    if (-not (Test-Path -LiteralPath (Join-Path $RepoRoot ".git"))) {
        Write-Err "Not a git repository: $RepoRoot"
        exit 1
    }

    # Explicit allowlist of paths to stage (never blind git add -A .)
    $stagePaths = @("skills", "INDEX.md", "README.md", ".gitignore")
    & git -C $RepoRoot add -A -- @stagePaths
    if ($LASTEXITCODE -ne 0) { throw "git add failed" }

    $staged = & git -C $RepoRoot diff --cached --name-only
    if (-not $staged) {
        Write-Ok "Already up to date - nothing to commit or push."
        exit 0
    }

    $msg = if (-not [string]::IsNullOrWhiteSpace($CommitMessage)) {
        $CommitMessage
    } else {
        "sync: skills (+$($addedSkills.Count) ~$($updatedSkills.Count) -$($removedSkills.Count)) $today"
    }

    Write-Info "Committing $(@($staged).Count) file(s): $msg"
    & git -C $RepoRoot commit -m $msg
    if ($LASTEXITCODE -ne 0) { throw "git commit failed" }

    Write-Info "Pushing to origin..."
    & git -C $RepoRoot push
    if ($LASTEXITCODE -ne 0) { throw "git push failed" }

    Write-Ok "Successfully synced and pushed local skills to GitHub!"
}
