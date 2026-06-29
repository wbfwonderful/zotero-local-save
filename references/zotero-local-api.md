# Zotero Local API Notes

## Local Ports

Zotero Desktop exposes a local HTTP server used by Zotero Connector, commonly at:

```text
http://127.0.0.1:23119/
```

Standard Connector endpoints include `/connector/ping` and `/connector/saveItems`. Those are best for browser-translator payloads and URL-based attachment downloads.

This skill uses a custom endpoint:

```text
POST /codex/savePaper
POST /codex/createCollection
```

That endpoint is provided by the companion Zotero plugin template in `assets/codex-zotero-bridge/`. The manifest must use `applications.zotero`, not `browser_specific_settings.gecko`; Zotero's developer docs say `applications.zotero` must be present for Zotero to install the plugin. Zotero 9 also rejects local XPIs if `applications.zotero.update_url` is missing, so keep a syntactically valid HTTPS `update_url` even for a local-only plugin.

## Why a Plugin Is Needed

Codex can download a PDF to a local temporary path, but Zotero Connector's public HTTP endpoints are not designed as a stable local-file attachment upload API. A Zotero plugin runs inside the Zotero process and can call Zotero's internal item and attachment APIs, allowing Zotero to copy the source PDF into its managed storage.

## Request Shape

```json
{
  "item": {
    "itemType": "journalArticle",
    "title": "Paper title",
    "creators": [
      {"creatorType": "author", "firstName": "Ada", "lastName": "Lovelace"}
    ],
    "DOI": "10.0000/example",
    "date": "2026",
    "publicationTitle": "Journal Name",
    "url": "https://example.org/paper"
  },
  "pdfPath": "/Users/name/Documents/Papers/_codex_cache/paper.pdf",
  "tags": ["codex-import"],
  "collectionKey": null,
  "collectionPath": "AI/LLM/RAG"
}
```

Use `collectionKey` for an existing Zotero collection key. Use `collectionPath` for a slash-separated local library path; the bridge creates any missing subcollections and adds the item to the final collection.

## Create Collection Request

```json
{
  "collectionPath": "AI/LLM/RAG"
}
```

The response includes `collectionKey` for the final collection in the path.

## Expected Response

```json
{
  "ok": true,
  "itemKey": "ABCD1234",
  "attachmentKey": "EFGH5678",
  "collectionKey": "IJKL9012"
}
```

## Implementation Notes

Zotero plugin APIs can change between Zotero versions. If the template fails, inspect Zotero's current plugin documentation and adapt only the plugin code. Keep the Codex-side scripts stable: download PDF, build JSON, POST to local endpoint, fallback to RIS.
