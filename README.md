# GridWitness

> **⚠️ HONEST FAIL ARCHIVE — Gemini final review: FINAL_VERDICT: FAIL (2026-12-25).**
> This project did not pass final review and is archived as-is for the record.
> Findings below are not endorsed as a validated result. See `review/FINAL_VERDICT_R1.md`.

Witness whether a STAC item's asset-level grid declaration
(`proj:shape` / `proj:transform`) agrees with the actual GeoTIFF header,
by Range-reading 16 KiB per asset. Stdlib-only Python.

```bash
PYTHONPATH=src python3 -m grid_witness <item.json|https://.../item>
PYTHONPATH=src python3 -m grid_witness item.json --sign planetary-computer --json
```
Exit 1 = at least one mismatch, 0 = all determinable assets match,
2 = nothing determinable / unreadable item. Item-level declarations and
non-https-TIFF assets are reported as skipped, never counted.

## Finding (2026-12-25 snapshot)
Across four Sentinel-2 L2A pipelines (50 items,
850 determinable assets), 30 assets
(3.53% pooled) declare a grid their file does not have.
All mismatches are in Earth Search's legacy `sentinel-2-l2a`
(30/240 = 12.50%, every sampled item):
its `aot` asset declares 5490x5490/20 m but the file is 1830x1830/60 m,
and `wvp` declares 5490x5490/20 m but the file is 10980x10980/10 m.
The successor collections (`sentinel-2-c1-l2a`, `sentinel-2-pre-c1-l2a`)
and Planetary Computer show zero mismatches in sample. The legacy
collection is superseded upstream; this is a template defect replicated
per item, not 30 independent defects. See
`RESULTS_SUMMARY.md` and `paper/paper.pdf`.

## Reproduce
```bash
python3 scripts/census.py pilot   # 48-asset pilot
python3 scripts/census.py main    # main sample (network, ~850 header reads)
python3 scripts/analyze.py        # -> results/summary.json
python3 scripts/audit.py          # second-parser cross-check
python3 -m pytest tests -q
python3 scripts/verify_all.py
```
MIT licence.
