# Zotero Local Save

[中文](README-zh.md) | English

Codex skill for downloading papers and saving them into a local Zotero Desktop library with PDF attachments.

It keeps the workflow local: Codex downloads a PDF to a temporary cache, sends metadata plus the local PDF path to Zotero Desktop, and Zotero imports the PDF into its managed storage. No Zotero Web API key is required.

## Contents

- [Features](#features)
- [Install the Skill](#install-the-skill)
- [Install the Zotero Bridge](#install-the-zotero-bridge)
- [Quick Usage](#quick-usage)
- [Import from papers.cool](#import-from-paperscool)
- [Notes](#notes)
- [Acknowledgements](#acknowledgements)

## Features

- Download a paper PDF and create Zotero-style metadata.
- Save the paper into local Zotero with the PDF attached.
- Create or reuse nested Zotero collections.
- Search a `papers.cool` venue page by keyword and import matching papers.
- Fall back to PDF + RIS export if the local Zotero bridge is unavailable.

## Install the Skill

Copy this folder into your Codex skills directory:

```bash
mkdir -p ~/.codex/skills
cp -R zotero-local-save ~/.codex/skills/
```

Restart Codex.

## Install the Zotero Bridge

Install the companion Zotero plugin so Codex can ask Zotero Desktop to create items and import local PDFs.

Build the XPI:

```bash
python3 ~/.codex/skills/zotero-local-save/scripts/package_bridge.py
```

Install this file in Zotero:

```text
~/.codex/skills/zotero-local-save/assets/codex-zotero-bridge.xpi
```

In Zotero:

```text
Tools -> Add-ons / Plugins -> Install Add-on From File
```

Restart Zotero and verify:

```bash
python3 ~/.codex/skills/zotero-local-save/scripts/zotero_ping.py --bridge
```

Expected result:

```json
{"ok": true, "service": "codex-zotero-bridge"}
```

## Quick Usage

After installing the skill and Zotero bridge, talk to Codex in natural language.

Examples:

```text
Download this paper and save it to Zotero:
https://arxiv.org/abs/2401.00001
```

```text
Create a Zotero collection named vad/iclr/2025iclr.
```

Codex will call the helper scripts in this skill, such as `download_paper.py`, `save_to_zotero.py`, `create_collection.py`, or `papers_cool_import.py`, depending on the request.

## Import from papers.cool

`papers.cool` exposes venue pages such as:

```text
https://papers.cool/venue/AAAI.2025
https://papers.cool/venue/ICLR.2025
```

The helper script reads a venue page, parses paper titles, authors, summaries, keywords, and PDF links, filters by keyword, downloads matching papers, and can optionally import them into Zotero.

Example: import AAAI 2025 papers matching `video anomaly` into `vad/2025aaai`:

User prompt:

```text
Search AAAI 2025 papers related to video anomaly and import them into Zotero under vad/2025aaai.
```

Codex may run:

```bash
python3 ~/.codex/skills/zotero-local-save/scripts/papers_cool_import.py AAAI.2025 \
  --query "video anomaly" \
  --collection "vad/2025aaai" \
  --import-zotero
```

Multiple query terms are OR-matched by default:

```bash
python3 ~/.codex/skills/zotero-local-save/scripts/papers_cool_import.py AAAI.2025 \
  --query "video anomaly" \
  --query "video anomaly detection" \
  --collection "vad/2025aaai"
```

Add `--all` to require every query term.

Without `--import-zotero`, the script only downloads PDFs and writes `.metadata.json` files.

## Notes

- Do not write directly to `zotero.sqlite`.
- Do not copy files directly into Zotero `storage`.
- Zotero decides the final attachment path.
- Publisher PDFs that require browser cookies or institutional access may fail to download directly.
- The bundled XPI is generated from `assets/codex-zotero-bridge/`; rebuild it after changing plugin code.

## Acknowledgements

Thanks to [papers.cool](https://papers.cool/) for providing a convenient venue-based paper index used by the batch import workflow.
