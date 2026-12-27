---
name: graphify
description: "Use for any question about a codebase, its architecture, file relationships, or project content — especially when graphify-out/ exists, where the question should be treated as a graphify query first. Turns any input (code, docs, papers, images, videos) into a persistent knowledge graph with god nodes, community detection, and query/path/explain tools."
---

# /graphify

Turn any folder of files into a navigable knowledge graph with community detection, an honest audit trail (`EXTRACTED`/`INFERRED`/`AMBIGUOUS`), and outputs: interactive HTML, GraphRAG-ready JSON, and `GRAPH_REPORT.md`.

## Quick Usage
```text
/graphify [path|github-url] [--mode deep] [--update] [--directed] [--no-viz] [--wiki] [--mcp] [--watch]
/graphify query "<question>" [--dfs] [--budget 1500]
/graphify path "<NodeA>" "<NodeB>"
/graphify explain "<Node>"
/graphify add <url> [--author "Name"] [--contributor "Name"]
```

## Fast Path (Always Check First)
1. If invoked with `--help` or `-h` only, print the Usage block and stop.
2. **Existing graph fast path:** If `graphify-out/graph.json` exists in the project root AND the user asks a natural-language question about the codebase (not an explicit rebuild like `--update` or `--cluster-only`), **skip pipeline Steps 1–5** and jump directly to `references/query.md` (`graphify query "<question>"`).
3. If no path is given, default to `.`. If a GitHub URL or multiple paths are given, run Step 0 (`references/github-and-merge.md`).

## Progressive Disclosure References (Read Only What the Command Needs)
- **Full step-by-step build pipeline (install detection, AST/semantic extraction, clustering, HTML/report generation):** [`references/full-pipeline.md`](./references/full-pipeline.md)
- **Query / path / explain on existing graph:** [`references/query.md`](./references/query.md)
- **GitHub cloning & multi-repo merge:** [`references/github-and-merge.md`](./references/github-and-merge.md)
- **Incremental `--update`:** [`references/update.md`](./references/update.md)
- **Extraction schema & edge confidence rules:** [`references/extraction-spec.md`](./references/extraction-spec.md)
- **Exports (SVG, GraphML, Neo4j, FalkorDB, Obsidian, Wiki):** [`references/exports.md`](./references/exports.md)
- **Add URL / watch mode:** [`references/add-watch.md`](./references/add-watch.md)
- **Hooks & audio/video transcription:** [`references/hooks.md`](./references/hooks.md), [`references/transcribe.md`](./references/transcribe.md)
