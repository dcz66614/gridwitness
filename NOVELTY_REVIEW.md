# Novelty review — GridWitness (read 2026-12-25)

## What exists
- STAC Projection Extension (stac-extensions/projection, v2.0.0 README,
  https://github.com/stac-extensions/projection): defines proj:shape
  [rows, cols] and proj:transform, asset-level preferred, item-level as
  default for assets. Its stated purpose includes cataloguing/virtual
  layers (GDAL VRT-like) without opening assets — exactly the trust
  assumption this work witnesses. Schema validation checks field types,
  not agreement with the file.
- stac-check (https://pypi.org/project/stac_check/): linting/validation
  against STAC best practices; asset validation checks format/response
  of links. No documented check that proj:shape/transform equals the
  GeoTIFF header grid.
- rio-stac / pystac projection extension: generators that read a raster
  and stamp declarations (correct by construction for files they open).
- Earth Search issue history (Element84/earth-search): legacy
  sentinel-2-l2a metadata defects are known in other fields (BOA offset);
  the collection is superseded by sentinel-2-c1-l2a. We found no
  published population measurement of declaration-vs-header grid
  mismatch across pipelines (targeted search, not systematic; absence
  not proven).

## Contribution boundary
Not a new validator category claim and not a global STAC rate. The
increment is: (1) a stdlib-only witness CLI that Range-reads GeoTIFF
headers and classifies asset-level declarations; (2) a frozen-definition
measurement across four Sentinel-2 L2A producer pipelines / two catalogs
showing the mismatch is a single legacy pipeline's two-asset template
defect replicated per item, absent in its successor collections and in
Planetary Computer's resampled product; (3) signature-level reporting so
replication is not mistaken for independent defects.

## Risks
- Single sensor/product family: scoped claims only.
- Legacy collection is deprecated upstream; paper must say so and frame
  value as witness tool + template-defect persistence, not current
  ecosystem prevalence.
