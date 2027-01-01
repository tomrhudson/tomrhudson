"""Check generated profile SVGs before updating the public assets."""

from pathlib import Path
import re
import sys
from textwrap import dedent
import xml.etree.ElementTree as ET

SVG = "{http://www.w3.org/2000/svg}"
TAGS = {SVG + tag for tag in "svg title desc style defs mask g rect circle path text".split()}
CARDS = {
    "stats.svg": {"stars", "commits", "prs", "issues", "icon"},
    "top-langs.svg": {"lang-name", "lang-progress"},
}


def validate(path, required):
    if path.is_symlink() or not 0 < path.stat().st_size <= 100_000:
        raise ValueError(f"Invalid file: {path.name}")
    raw = path.read_text(encoding="utf-8")
    if re.search(r"<!DOCTYPE|<\?|@import|url\(\s*(?!#)|Something went wrong", raw, re.I):
        raise ValueError(f"Unexpected content in {path.name}")
    root = ET.fromstring(raw)
    for element in root.iter():
        if element.tag not in TAGS or any(
            key.lower().startswith("on") or key.lower().endswith("href")
            for key in element.attrib
        ):
            raise ValueError(f"Unexpected SVG element or attribute in {path.name}")
    fields = {node.get("data-testid"): node for node in root.iter()}
    if root.tag != SVG + "svg" or not required.issubset(fields):
        raise ValueError(f"Missing card data in {path.name}")
    bg = fields["card-bg"]
    if bg.get("fill") != "#151515" or bg.get("stroke-opacity") != "0":
        raise ValueError(f"Expected a borderless dark card in {path.name}")
    return dedent("\n".join(line.rstrip() for line in raw.splitlines())).strip() + "\n"


if __name__ == "__main__":
    source = Path(sys.argv[1])
    cards = {name: validate(source / name, fields) for name, fields in CARDS.items()}
    for name, content in cards.items():
        (Path("assets") / name).write_text(content, encoding="utf-8")
