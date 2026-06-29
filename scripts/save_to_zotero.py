#!/usr/bin/env python3
import argparse
import json
import os
import sys
import urllib.error
import urllib.request


def main():
    parser = argparse.ArgumentParser(description="Save a downloaded paper into local Zotero via Codex bridge.")
    parser.add_argument("metadata_json", help="JSON produced by download_paper.py")
    parser.add_argument("--base", default="http://127.0.0.1:23119", help="Zotero local server base URL")
    parser.add_argument("--collection", help="Collection path to create/use, e.g. 'AI/LLM/RAG'")
    parser.add_argument("--collection-key", help="Existing Zotero collection key")
    args = parser.parse_args()

    with open(os.path.expanduser(args.metadata_json), "r", encoding="utf-8") as f:
        payload = json.load(f)

    pdf_path = os.path.expanduser(payload.get("pdfPath", ""))
    if not os.path.isfile(pdf_path):
        print(f"PDF path does not exist: {pdf_path}", file=sys.stderr)
        return 2
    payload["pdfPath"] = os.path.abspath(pdf_path)
    if args.collection:
        payload["collectionPath"] = args.collection
    if args.collection_key:
        payload["collectionKey"] = args.collection_key

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        args.base.rstrip("/") + "/codex/savePaper",
        data=data,
        method="POST",
        headers={"Content-Type": "application/json", "User-Agent": "codex-zotero-local-save/1.0"},
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            print(body)
            return 0 if 200 <= resp.status < 300 else 1
    except urllib.error.HTTPError as exc:
        print(exc.read().decode("utf-8", errors="replace"), file=sys.stderr)
        return 1
    except urllib.error.URLError as exc:
        print(f"Could not reach Codex Zotero bridge: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
