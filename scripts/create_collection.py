#!/usr/bin/env python3
import argparse
import json
import sys
import urllib.error
import urllib.request


def main():
    parser = argparse.ArgumentParser(description="Create or reuse a Zotero local collection path via Codex bridge.")
    parser.add_argument("collection", help="Collection path, e.g. 'AI/LLM/RAG'")
    parser.add_argument("--base", default="http://127.0.0.1:23119", help="Zotero local server base URL")
    args = parser.parse_args()

    data = json.dumps({"collectionPath": args.collection}).encode("utf-8")
    req = urllib.request.Request(
        args.base.rstrip("/") + "/codex/createCollection",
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
