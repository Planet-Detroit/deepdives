#!/usr/bin/env python3
"""Pre-publish check for the deep dives site.

Run from the repo root:  python3 scripts/check_site.py

Checks, in plain terms:
  1. Every image and local link on every page points at a file that exists
     (catches a misspelled photo name or a story folder that was renamed).
  2. Every in-page jump link (href="#love") has a matching id on that page.
  3. stories.json is valid and lists every story folder, and every entry's
     url points at a folder that exists.
Exits with status 1 and lists the problems if anything fails.
"""
import json
import pathlib
import re
import sys
from urllib.parse import urlparse, unquote

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://deepdives.planetdetroit.org/"
problems = []

pages = [p for p in ROOT.rglob("index.html")
         if ".git" not in p.parts and ".netlify" not in p.parts]

for page in pages:
    html = page.read_text(encoding="utf-8")
    ids = set(re.findall(r'\bid="([^"]+)"', html))
    refs = re.findall(r'\b(?:src|href)="([^"]+)"', html)
    refs += re.findall(r"url\(([^)]+)\)", html)
    for ref in refs:
        ref = ref.strip("'\"")
        if ref.startswith("#"):
            if len(ref) > 1 and ref[1:] not in ids:
                problems.append(f"{page.relative_to(ROOT)}: jump link {ref} has no matching id")
            continue
        if ref.startswith(SITE):  # absolute link to our own site: check the file too
            ref_path = ROOT / unquote(urlparse(ref).path.lstrip("/"))
        elif re.match(r"^(https?:|mailto:|tel:|data:|//)", ref):
            continue
        else:
            ref_path = (page.parent / unquote(ref.split("#")[0].split("?")[0])).resolve()
        if ref_path.is_dir():
            ref_path = ref_path / "index.html"
        if not ref_path.exists():
            problems.append(f"{page.relative_to(ROOT)}: missing file for {ref}")

stories = json.loads((ROOT / "stories.json").read_text(encoding="utf-8"))
slugs = {s["slug"] for s in stories}
for s in stories:
    folder = ROOT / urlparse(s["url"]).path.strip("/")
    if not (folder / "index.html").exists():
        problems.append(f"stories.json: {s['slug']} url has no page at {folder.relative_to(ROOT)}")
for page in ROOT.glob("*/*/index.html"):
    if page.parent.name not in slugs:
        problems.append(f"stories.json: story folder {page.parent.name} is not registered")

if problems:
    print("PROBLEMS FOUND:")
    for p in problems:
        print("  -", p)
    sys.exit(1)
print(f"OK: {len(pages)} pages checked, {len(stories)} stories registered, no broken links.")
