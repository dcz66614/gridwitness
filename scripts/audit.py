"""Independent second-path audit: re-fetch a seeded sample of records and
re-parse headers with a minimal independent TIFF reader (width/height only),
comparing against the census classification. Writes data/audit.json.
Sample: all mismatch signatures' first record + random matches, seed 9203,
up to 40 records. This is a parser cross-check, not a human audit; the
human-readable per-case notes are generated from the two parsers' outputs
and disclosed as such in the paper.
"""
import json
import os
import random
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from grid_witness.fetch import fetch_header  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")


def independent_wh(data):
    e = "<" if data[:2] == b"II" else ">"
    assert struct.unpack(e + "H", data[2:4])[0] == 42
    off = struct.unpack(e + "I", data[4:8])[0]
    n = struct.unpack(e + "H", data[off:off + 2])[0]
    tags = {}
    for i in range(n):
        tag, typ, cnt, val = struct.unpack(e + "HHII", data[off + 2 + i * 12:off + 14 + i * 12])
        if typ == 3 and cnt == 1:
            val = struct.unpack(e + "H", struct.pack(e + "I", val)[:2])[0]
        tags[tag] = val
    return tags[256], tags[257]


def main():
    records = [json.loads(l) for l in open(os.path.join(ROOT, "data/records.jsonl"))]
    det = [r for r in records if r["class"] in ("match", "mismatch")]
    rng = random.Random(9203)
    mism = [r for r in det if r["class"] == "mismatch"]
    match = [r for r in det if r["class"] == "match"]
    sample = mism[:20] + rng.sample(match, min(20, len(match)))
    rows = []
    for r in sample:
        sign = "planetary-computer" if r["pipeline"] == "planetary-computer" else None
        try:
            w, h = independent_wh(fetch_header(r["href"], sign=sign))
            agree = [h, w] == r["actual_shape"]
            note = (f"declared {r['declared_shape']} actual [{h}, {w}] "
                    f"census={r['class']} second-parser-agrees={agree}")
        except Exception as exc:
            agree = False
            note = f"second fetch failed: {exc}"
        rows.append({"pipeline": r["pipeline"], "item": r["item"], "asset": r["asset"],
                     "class": r["class"], "agree": agree, "note": note})
        print(rows[-1]["pipeline"], rows[-1]["asset"], r["class"], agree)
    out = {"seed": 9203, "n": len(rows), "agree": sum(r["agree"] for r in rows), "rows": rows}
    with open(os.path.join(ROOT, "data/audit.json"), "w") as fh:
        json.dump(out, fh, indent=2)
    print(out["agree"], "/", out["n"])


if __name__ == "__main__":
    main()
