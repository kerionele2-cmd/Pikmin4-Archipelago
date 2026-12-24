"""Build a local page index from Pikipedia's published sitemap."""
import argparse
import gzip
import json
from pathlib import Path
from urllib.parse import unquote, urlparse
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SITEMAP = "https://www.pikminwiki.com/sitemap/sitemap-index-wiki.xml"
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}


def fetch(url):
    if urlparse(url).hostname != "www.pikminwiki.com":
        raise ValueError(f"Unexpected sitemap host: {url}")
    request = Request(url, headers={"User-Agent": "PikminAPReference/1.0"})
    with urlopen(request, timeout=45) as response:
        data = response.read()
    return gzip.decompress(data) if data.startswith(b"\x1f\x8b") else data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "docs/pikipedia-index.jsonl")
    args = parser.parse_args()
    index = ET.fromstring(fetch(SITEMAP))
    pages = {}
    for entry in index.findall("s:sitemap", NS):
        url = entry.findtext("s:loc", namespaces=NS)
        root = ET.fromstring(fetch(url))
        for page in root.findall("s:url", NS):
            link = page.findtext("s:loc", namespaces=NS)
            if not link:
                continue
            title = unquote(urlparse(link).path).removeprefix("/").replace("_", " ") or "Main Page"
            pages[link] = {"title": title, "url": link,
                           "lastmod": page.findtext("s:lastmod", namespaces=NS)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as output:
        for link in sorted(pages):
            output.write(json.dumps(pages[link], ensure_ascii=False) + "\n")
    print(f"{len(pages)} pages indexed in {args.output}")


if __name__ == "__main__":
    main()
