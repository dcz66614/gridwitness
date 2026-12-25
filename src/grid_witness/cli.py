"""grid-witness CLI: check one STAC item's asset grid declarations.

Usage: grid-witness <item.json | https://.../item> [--sign planetary-computer] [--json]
Exit 1 if any determinable asset mismatches, 0 if all match, 2 if nothing
determinable or the item cannot be read. Only asset-level proj:shape
declarations on https GeoTIFF assets are checked; item-level declarations
and non-TIFF assets are reported as skipped, never silently counted.
"""
import argparse
import json
import sys

from .core import TiffError, classify, parse_tiff_header
from .fetch import fetch_header, get_json


def check_item(item, sign=None, header_fetcher=fetch_header):
    rows = []
    for name, asset in sorted((item.get("assets") or {}).items()):
        href = asset.get("href", "")
        shape = asset.get("proj:shape")
        if not shape:
            rows.append({"asset": name, "class": "skipped_no_declaration"})
            continue
        if not href.startswith("https://") or not href.split("?")[0].lower().endswith((".tif", ".tiff")):
            rows.append({"asset": name, "class": "skipped_not_https_tiff", "href": href})
            continue
        try:
            actual = parse_tiff_header(header_fetcher(href, sign=sign))
        except Exception as exc:  # network or parse: fail closed, not a match
            rows.append({"asset": name, "class": "fetch_error", "error": str(exc)[:200]})
            continue
        cls, reasons = classify(shape, asset.get("proj:transform"), actual)
        rows.append({"asset": name, "class": cls, "reasons": reasons,
                     "declared_shape": shape,
                     "actual_shape": [actual["height"], actual["width"]]})
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(prog="grid-witness")
    ap.add_argument("item", help="STAC item JSON file or https URL")
    ap.add_argument("--sign", choices=["planetary-computer"], default=None)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        if args.item.startswith("https://"):
            item = get_json(args.item)
        else:
            with open(args.item) as fh:
                item = json.load(fh)
    except Exception as exc:
        print(f"error: cannot read item: {exc}", file=sys.stderr)
        return 2
    rows = check_item(item, sign=args.sign)
    determinable = [r for r in rows if r["class"] in ("match", "mismatch", "indeterminate")]
    mismatches = [r for r in rows if r["class"] == "mismatch"]
    if args.json:
        print(json.dumps({"item": item.get("id"), "assets": rows}, indent=2))
    else:
        for r in rows:
            extra = "; ".join(r.get("reasons", []))
            print(f"{r['asset']}: {r['class']}" + (f" ({extra})" if extra else ""))
    if not determinable:
        return 2
    return 1 if mismatches else 0


if __name__ == "__main__":
    raise SystemExit(main())
