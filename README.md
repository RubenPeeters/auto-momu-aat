# auto-aat-momu

Automatically resolve [AAT (Art & Architecture Thesaurus)](http://www.getty.edu/research/tools/vocabularies/aat/) links for items in the MoMu collection.

The script reads items from the [Heron (Omeka-S) API](https://heron.libis.be/momu/api), extracts material/technique identifiers from the [MoMu thesaurus](https://thesaurus.momu.be/opentheso/), and resolves each to its AAT equivalent.

## Setup

Requires Python 3.10+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

## Usage

### Basic: print to stdout

```bash
uv run python fetch_aat.py <item_set_id>
```

### Save to file

```bash
uv run python fetch_aat.py <item_set_id> -o output.tsv
```

### Example

```bash
uv run python fetch_aat.py 369909
```

```
item_id  item_title  thesaurus_url                                                     aat_url
16019    ST2202      https://thesaurus.momu.be/opentheso/api/ark:/34546/conbftpmn-n     http://vocab.getty.edu/aat/300053653
16019    ST2202      https://thesaurus.momu.be/opentheso/api/ark:/34546/con670lf3-f     NOT_FOUND
16019    ST2202      https://thesaurus.momu.be/opentheso/api/ark:/34546/conrmwdwb-t     http://vocab.getty.edu/aat/300183896
16019    ST2202      https://thesaurus.momu.be/opentheso/api/ark:/34546/concsvhxv-f     http://vocab.getty.edu/aat/300014087
16019    ST2202      https://thesaurus.momu.be/opentheso/api/ark:/34546/connpl04k-4     http://vocab.getty.edu/aat/300234006
```

## Output format

Tab-separated (TSV) with four columns:

| Column | Description |
|---|---|
| `item_id` | Omeka-S item ID |
| `item_title` | Item title (typically the inventory number) |
| `thesaurus_url` | MoMu thesaurus URI from `dcterms:medium` |
| `aat_url` | Resolved AAT link, or `NOT_FOUND` if no AAT equivalent exists |

Each row represents one thesaurus concept for one item. Items with multiple materials/techniques produce multiple rows.

## How it works

1. **Fetch items** from the Heron API for the given `item_set_id`, paginating automatically (50 items per page).
2. **Extract thesaurus URIs** from the `dcterms:medium` field of each item (entries of `type: "uri"` pointing to `thesaurus.momu.be`).
3. **Resolve AAT links** by fetching each unique thesaurus page and finding the "Equivalence exacte" link to `vocab.getty.edu/aat/`. Results are cached so each thesaurus concept is only fetched once, even if it appears across many items.
4. **Output** the combined results as TSV.

## Notes

- Not all thesaurus concepts have an AAT equivalent. These are marked as `NOT_FOUND`.
- The MoMu thesaurus (Opentheso) does not expose a JSON API for individual concepts, so AAT links are extracted by parsing the HTML page.
- Duplicate thesaurus URIs within a single item (e.g. the same concept listed in both NL and EN) are deduplicated.
