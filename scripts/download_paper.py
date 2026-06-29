#!/usr/bin/env python3
import argparse
import hashlib
import html.parser
import json
import os
import re
import sys
import urllib.parse
import urllib.request


class MetaParser(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}
        self.links = []

    def handle_starttag(self, tag, attrs):
        data = {k.lower(): v for k, v in attrs if k and v}
        if tag.lower() == "meta":
            key = (data.get("name") or data.get("property") or "").lower()
            content = data.get("content")
            if key and content:
                self.meta.setdefault(key, []).append(content.strip())
        if tag.lower() == "a" and data.get("href"):
            self.links.append(data["href"])


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 codex-zotero-local-save/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.geturl(), resp.headers, resp.read()


def safe_stem(text):
    text = re.sub(r"\s+", " ", text or "paper").strip()
    text = re.sub(r"[^A-Za-z0-9._ -]+", "", text)[:120].strip()
    return re.sub(r"\s+", "_", text) or "paper"


def first(meta, *keys):
    for key in keys:
        values = meta.get(key.lower())
        if values:
            return values[0]
    return None


def all_values(meta, *keys):
    out = []
    for key in keys:
        out.extend(meta.get(key.lower(), []))
    return out


def arxiv_pdf_url(url):
    parsed = urllib.parse.urlparse(url)
    if "arxiv.org" not in parsed.netloc:
        return None
    path = parsed.path
    if path.startswith("/abs/"):
        return urllib.parse.urlunparse(parsed._replace(path=path.replace("/abs/", "/pdf/", 1)))
    if path.startswith("/pdf/"):
        return url
    return None


def find_pdf_url(page_url, headers, body):
    ctype = headers.get_content_type()
    if ctype == "application/pdf" or body[:5] == b"%PDF-":
        return page_url

    parser = MetaParser()
    parser.feed(body.decode("utf-8", errors="replace"))

    for key in ("citation_pdf_url", "bepress_citation_pdf_url"):
        value = first(parser.meta, key)
        if value:
            return urllib.parse.urljoin(page_url, value)

    arxiv = arxiv_pdf_url(page_url)
    if arxiv:
        return arxiv

    for href in parser.links:
        absolute = urllib.parse.urljoin(page_url, href)
        if re.search(r"\.pdf($|[?#])", absolute, re.I) or "/pdf/" in urllib.parse.urlparse(absolute).path:
            return absolute

    return None


def metadata_from_html(url, body):
    parser = MetaParser()
    parser.feed(body.decode("utf-8", errors="replace"))
    meta = parser.meta
    authors = all_values(meta, "citation_author")
    creators = [{"creatorType": "author", "lastName": author} for author in authors]
    title = first(meta, "citation_title", "dc.title", "og:title") or "Untitled paper"

    item = {
        "itemType": "journalArticle",
        "title": title,
        "creators": creators,
        "DOI": first(meta, "citation_doi", "dc.identifier"),
        "date": first(meta, "citation_publication_date", "citation_date", "dc.date"),
        "publicationTitle": first(meta, "citation_journal_title", "citation_conference_title"),
        "url": url,
    }
    return {k: v for k, v in item.items() if v not in (None, [], "")}


def write_file(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def main():
    parser = argparse.ArgumentParser(description="Download a paper PDF and write Zotero-style metadata JSON.")
    parser.add_argument("url", help="Paper page URL or direct PDF URL")
    parser.add_argument("--outdir", default=os.path.expanduser("~/Documents/Papers/_codex_cache"))
    parser.add_argument("--collection", help="Collection path to create/use when saving to Zotero, e.g. 'AI/LLM/RAG'")
    parser.add_argument("--collection-key", help="Existing Zotero collection key to use when saving")
    args = parser.parse_args()

    page_url, headers, body = fetch(args.url)
    item = metadata_from_html(page_url, body) if body[:5] != b"%PDF-" else {"itemType": "journalArticle", "title": "Downloaded paper", "url": page_url}
    pdf_url = find_pdf_url(page_url, headers, body)
    if not pdf_url:
        print("No PDF URL found on page", file=sys.stderr)
        return 2

    final_pdf_url, pdf_headers, pdf_body = fetch(pdf_url)
    if pdf_body[:5] != b"%PDF-" and pdf_headers.get_content_type() != "application/pdf":
        print(f"Downloaded content does not look like a PDF: {final_pdf_url}", file=sys.stderr)
        return 3

    digest = hashlib.sha256(final_pdf_url.encode("utf-8")).hexdigest()[:10]
    stem = safe_stem(item.get("title")) + "-" + digest
    pdf_path = os.path.abspath(os.path.join(os.path.expanduser(args.outdir), stem + ".pdf"))
    metadata_path = os.path.abspath(os.path.join(os.path.expanduser(args.outdir), stem + ".metadata.json"))

    write_file(pdf_path, pdf_body)
    payload = {
        "item": item,
        "pdfPath": pdf_path,
        "pdfUrl": final_pdf_url,
        "sourceUrl": page_url,
        "tags": ["codex-import"],
        "collectionKey": None,
    }
    if args.collection:
        payload["collectionPath"] = args.collection
    if args.collection_key:
        payload["collectionKey"] = args.collection_key
    write_file(metadata_path, json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8"))
    print(json.dumps({"pdfPath": pdf_path, "metadataPath": metadata_path}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
