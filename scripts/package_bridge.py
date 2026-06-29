#!/usr/bin/env python3
import argparse
import os
import zipfile


def main():
    skill_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    default_src = os.path.join(skill_dir, "assets", "codex-zotero-bridge")
    default_out = os.path.join(skill_dir, "assets", "codex-zotero-bridge.xpi")

    parser = argparse.ArgumentParser(description="Package the Codex Zotero Bridge plugin template as an XPI.")
    parser.add_argument("--src", default=default_src)
    parser.add_argument("--out", default=default_out)
    args = parser.parse_args()

    src = os.path.abspath(os.path.expanduser(args.src))
    out = os.path.abspath(os.path.expanduser(args.out))
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
      for root, _dirs, files in os.walk(src):
          for name in files:
              if name.startswith(".") or name == "__MACOSX":
                  continue
              path = os.path.join(root, name)
              zf.write(path, os.path.relpath(path, src))
    print(out)


if __name__ == "__main__":
    main()
