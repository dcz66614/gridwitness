"""Generate RESULTS_SUMMARY.md, README.md and paper/paper.tex from summary.json."""
import json
import os

ROOT = os.path.join(os.path.dirname(__file__), "..")
S = json.load(open(os.path.join(ROOT, "results/summary.json")))
AUDIT = json.load(open(os.path.join(ROOT, "data/audit.json"))) if os.path.exists(
    os.path.join(ROOT, "data/audit.json")) else {"n": 0, "agree": 0}
P = S["pooled"]
BP = S["by_pipeline"]
LEG = BP["earthsearch-legacy"]
SIG = S["mismatch_signatures"]


def pipe_rows():
    return "\n".join(
        f"| {k} | {v['items']} | {v['determinable']} | {v['mismatch']} | {v['mismatch_pct']:.2f}\\% | {v['items_with_mismatch']}/{v['items']} |"
        for k, v in BP.items())


def sig_rows():
    return "\n".join(
        f"| {s['pipeline']} | {s['asset']} | {s['declared_shape']} | {s['actual_shape']} | {s['count']} |"
        for s in SIG) or "| - | - | - | - | 0 |"


results = f"""# P092 GridWitness — results summary

Snapshot fetched 2026-12-25. All numbers from `results/summary.json`
(single source; regenerate with `scripts/analyze.py`).

- Pilot: {S['pilot']['determinable']}/48 determinable, {S['pilot']['mismatch']} mismatch.
- Main sample: {P['items']} items, {P['determinable']} determinable assets,
  {P['mismatch']} mismatches = {P['mismatch_pct']:.2f}% pooled
  (item-clustered descriptive SE {P['cluster_se_pp']} pp);
  fetch errors {P['fetch_error']}, Manski bounds {S['manski_fetch_error_pct'][0]:.2f}--{S['manski_fetch_error_pct'][1]:.2f}%.
- Legacy Earth Search pipeline: {LEG['mismatch']}/{LEG['determinable']} = {LEG['mismatch_pct']:.2f}%,
  {LEG['items_with_mismatch']}/{LEG['items']} items affected.
- Other pipelines mismatch counts: """ + ", ".join(
    f"{k} {v['mismatch']}/{v['determinable']}" for k, v in BP.items() if k != "earthsearch-legacy") + f""".
- Mismatch signatures: {len(SIG)} distinct (pipeline, asset, declared, actual).
- Second-parser audit: {AUDIT['agree']}/{AUDIT['n']} agree (seed 9203).
- Header bytes read: {S['bytes_read_total']}.

## By pipeline
| pipeline | items | determinable | mismatch | mismatch % | items affected |
|---|---|---|---|---|---|
{pipe_rows().replace(chr(92)+'%','%')}

## Mismatch signatures
| pipeline | asset | declared [rows, cols] | actual [rows, cols] | count |
|---|---|---|---|---|
{sig_rows()}

## Scope
Four Sentinel-2 L2A pipelines, two catalogs. No global STAC rate.
Legacy collection is superseded upstream by sentinel-2-c1-l2a.
"""
open(os.path.join(ROOT, "RESULTS_SUMMARY.md"), "w").write(results)

readme = f"""# GridWitness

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
Across four Sentinel-2 L2A pipelines ({P['items']} items,
{P['determinable']} determinable assets), {P['mismatch']} assets
({P['mismatch_pct']:.2f}% pooled) declare a grid their file does not have.
All mismatches are in Earth Search's legacy `sentinel-2-l2a`
({LEG['mismatch']}/{LEG['determinable']} = {LEG['mismatch_pct']:.2f}%, every sampled item):
its `aot` asset declares 5490x5490/20 m but the file is 1830x1830/60 m,
and `wvp` declares 5490x5490/20 m but the file is 10980x10980/10 m.
The successor collections (`sentinel-2-c1-l2a`, `sentinel-2-pre-c1-l2a`)
and Planetary Computer show zero mismatches in sample. The legacy
collection is superseded upstream; this is a template defect replicated
per item, not {P['mismatch']} independent defects. See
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
"""
open(os.path.join(ROOT, "README.md"), "w").write(readme)

