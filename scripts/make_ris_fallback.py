#!/usr/bin/env python3
import argparse
import json
import os


def ris_escape(value):
    return str(value or "").replace("\r", " ").replace("\n", " ").strip()


def line(tag, value):
    value = ris_escape(value)
    return f"{tag}  - {value}\n" if value else ""


def main():
    parser = argparse.ArgumentParser(description="Create RIS fallback metadata for manual Zotero import.")
    parser.add_argument("metadata_json")
    args = parser.parse_args()

    metadata_path = os.path.abspath(os.path.expanduser(args.metadata_json))
    with open(metadata_path, "r", encoding="utf-8") as f:
        payload = json.load(f)

    item = payload.get("item", {})
    out = ["TY  - JOUR\n"]
    out.append(line("TI", item.get("title")))
    for creator in item.get("creators", []):
        name = creator.get("name") or " ".join(x for x in [creator.get("firstName"), creator.get("lastName")] if x)
        out.append(line("AU", name))
    out.append(line("DO", item.get("DOI")))
    out.append(line("PY", item.get("date")))
    out.append(line("JO", item.get("publicationTitle")))
    out.append(line("UR", item.get("url") or payload.get("sourceUrl")))
    out.append(line("L1", payload.get("pdfPath")))
    out.append("ER  - \n")

    ris_path = os.path.splitext(metadata_path)[0] + ".ris"
    with open(ris_path, "w", encoding="utf-8") as f:
        f.write("".join(out))
    print(ris_path)


if __name__ == "__main__":
    main()
