"""Fetch AAT links for all items in a Heron (Omeka-S) item set.

Reads items from the Heron API, extracts MoMu thesaurus URIs from
dcterms:medium, then resolves each to its AAT equivalent.

Usage:
    python fetch_aat.py <item_set_id>
    python fetch_aat.py <item_set_id> -o output.tsv
"""

import argparse
import math
import sys
import logging

import requests
from bs4 import BeautifulSoup

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

HERON_BASE_URL = "https://heron.libis.be/momu/api/items"
PER_PAGE = 50
THESAURUS_DOMAIN = "thesaurus.momu.be/opentheso/api/ark:"
AAT_DOMAIN = "vocab.getty.edu/aat/"


def fetch_items(item_set_id: int) -> list[dict]:
    """Fetch all items from an Omeka-S item set, handling pagination."""
    params = {"item_set_id": item_set_id, "per_page": PER_PAGE, "page": 1}
    resp = requests.get(HERON_BASE_URL, params=params, timeout=30)
    resp.raise_for_status()

    total = int(resp.headers.get("Omeka-S-Total-Results", 0))
    total_pages = math.ceil(total / PER_PAGE) if total > 0 else 1
    logger.info("Item set %s: %d items (%d pages)", item_set_id, total, total_pages)

    items = resp.json()

    for page in range(2, total_pages + 1):
        params["page"] = page
        resp = requests.get(HERON_BASE_URL, params=params, timeout=30)
        resp.raise_for_status()
        items.extend(resp.json())
        logger.info("Fetched page %d/%d", page, total_pages)

    return items


def extract_thesaurus_uris(item: dict) -> list[str]:
    """Extract unique thesaurus.momu.be URIs from dcterms:medium."""
    seen = set()
    uris = []
    for entry in item.get("dcterms:medium", []):
        if entry.get("type") == "uri":
            uri = entry.get("@id", "")
            if THESAURUS_DOMAIN in uri and uri not in seen:
                seen.add(uri)
                uris.append(uri)
    return uris


def extract_aat_url(momu_url: str, timeout: int = 30) -> str | None:
    """Fetch a MoMu thesaurus page and return the AAT link, or None."""
    try:
        resp = requests.get(momu_url, timeout=timeout)
        resp.raise_for_status()
    except requests.RequestException as e:
        logger.warning("Failed to fetch %s: %s", momu_url, e)
        return None

    soup = BeautifulSoup(resp.text, "html.parser")
    for a in soup.find_all("a", href=True):
        if AAT_DOMAIN in a["href"]:
            return a["href"]

    logger.warning("No AAT link found on %s", momu_url)
    return None


def main():
    parser = argparse.ArgumentParser(
        description="Fetch AAT links for all items in a Heron item set."
    )
    parser.add_argument("item_set_id", type=int, help="Omeka-S item set ID")
    parser.add_argument(
        "--output", "-o", dest="output", help="Output TSV file (default: stdout)"
    )
    args = parser.parse_args()

    # Step 1: Fetch all items
    items = fetch_items(args.item_set_id)

    # Step 2: Collect all unique thesaurus URIs across all items
    all_uris = set()
    for item in items:
        all_uris.update(extract_thesaurus_uris(item))

    logger.info("Found %d unique thesaurus URIs to resolve", len(all_uris))

    # Step 3: Resolve each thesaurus URI to its AAT link (once per URI)
    aat_cache: dict[str, str | None] = {}
    for i, uri in enumerate(sorted(all_uris), 1):
        logger.info("Resolving AAT %d/%d: %s", i, len(all_uris), uri)
        aat_cache[uri] = extract_aat_url(uri)

    # Step 4: Output
    out = open(args.output, "w", encoding="utf-8") if args.output else sys.stdout
    try:
        print("item_id\titem_title\tthesaurus_url\taat_url", file=out)
        for item in items:
            for uri in extract_thesaurus_uris(item):
                aat = aat_cache.get(uri)
                print(
                    f"{item['o:id']}\t{item['o:title']}\t{uri}\t{aat or 'NOT_FOUND'}",
                    file=out,
                )
    finally:
        if out is not sys.stdout:
            out.close()

    logger.info("Done. %d items processed.", len(items))


if __name__ == "__main__":
    main()