tex = r"""\documentclass[11pt]{article}
\usepackage[margin=2.4cm]{geometry}
\usepackage{booktabs}
\usepackage{graphicx}
\usepackage[hidelinks]{hyperref}
\emergencystretch=2em
\title{GridWitness: a legacy Sentinel-2 STAC pipeline declares grids its files do not have}
\author{GridWitness project}
\date{25 December 2026}
\begin{document}
\maketitle
\begin{abstract}
STAC clients are invited to trust asset-level \texttt{proj:shape} and
\texttt{proj:transform} declarations instead of opening imagery files.
We witness those declarations against GeoTIFF headers, Range-reading
16~KiB per asset, across four Sentinel-2 L2A producer pipelines in two
catalogs (""" + f"{P['items']} items, {P['determinable']} determinable assets" + r""").
""" + f"{P['mismatch']} assets ({P['mismatch_pct']:.2f}\\%)" + r""" declare a grid
their file does not have. Every mismatch sits in one pipeline: Earth
Search's legacy \texttt{sentinel-2-l2a} (""" + f"{LEG['mismatch']}/{LEG['determinable']} = {LEG['mismatch_pct']:.2f}\\%, {LEG['items_with_mismatch']}/{LEG['items']} items" + r"""),
where \texttt{aot} declares $5490\times5490$ at 20~m but the file is
$1830\times1830$ at 60~m, and \texttt{wvp} declares $5490\times5490$ at
20~m but the file is $10980\times10980$ at 10~m. The successor
collections and Planetary Computer show zero mismatches in sample. This
is one two-asset template defect replicated per item in a superseded
collection, not a global STAC rate; we ship the witness as a
stdlib-only CLI so any catalog can check itself.
\end{abstract}

\section{Why declarations need a witness}
The STAC Projection Extension \cite{proj} defines \texttt{proj:shape}
(rows, cols) and \texttt{proj:transform} so clients can build virtual
layers without opening assets. Schema validators and linters such as
stac-check \cite{staccheck} verify field types and link responses, not
agreement with the file. A wrong declaration therefore passes every
gate while silently misplacing resampling and window calculations for
clients that trust it.

\section{Method}
Definitions were frozen before the main sample (SPEC\_FREEZE.md).
Frame: the four Sentinel-2 L2A pipelines that publish asset-level
\texttt{proj:shape} on https GeoTIFF assets --- Earth Search
\texttt{sentinel-2-l2a} (legacy), \texttt{sentinel-2-c1-l2a},
\texttt{sentinel-2-pre-c1-l2a}, and Planetary Computer
\texttt{sentinel-2-l2a}. Other collections checked (Landsat, Copernicus
DEM, NAIP, Sentinel-1 GRD, MODIS) publish no asset-level declaration
and are out of frame, not counted as matches. A 48-asset pilot was
48/48 determinable with one mismatch. Main sample: calendar windows
2020-06, 2023-06, 2026-12 (2022-12 for pre-c1), five seeded items per
window from the first search page, all determinable assets per item.
Mismatch means declared shape, scale, or origin disagrees with the
header beyond tolerance; fetch errors leave the denominator and are
Manski-bounded. Item-level declarations are never classified.

\section{Results}
\begin{table}[h]\small
\centering
\begin{tabular}{lrrrrr}
\toprule
pipeline & items & assets & mismatch & \% & items affected\\
\midrule
""" + "\n".join(
    f"{k} & {v['items']} & {v['determinable']} & {v['mismatch']} & {v['mismatch_pct']:.2f} & {v['items_with_mismatch']}/{v['items']}\\\\" for k, v in BP.items()) + r"""
\bottomrule
\end{tabular}
\caption{Mismatch by pipeline. Pooled """ + f"{P['mismatch']}/{P['determinable']} = {P['mismatch_pct']:.2f}\\%" + r""",
item-clustered descriptive SE """ + f"{P['cluster_se_pp']}" + r""" pp; fetch-error
Manski bounds """ + f"{S['manski_fetch_error_pct'][0]:.2f}--{S['manski_fetch_error_pct'][1]:.2f}\\%" + r""".}
\end{table}

\begin{figure}[h]
\centering
\includegraphics[width=0.82\textwidth]{../figures/fig1_by_pipeline.pdf}
\caption{Mismatch share by pipeline; only the legacy pipeline is nonzero.}
\end{figure}

The mismatch decomposes completely: """ + f"{len(SIG)}" + r""" distinct
signatures, both in the legacy pipeline, present in every sampled
legacy item and every sampled window (2020, 2023, 2026), i.e.\ a
template defect replicated per item. A second, independent header
parser re-read a seeded sample and agreed on
""" + f"{AUDIT['agree']}/{AUDIT['n']}" + r""" records. Planetary Computer
resamples AOT/WVP to the declared 10~m grid, and Earth Search's
Collection-1 pipelines store them at the declared 20~m; only the legacy
pipeline's files sit on different grids from its declarations
(60~m and 10~m respectively, the native Sen2Cor auxiliary grids).

\section{Decomposition}
\begin{table}[h]\small
\centering
\begin{tabular}{llllr}
\toprule
pipeline & asset & declared & actual & count\\
\midrule
""" + "\n".join(f"{s['pipeline']} & {s['asset']} & {s['declared_shape']} & {s['actual_shape']} & {s['count']}\\\\" for s in SIG) + r"""
\bottomrule
\end{tabular}
\caption{All mismatch signatures. Two signatures explain every mismatch.}
\end{table}

By calendar window, the legacy pipeline mismatches in 2020-06, 2023-06
and 2026-12 alike (two assets in each of five items per window), while
the Collection-1 and Planetary Computer pipelines match in all three
windows and pre-c1 matches in 2022-12. The defect is therefore neither
recent nor transient within the sampled archive; it is a property of
how that pipeline stamps auxiliary-layer declarations. Conversely, the
zero counts elsewhere are sample zeros (275, 245 and 90 assets), not
proof of perfection: a Wilson upper bound on a zero of 275 is about
1.4\%, and rarer or asset-specific defects could hide below that.

What would a trusting client compute? For \texttt{aot} it would plan a
20~m window over a 60~m raster, overestimating pixel count ninefold;
for \texttt{wvp} it would plan 20~m over a 10~m raster, underestimating
fourfold. Origin and extent still agree, so footprint-level checks do
not catch this; only the grid does. That asymmetry is why the witness
compares shape, scale and origin together rather than bbox alone.

\section{The witness tool}
\texttt{grid-witness} takes a STAC item (file or https URL), selects
assets carrying an asset-level \texttt{proj:shape} on an https GeoTIFF
href, Range-reads the first 16~KiB of each, and parses the first IFD
(classic TIFF and BigTIFF, either byte order; ModelPixelScale,
ModelTiepoint and ModelTransformation tags). Classification is a pure
function: shape disagreement, or scale/origin disagreement beyond
tolerance, is a mismatch; rotated declarations are indeterminate
unless shape already disagrees; parse and network failures fail closed
as fetch errors, never as matches. Exit code 1 signals at least one
mismatch, 0 all-match, 2 nothing determinable, so the tool drops into
catalog CI as a gate. Planetary Computer assets are signed through its
public SAS endpoint with per-container token caching. The measurement
scripts reuse the same core classifier as the CLI, so the paper's
numbers and the shipped tool cannot drift apart; unit tests cover
byte orders, BigTIFF, truncated headers, and each classification branch.

\section{Related work}
Generators such as rio-stac stamp declarations from the file they open,
so their output is correct by construction; the defect class here
arises when declarations are templated per collection rather than read
per asset, as auxiliary layers with non-standard grids invite.
Validators check schema and link liveness. Consumers such as GDAL's
STAC support and virtual-layer builders are precisely the trusting
party. To our knowledge (targeted search, 2026-12-25) no published
measurement witnesses declaration against header across producer
pipelines; we claim that increment only, scoped to Sentinel-2 L2A.

\section{Limitations}
One sensor/product family and four pipelines; no global STAC rate is
claimed. Within-window sampling uses the first search page
(convenience frame), so rates are sample descriptions, not population
estimates. The legacy collection is superseded upstream by
\texttt{sentinel-2-c1-l2a}; the practical advice is to prefer the
successor and to witness declarations before trusting them. We do not
claim imagery is unusable or that any specific client fails.

\section{Conclusion}
Declaration-versus-file witnessing is cheap (16~KiB per asset) and
catches a defect class schema validation cannot. GridWitness ships as
a stdlib-only CLI (exit 1 on mismatch) with the frozen definitions,
records, and analysis needed to reproduce every number here.

\begin{thebibliography}{9}
\bibitem{proj} STAC Projection Extension specification.
\url{https://github.com/stac-extensions/projection} (read 2026-12-25).
\bibitem{staccheck} stac-check: STAC linting and validation tool.
\url{https://pypi.org/project/stac_check/} (read 2026-12-25).
\bibitem{earthsearch} Element 84 Earth Search STAC API.
\url{https://earth-search.aws.element84.com/v1} (read 2026-12-25).
\bibitem{pc} Microsoft Planetary Computer STAC API.
\url{https://planetarycomputer.microsoft.com/api/stac/v1} (read 2026-12-25).
\end{thebibliography}
\end{document}
"""
os.makedirs(os.path.join(ROOT, "paper"), exist_ok=True)
open(os.path.join(ROOT, "paper/paper.tex"), "w").write(tex)
print("docs built")
