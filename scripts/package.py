"""Build release zip + UNIT_TEST_REPORT.md (test/verify source embedded)."""
import hashlib
import os
import subprocess
import sys
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
INCLUDE = ["README.md", "LICENSE", "pyproject.toml", "SPEC_FREEZE.md", "NOVELTY_REVIEW.md",
           "RESULTS_SUMMARY.md", "UNIT_TEST_REPORT.md", "review/FINAL_VERDICT_R1.md",
           "src/grid_witness/__init__.py", "src/grid_witness/__main__.py",
           "src/grid_witness/core.py", "src/grid_witness/fetch.py", "src/grid_witness/cli.py",
           "tests/test_core.py",
           "scripts/census.py", "scripts/analyze.py", "scripts/audit.py",
           "scripts/build_docs.py", "scripts/make_figure.py", "scripts/verify_all.py",
           "scripts/package.py",
           "data/records.jsonl", "data/records_meta.json", "data/pilot_records.jsonl",
           "data/pilot_records_meta.json", "data/audit.json",
           "results/summary.json", "figures/fig1_by_pipeline.pdf",
           "figures/fig1_by_pipeline.png", "paper/paper.tex", "paper/paper.pdf"]


def unit_report():
    r = subprocess.run([sys.executable, "-m", "pytest", "tests", "-v"], cwd=ROOT,
                       capture_output=True, text=True)
    parts = ["# Unit test report\n\n```\n" + r.stdout + "```\n"]
    for path in ("tests/test_core.py", "scripts/verify_all.py", "src/grid_witness/fetch.py"):
        parts.append(f"\n## {path} (verbatim)\n\n```python\n"
                     + open(os.path.join(ROOT, path)).read() + "```\n")
    open(os.path.join(ROOT, "UNIT_TEST_REPORT.md"), "w").write("".join(parts))
    assert r.returncode == 0, r.stdout


def main():
    unit_report()
    out = os.path.join(ROOT, "release/P092_RELEASE.zip")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in INCLUDE:
            z.write(os.path.join(ROOT, rel), rel)
    data = open(out, "rb").read()
    info = f"entries={len(INCLUDE)} bytes={len(data)} sha256={hashlib.sha256(data).hexdigest()}\n"
    open(os.path.join(ROOT, "release/RELEASE_INFO.txt"), "w").write(info)
    print(info)


if __name__ == "__main__":
    main()
