---
name: zotero-local-save
description: Use this skill when the user wants Codex to download academic papers or PDFs and save them into the local Zotero Desktop library with the PDF attached, without using Zotero Web API or remote sync. The workflow uses a local Zotero plugin endpoint when available, and falls back to local PDF plus RIS metadata when not.
---

# Zotero Local Save

## Overview

Save papers into a local Zotero Desktop library by downloading the PDF to a temporary path, then asking Zotero itself to create the item and import the attachment. Never write directly to `zotero.sqlite` or Zotero `storage`.

## Workflow

1. Confirm Zotero Desktop is running:

```bash
python3 ~/.codex/skills/zotero-local-save/scripts/zotero_ping.py
```

2. Download and extract metadata:

```bash
python3 ~/.codex/skills/zotero-local-save/scripts/download_paper.py "https://example.org/paper" --outdir ~/Documents/Papers/_codex_cache
```

The script writes a PDF and a JSON metadata file. Prefer publisher/arXiv/PubMed pages with citation meta tags over generic search-result pages.

3. Save through the local Codex Zotero bridge endpoint:

```bash
python3 ~/.codex/skills/zotero-local-save/scripts/save_to_zotero.py ~/Documents/Papers/_codex_cache/paper.metadata.json
```

This posts to `http://127.0.0.1:23119/codex/savePaper`. Zotero must have the companion local plugin installed; the endpoint imports the local PDF into Zotero-managed storage.

To save into a Zotero collection path, pass `--collection`. Missing subcollections are created in the local library:

```bash
python3 ~/.codex/skills/zotero-local-save/scripts/save_to_zotero.py ~/Documents/Papers/_codex_cache/paper.metadata.json --collection "AI/LLM/RAG"
```

If the Zotero collection key is already known, use `--collection-key ABCD1234` instead.

To create a collection path without saving a paper:

```bash
python3 ~/.codex/skills/zotero-local-save/scripts/create_collection.py "AI/LLM/RAG"
```

4. If the bridge endpoint is unavailable, generate a fallback import file:

```bash
python3 ~/.codex/skills/zotero-local-save/scripts/make_ris_fallback.py ~/Documents/Papers/_codex_cache/paper.metadata.json
```

Then tell the user where the PDF and `.ris` are. Do not claim the item was saved into Zotero unless the local endpoint returns success.

## papers.cool Venue Workflow

Use this for requests like "search AAAI 2025 accepted papers for video anomaly and import them into Zotero".

`papers.cool` exposes venue lists at:

```text
https://papers.cool/venue/<VENUE>
```

The page is paginated by `skip` and `show`; use a large `show` value to fetch enough accepted papers in one request:

```text
https://papers.cool/venue/AAAI.2025?show=2500
```

Each paper panel contains the title, authors, abstract/summary, keywords, a `papers.cool` paper URL, and a PDF URL. Filter locally by matching keywords against title + summary + keywords, then download the PDF URL and import with the Zotero bridge.

Use the helper script:

```bash
python3 ~/.codex/skills/zotero-local-save/scripts/papers_cool_import.py AAAI.2025 \
  --query "video anomaly" \
  --collection "vad/2025aaai" \
  --import-zotero
```

For broader matching, pass multiple terms and omit `--all` to match any term:

```bash
python3 ~/.codex/skills/zotero-local-save/scripts/papers_cool_import.py AAAI.2025 \
  --query "video anomaly" \
  --query "video anomaly detection" \
  --collection "vad/2025aaai"
```

Use `--all` when all query phrases must appear. Without `--import-zotero`, the script only downloads PDFs and writes `.metadata.json` files.

## Companion Zotero Plugin

Use `assets/codex-zotero-bridge/` as the starting template for a local Zotero plugin. Install it into Zotero's profile plugin directory, restart Zotero, then verify:

```bash
python3 ~/.codex/skills/zotero-local-save/scripts/package_bridge.py
python3 ~/.codex/skills/zotero-local-save/scripts/zotero_ping.py --bridge
```

The plugin manifest currently allows Zotero `7.0` through `9.0.*`. Zotero expects the max version in `x.x.*` form. If Zotero rejects the XPI as incompatible after a major or minor Zotero upgrade, first check `assets/codex-zotero-bridge/manifest.json`, update the `strict_max_version`, then rerun `package_bridge.py`.

The plugin must implement `POST /codex/savePaper` inside the Zotero process. It should:

- Validate that `pdfPath` exists and points to a PDF.
- Create a regular Zotero item from the supplied metadata.
- Import the PDF with Zotero's attachment API so Zotero copies it into managed `storage`.
- If `collectionPath` is present, create missing nested collections and add the item to the final collection.
- Support `POST /codex/createCollection` for creating or reusing a nested collection path without saving an item.
- Return JSON with the Zotero item key and attachment key.

Read `references/zotero-local-api.md` before modifying the plugin template or debugging endpoint failures.

## Safety Rules

- Use local Zotero only. Do not ask for Zotero Web API keys for this workflow.
- Treat downloaded PDFs as temporary source files. Zotero decides the final attachment path.
- Do not place files directly in Zotero `storage`.
- Do not edit `zotero.sqlite`.
- If the paper requires browser login cookies, explain that Codex may not be able to fetch the PDF directly and ask the user for an accessible URL or downloaded PDF.
