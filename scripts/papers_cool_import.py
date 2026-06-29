#!/usr/bin/env python3
import argparse
import gzip
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request


def fetch_text(url):
    opener = urllib.request.build_opener()
    opener.addheaders = [
        ("User-Agent", "Mozilla/5.0 codex-zotero-local-save/1.0"),
        ("Accept-Encoding", "gzip"),
    ]
    with opener.open(url, timeout=60) as resp:
        data = resp.read()
    if data[:2] == b"\x1f\x8b":
        return gzip.decompress(data).decode("utf-8", errors="ignore")
    return data.decode("utf-8", errors="ignore")


def fetch_bytes(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 codex-zotero-local-save/1.0"})
    with urllib.request.urlopen(req, timeout=90) as resp:
        return resp.read()


def text_content(fragment):
    return html.unescape(re.sub(r"<.*?>", "", fragment or "")).strip()


def safe_stem(text):
    text = re.sub(r"[^A-Za-z0-9._ -]+", "", text or "paper")[:120].strip()
    return re.sub(r"\s+", "_", text) or "paper"


def creators(authors):
    out = []
    for author in authors:
        parts = author.split()
        if len(parts) >= 2:
            out.append({"creatorType": "author", "firstName": " ".join(parts[:-1]), "lastName": parts[-1]})
        elif author:
            out.append({"creatorType": "author", "lastName": author})
    return out


def parse_papers(html_text, venue):
    papers = []
    panels = re.split(r'(?=<div id="[^"]+@[A-Za-z0-9_-]+" class="panel paper")', html_text)
    for panel in panels:
        mid = re.search(r'<div id="([^"]+)" class="panel paper"[^>]*keywords="([^"]*)"', panel)
        if not mid:
            continue
        paper_id = html.unescape(mid.group(1))
        keywords = html.unescape(mid.group(2))
        title_match = re.search(r'<a id="title-[^"]+" class="title-link[^"]*" href="([^"]+)"[^>]*>(.*?)</a>', panel, re.S)
        pdf_match = re.search(r'<a id="pdf-[^"]+"[^>]*data="([^"]+)"', panel)
        summary_match = re.search(r'<p id="summary-[^"]+" class="summary[^"]*">(.*?)</p>', panel, re.S)
        if not title_match or not pdf_match:
            continue
        authors = [text_content(a) for a in re.findall(r'<a class="author[^"]*"[^>]*>(.*?)</a>', panel, re.S)]
        title = text_content(title_match.group(2))
        paper_path = html.unescape(title_match.group(1))
        paper_url = urllib.parse.urljoin("https://papers.cool", paper_path)
        pdf_url = html.unescape(pdf_match.group(1))
        summary = text_content(summary_match.group(1)) if summary_match else ""
        papers.append({
            "id": paper_id,
            "venue": venue,
            "title": title,
            "authors": authors,
            "summary": summary,
            "keywords": keywords,
            "paper_url": paper_url,
            "pdf_url": pdf_url,
        })
    return papers


def matches(paper, include_terms, require_all):
    haystack = " ".join([
        paper.get("title", ""),
        paper.get("summary", ""),
        paper.get("keywords", ""),
    ]).lower()
    terms = [term.lower() for term in include_terms if term]
    if not terms:
        return True
    if require_all:
        return all(term in haystack for term in terms)
    return any(term in haystack for term in terms)


def write_payload(paper, pdf_path, metadata_path, collection):
    year_match = re.search(r"(20\d\d)", paper["venue"])
    year = year_match.group(1) if year_match else ""
    item = {
        "itemType": "conferencePaper",
        "title": paper["title"],
        "creators": creators(paper.get("authors", [])),
        "date": year,
        "proceedingsTitle": f"{paper['venue']} accepted papers",
        "conferenceName": paper["venue"],
        "url": paper["paper_url"],
        "abstractNote": paper.get("summary", ""),
    }
    payload = {
        "item": {k: v for k, v in item.items() if v not in ("", [], None)},
        "pdfPath": pdf_path,
        "pdfUrl": paper["pdf_url"],
        "sourceUrl": paper["paper_url"],
        "tags": ["codex-import", paper["venue"]],
    }
    if collection:
        payload["collectionPath"] = collection
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def post_json(url, payload):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={"Content-Type": "application/json", "User-Agent": "codex-zotero-local-save/1.0"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", errors="replace")


def main():
    parser = argparse.ArgumentParser(description="Filter a papers.cool venue page, download matching PDFs, and optionally import into local Zotero.")
    parser.add_argument("venue", help="papers.cool venue id, e.g. AAAI.2025")
    parser.add_argument("--query", action="append", default=[], help="Keyword/phrase to match. Repeat for multiple terms.")
    parser.add_argument("--all", action="store_true", help="Require all --query terms instead of any term.")
    parser.add_argument("--show", type=int, default=2500, help="papers.cool show parameter")
    parser.add_argument("--outdir", default=os.path.expanduser("~/Documents/Papers/_codex_cache/papers_cool"))
    parser.add_argument("--collection", help="Zotero collection path, e.g. 'vad/2025aaai'")
    parser.add_argument("--import-zotero", action="store_true", help="POST each metadata payload to the local Zotero bridge after downloading")
    parser.add_argument("--base", default="http://127.0.0.1:23119", help="Zotero local server base URL")
    args = parser.parse_args()

    venue_url = f"https://papers.cool/venue/{urllib.parse.quote(args.venue)}?show={args.show}"
    papers = parse_papers(fetch_text(venue_url), args.venue)
    hits = [paper for paper in papers if matches(paper, args.query, args.all)]

    outdir = os.path.abspath(os.path.expanduser(os.path.join(args.outdir, args.venue)))
    os.makedirs(outdir, exist_ok=True)

    metadata_files = []
    print(json.dumps({"venue": args.venue, "papers": len(papers), "matches": len(hits)}, ensure_ascii=False))
    for paper in hits:
        stem = safe_stem(paper["title"]) + "-" + paper["id"].split("@")[0]
        pdf_path = os.path.join(outdir, stem + ".pdf")
        metadata_path = os.path.join(outdir, stem + ".metadata.json")
        print(f"DOWNLOAD\t{paper['title']}", file=sys.stderr)
        pdf_bytes = fetch_bytes(paper["pdf_url"])
        if not pdf_bytes.startswith(b"%PDF"):
            print(f"WARN: downloaded content may not be a PDF: {paper['pdf_url']}", file=sys.stderr)
        with open(pdf_path, "wb") as f:
            f.write(pdf_bytes)
        write_payload(paper, os.path.abspath(pdf_path), os.path.abspath(metadata_path), args.collection)
        metadata_files.append(os.path.abspath(metadata_path))
        if args.import_zotero:
            with open(metadata_path, "r", encoding="utf-8") as f:
                payload = json.load(f)
            print(post_json(args.base.rstrip("/") + "/codex/savePaper", payload))

    print(json.dumps({"metadataFiles": metadata_files}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except urllib.error.URLError as exc:
        print(f"Network error: {exc}", file=sys.stderr)
        raise SystemExit(1)
