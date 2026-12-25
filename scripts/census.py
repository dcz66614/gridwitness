"""Sample STAC items from four Sentinel-2 L2A pipelines and witness headers.

Pipelines (catalog, collection): Earth Search legacy sentinel-2-l2a,
Earth Search sentinel-2-c1-l2a, Earth Search sentinel-2-pre-c1-l2a,
Planetary Computer sentinel-2-l2a. Windows are fixed calendar strata;
items are drawn with a fixed seed from the first search page (limit=100)
of each window -- a convenience frame within window, disclosed as such.
Every asset-level proj:shape declaration on an https GeoTIFF asset of a
sampled item is checked by Range-reading its header. Concurrency <= 32.
"""
import json
import os
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from grid_witness.core import classify, parse_tiff_header  # noqa: E402
from grid_witness.fetch import fetch_header, search  # noqa: E402

ES = "https://earth-search.aws.element84.com/v1"
PC = "https://planetarycomputer.microsoft.com/api/stac/v1"
PIPELINES = [
    {"pipeline": "earthsearch-legacy", "api": ES, "collection": "sentinel-2-l2a", "sign": None,
     "windows": ["2020-06-01T00:00:00Z/2020-06-30T00:00:00Z", "2023-06-01T00:00:00Z/2023-06-30T00:00:00Z",
                 "2026-12-01T00:00:00Z/2026-12-25T00:00:00Z"]},
    {"pipeline": "earthsearch-c1", "api": ES, "collection": "sentinel-2-c1-l2a", "sign": None,
     "windows": ["2020-06-01T00:00:00Z/2020-06-30T00:00:00Z", "2023-06-01T00:00:00Z/2023-06-30T00:00:00Z",
                 "2026-12-01T00:00:00Z/2026-12-25T00:00:00Z"]},
    {"pipeline": "earthsearch-pre-c1", "api": ES, "collection": "sentinel-2-pre-c1-l2a", "sign": None,
     "windows": ["2022-12-01T00:00:00Z/2022-12-31T00:00:00Z"]},
    {"pipeline": "planetary-computer", "api": PC, "collection": "sentinel-2-l2a", "sign": "planetary-computer",
     "windows": ["2020-06-01T00:00:00Z/2020-06-30T00:00:00Z", "2023-06-01T00:00:00Z/2023-06-30T00:00:00Z",
                 "2026-12-01T00:00:00Z/2026-12-25T00:00:00Z"]},
]
SEED = 20261225
ITEMS_PER_WINDOW = 5


def determinable_assets(item):
    out = []
    for name, asset in sorted((item.get("assets") or {}).items()):
        href = asset.get("href", "")
        if asset.get("proj:shape") and href.startswith("https://") and \
                href.split("?")[0].lower().endswith((".tif", ".tiff")):
            out.append((name, asset))
    return out


def check_one(job):
    pipe, window, item, name, asset = job
    rec = {"pipeline": pipe["pipeline"], "collection": pipe["collection"], "window": window,
           "item": item["id"], "datetime": item.get("properties", {}).get("datetime"),
           "asset": name, "declared_shape": asset.get("proj:shape"),
           "declared_transform": asset.get("proj:transform"), "href": asset["href"]}
    try:
        data = fetch_header(asset["href"], sign=pipe["sign"])
        rec["bytes_read"] = len(data)
        actual = parse_tiff_header(data)
        cls, reasons = classify(asset.get("proj:shape"), asset.get("proj:transform"), actual)
        rec.update({"class": cls, "reasons": reasons,
                    "actual_shape": [actual["height"], actual["width"]],
                    "actual_scale": list(actual["scale"]) if actual["scale"] else None,
                    "actual_origin": list(actual["origin"]) if actual["origin"] else None})
    except Exception as exc:
        rec.update({"class": "fetch_error", "error": str(exc)[:200]})
    return rec


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "main"
    rng = random.Random(SEED if mode == "main" else 9201)
    jobs = []
    frame = []
    for pipe in PIPELINES:
        for window in (pipe["windows"][:1] if mode=="pilot" else pipe["windows"]):
            result = search(pipe["api"], pipe["collection"], window, limit=100)
            feats = result["features"]
            frame.append({"pipeline": pipe["pipeline"], "window": window,
                          "number_matched": result.get("numberMatched"), "page": len(feats)})
            if mode == "pilot":
                items = feats[:1]
            else:
                items = rng.sample(feats, min(ITEMS_PER_WINDOW, len(feats)))
            for item in items:
                assets = determinable_assets(item)
                if mode == "pilot":
                    assets = assets[:12]
                for name, asset in assets:
                    jobs.append((pipe, window, item, name, asset))
    print(f"{mode}: {len(jobs)} asset jobs", flush=True)
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=32) as pool:
        records = list(pool.map(check_one, jobs))
    out = os.path.join(os.path.dirname(__file__), "..", "data",
                       "pilot_records.jsonl" if mode == "pilot" else "records.jsonl")
    with open(out, "w") as fh:
        for rec in records:
            fh.write(json.dumps(rec) + "\n")
    meta = {"mode": mode, "seed": SEED if mode == "main" else 9201, "frame": frame,
            "jobs": len(jobs), "elapsed_s": round(time.time() - t0, 1),
            "fetched_at_unix": int(t0)}
    with open(out.replace(".jsonl", "_meta.json"), "w") as fh:
        json.dump(meta, fh, indent=2)
    from collections import Counter
    print(Counter(r["class"] for r in records))
    print(Counter((r["pipeline"], r["class"]) for r in records))


if __name__ == "__main__":
    main()
