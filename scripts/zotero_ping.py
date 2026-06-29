#!/usr/bin/env python3
import argparse
import json
import sys
import urllib.error
import urllib.request


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "codex-zotero-local-save/1.0"})
    with urllib.request.urlopen(req, timeout=5) as resp:
        return resp.status, resp.read().decode("utf-8", errors="replace")


def main():
    parser = argparse.ArgumentParser(description="Check local Zotero and optional Codex bridge endpoint.")
    parser.add_argument("--base", default="http://127.0.0.1:23119", help="Zotero local server base URL")
    parser.add_argument("--bridge", action="store_true", help="Also check /codex/ping")
    args = parser.parse_args()

    try:
        status, body = get(args.base.rstrip("/") + "/connector/ping")
    except urllib.error.URLError as exc:
        print(f"Zotero local server is not reachable: {exc}", file=sys.stderr)
        return 1

    print(json.dumps({"zotero": {"ok": status == 200, "status": status, "body": body}}, indent=2))

    if args.bridge:
        try:
            status, body = get(args.base.rstrip("/") + "/codex/ping")
        except urllib.error.URLError as exc:
            print(f"Codex Zotero bridge is not reachable: {exc}", file=sys.stderr)
            return 2
        print(json.dumps({"bridge": {"ok": status == 200, "status": status, "body": body}}, indent=2))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
