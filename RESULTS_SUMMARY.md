# P092 GridWitness — results summary

Snapshot fetched 2026-12-25. All numbers from `results/summary.json`
(single source; regenerate with `scripts/analyze.py`).

- Pilot: 48/48 determinable, 1 mismatch.
- Main sample: 50 items, 850 determinable assets,
  30 mismatches = 3.53% pooled
  (item-clustered descriptive SE 0.79 pp);
  fetch errors 0, Manski bounds 3.53--3.53%.
- Legacy Earth Search pipeline: 30/240 = 12.50%,
  15/15 items affected.
- Other pipelines mismatch counts: earthsearch-c1 0/275, earthsearch-pre-c1 0/90, planetary-computer 0/245.
- Mismatch signatures: 2 distinct (pipeline, asset, declared, actual).
- Second-parser audit: 40/40 agree (seed 9203).
- Header bytes read: 13860321.

## By pipeline
| pipeline | items | determinable | mismatch | mismatch % | items affected |
|---|---|---|---|---|---|
| earthsearch-c1 | 15 | 275 | 0 | 0.00% | 0/15 |
| earthsearch-legacy | 15 | 240 | 30 | 12.50% | 15/15 |
| earthsearch-pre-c1 | 5 | 90 | 0 | 0.00% | 0/5 |
| planetary-computer | 15 | 245 | 0 | 0.00% | 0/15 |

## Mismatch signatures
| pipeline | asset | declared [rows, cols] | actual [rows, cols] | count |
|---|---|---|---|---|
| earthsearch-legacy | aot | [5490, 5490] | [1830, 1830] | 15 |
| earthsearch-legacy | wvp | [5490, 5490] | [10980, 10980] | 15 |

## Scope
Four Sentinel-2 L2A pipelines, two catalogs. No global STAC rate.
Legacy collection is superseded upstream by sentinel-2-c1-l2a.
