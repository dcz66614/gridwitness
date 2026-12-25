"""Verify summary.json recomputes from records and docs carry its numbers."""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
S = json.load(open(os.path.join(ROOT, "results/summary.json")))
records = [json.loads(l) for l in open(os.path.join(ROOT, "data/records.jsonl"))]
det = [r for r in records if r["class"] in ("match", "mismatch", "indeterminate")]
mis = [r for r in det if r["class"] == "mismatch"]
assert len(det) == S["pooled"]["determinable"], "determinable mismatch"
assert len(mis) == S["pooled"]["mismatch"], "mismatch count mismatch"
assert abs(round(100 * len(mis) / len(det), 2) - S["pooled"]["mismatch_pct"]) < 0.005
for name in ("RESULTS_SUMMARY.md", "README.md", "paper/paper.tex"):
    text = open(os.path.join(ROOT, name)).read()
    assert f"{S['pooled']['mismatch_pct']:.2f}" in text, f"headline missing in {name}"
    assert str(S["pooled"]["determinable"]) in text, f"denominator missing in {name}"
tex = open(os.path.join(ROOT, "paper/paper.tex")).read()
assert not re.search(r"(?<!\\)%(?![0-9])", tex.replace("\\%", "")), "unescaped % in tex"
audit = json.load(open(os.path.join(ROOT, "data/audit.json")))
assert audit["agree"] == audit["n"], "audit disagreement"
r = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q"], cwd=ROOT,
                   capture_output=True, text=True)
assert r.returncode == 0, r.stdout + r.stderr
print("verify_all PASS", r.stdout.strip().splitlines()[-1])
