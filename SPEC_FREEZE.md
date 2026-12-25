# P092 GridWitness — SPEC FREEZE (2026-12-25, before main sample)

## Question
For Sentinel-2 L2A STAC items, does the asset-level grid declaration
(`proj:shape` + `proj:transform`) agree with the actual GeoTIFF header
(ImageWidth/ImageLength, ModelPixelScale, ModelTiepoint origin)?

## Pipelines (frame)
Four producer pipelines across two catalogs, chosen because they publish
asset-level `proj:shape` on https GeoTIFF assets (verified 2026-12-25):
Earth Search `sentinel-2-l2a` (legacy), Earth Search `sentinel-2-c1-l2a`,
Earth Search `sentinel-2-pre-c1-l2a`, Planetary Computer `sentinel-2-l2a`.
Other Earth Search / Planetary Computer collections checked the same day
(landsat-c2-l2, cop-dem-glo-30/90, naip, sentinel-1-grd, modis) publish no
asset-level proj:shape and are out of frame, not counted as matches.

## Pilot (done before freeze)
48 assets (12 per pipeline, first item of first window, alphabetical assets):
48/48 determinable, 1 mismatch (legacy aot). Dot's AOT/WVP example
independently reproduced on a 2026-12-24 legacy item (aot declared
5490x5490/20m actual 1830x1830; wvp declared 5490x5490/20m actual
10980x10980; blue matched). GO gate: determinable >= 95% (met, 100%);
mismatch present in a current (2026) item (met). Cross-ecosystem claim
gate from ideation (>=6 collections / >=3 pipelines): 4 collections /
4 pipelines / 2 catalogs — claims are scoped to these pipelines, no
global STAC rate is reported.

## Definitions (frozen)
- Denominator: sampled assets with asset-level proj:shape on an https
  .tif/.tiff href whose header parses (match + mismatch + indeterminate).
- Mismatch: declared [rows, cols] != actual [height, width], or declared
  scale/origin disagree with header scale/origin beyond tolerance
  (rel 1e-6; origin abs 1e-3). Rotated declared transforms are
  indeterminate unless shape already disagrees.
- fetch_error assets are excluded from the denominator and bounded
  (Manski) in reporting. Item-level declarations, jp2/s3 assets, and
  assets without proj:shape are skipped, never counted.
- Headline: mismatch share per pipeline and pooled, with item-clustered
  descriptive SE; asset-name decomposition is mandatory (a template
  defect replicated per item must not read as independent defects).
  Also report: items with >=1 mismatch / items, and distinct
  (pipeline, asset, declared, actual) signatures.

## Sample (frozen)
Windows: 2020-06, 2023-06, 2026-12-01..25 for legacy/c1/PC;
2022-12 for pre-c1 (its archive window). Per window: search limit=100,
random sample 5 items, seed 20261225; all determinable assets per item.
Within-window frame is the first search page (convenience frame,
disclosed; no population weighting claimed). Concurrency <= 32,
16 KiB Range reads, keep-alive per host.

## Non-claims
No claim that imagery is unusable, that clients fail, or that other
catalogs/collections share the rate. A mismatch is a declaration-vs-file
inconsistency witness, nothing more.
