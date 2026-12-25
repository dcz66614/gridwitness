"""Aggregate data/records.jsonl into results/summary.json (single source)."""
import json
import math
import os
from collections import Counter, defaultdict

ROOT = os.path.join(os.path.dirname(__file__), "..")


def rate(k, n):
    return round(100.0 * k / n, 2) if n else None


def cluster_se(records):
    """Item-clustered descriptive SE (percentage points) of mismatch share."""
    det = [r for r in records if r["class"] in ("match", "mismatch", "indeterminate")]
    if not det:
        return None
    p = sum(r["class"] == "mismatch" for r in det) / len(det)
    by_item = defaultdict(list)
    for r in det:
        by_item[(r["pipeline"], r["item"])].append(1.0 if r["class"] == "mismatch" else 0.0)
    if len(by_item) < 2:
        return None
    s = sum((sum(v) - len(v) * p) ** 2 for v in by_item.values())
    var = s / (len(det) ** 2) * len(by_item) / (len(by_item) - 1)
    return round(100.0 * math.sqrt(var), 2)


def block(records):
    det = [r for r in records if r["class"] in ("match", "mismatch", "indeterminate")]
    mis = [r for r in det if r["class"] == "mismatch"]
    items = {(r["pipeline"], r["item"]) for r in det}
    mis_items = {(r["pipeline"], r["item"]) for r in mis}
    return {"assets": len(records), "determinable": len(det), "mismatch": len(mis),
            "match": sum(r["class"] == "match" for r in det),
            "indeterminate": sum(r["class"] == "indeterminate" for r in det),
            "fetch_error": sum(r["class"] == "fetch_error" for r in records),
            "mismatch_pct": rate(len(mis), len(det)),
            "cluster_se_pp": cluster_se(records),
            "items": len(items), "items_with_mismatch": len(mis_items),
            "items_with_mismatch_pct": rate(len(mis_items), len(items))}


def main():
    records = [json.loads(l) for l in open(os.path.join(ROOT, "data/records.jsonl"))]
    pilot = [json.loads(l) for l in open(os.path.join(ROOT, "data/pilot_records.jsonl"))]
    meta = json.load(open(os.path.join(ROOT, "data/records_meta.json")))
    by_pipe = {p: block([r for r in records if r["pipeline"] == p])
               for p in sorted({r["pipeline"] for r in records})}
    by_window = {}
    for p in by_pipe:
        for w in sorted({r["window"] for r in records if r["pipeline"] == p}):
            by_window[f"{p}|{w[:4]}"] = block(
                [r for r in records if r["pipeline"] == p and r["window"] == w])
    by_asset = {}
    for (p, a), rs in sorted(_group(records, ("pipeline", "asset")).items()):
        b = block(rs)
        if b["determinable"]:
            by_asset[f"{p}|{a}"] = {"determinable": b["determinable"], "mismatch": b["mismatch"],
                                    "mismatch_pct": b["mismatch_pct"]}
    signatures = Counter()
    for r in records:
        if r["class"] == "mismatch":
            signatures[(r["pipeline"], r["asset"], tuple(r["declared_shape"]),
                        tuple(r["actual_shape"]))] += 1
    det = [r for r in records if r["class"] in ("match", "mismatch", "indeterminate")]
    errors = [r for r in records if r["class"] == "fetch_error"]
    mis = sum(r["class"] == "mismatch" for r in det)
    summary = {
        "pilot": block(pilot),
        "pooled": block(records),
        "by_pipeline": by_pipe,
        "by_pipeline_window": by_window,
        "by_asset": by_asset,
        "mismatch_signatures": [
            {"pipeline": k[0], "asset": k[1], "declared_shape": list(k[2]),
             "actual_shape": list(k[3]), "count": v}
            for k, v in signatures.most_common()],
        "manski_fetch_error_pct": [rate(mis, len(det) + len(errors)),
                                   rate(mis + len(errors), len(det) + len(errors))],
        "bytes_read_total": sum(r.get("bytes_read", 0) for r in records),
        "meta": meta,
        "examples_mismatch": [r for r in records if r["class"] == "mismatch"][:10],
    }
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    with open(os.path.join(ROOT, "results/summary.json"), "w") as fh:
        json.dump(summary, fh, indent=2)
    print(json.dumps({k: summary[k] for k in ("pilot", "pooled", "by_pipeline",
                                              "mismatch_signatures")}, indent=2))


def _group(records, keys):
    out = defaultdict(list)
    for r in records:
        out[tuple(r[k] for k in keys)].append(r)
    return out


if __name__ == "__main__":
    main()
