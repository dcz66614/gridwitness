# Unit test report

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /usr/bin/python3
cachedir: .pytest_cache
rootdir: /home/hatch/workspace/p092-establishment
configfile: pyproject.toml
collecting ... collected 12 items

tests/test_core.py::test_parse_classic PASSED                            [  8%]
tests/test_core.py::test_parse_big_endian PASSED                         [ 16%]
tests/test_core.py::test_parse_bigtiff PASSED                            [ 25%]
tests/test_core.py::test_parse_rejects_garbage PASSED                    [ 33%]
tests/test_core.py::test_parse_truncated_value_fails_closed PASSED       [ 41%]
tests/test_core.py::test_classify_match PASSED                           [ 50%]
tests/test_core.py::test_classify_shape_mismatch_aot_like PASSED         [ 58%]
tests/test_core.py::test_classify_scale_only_mismatch PASSED             [ 66%]
tests/test_core.py::test_classify_origin_mismatch PASSED                 [ 75%]
tests/test_core.py::test_classify_rotated_indeterminate PASSED           [ 83%]
tests/test_core.py::test_classify_no_shape_indeterminate PASSED          [ 91%]
tests/test_core.py::test_cli_check_item_skips_and_errors PASSED          [100%]

============================== 12 passed in 0.07s ==============================
```

## tests/test_core.py (verbatim)

```python
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from grid_witness.cli import check_item  # noqa: E402
from grid_witness.core import TiffError, classify, parse_tiff_header  # noqa: E402


def make_tiff(width=5490, height=5490, scale=(20.0, 20.0), origin=(499980.0, 900040.0),
              endian="<", big=False):
    bo = b"II" if endian == "<" else b"MM"
    entries = [(256, 4, 1, width), (257, 4, 1, height)]
    if big:
        header = bo + struct.pack(endian + "HHHQ", 43, 8, 0, 16)
        n = len(entries) + 2
        ifd_size = 8 + n * 20 + 8
        scale_off = 16 + ifd_size
        tie_off = scale_off + 24
        entries += [(33550, 12, 3, scale_off), (33922, 12, 6, tie_off)]
        out = bytearray(header)
        out += struct.pack(endian + "Q", n)
        for tag, typ, cnt, val in sorted(entries):
            out += struct.pack(endian + "HHQ", tag, typ, cnt)
            out += struct.pack(endian + "Q", val) if typ == 12 else struct.pack(endian + "I", val) + b"\0" * 4
        out += struct.pack(endian + "Q", 0)
        out += struct.pack(endian + "ddd", scale[0], scale[1], 0.0)
        out += struct.pack(endian + "dddddd", 0, 0, 0, origin[0], origin[1], 0)
        return bytes(out)
    n = len(entries) + 2
    ifd_size = 2 + n * 12 + 4
    scale_off = 8 + ifd_size
    tie_off = scale_off + 24
    entries += [(33550, 12, 3, scale_off), (33922, 12, 6, tie_off)]
    out = bytearray(bo + struct.pack(endian + "HI", 42, 8))
    out += struct.pack(endian + "H", n)
    for tag, typ, cnt, val in sorted(entries):
        out += struct.pack(endian + "HHII", tag, typ, cnt, val)
    out += struct.pack(endian + "I", 0)
    out += struct.pack(endian + "ddd", scale[0], scale[1], 0.0)
    out += struct.pack(endian + "dddddd", 0, 0, 0, origin[0], origin[1], 0)
    return bytes(out)


def test_parse_classic():
    h = parse_tiff_header(make_tiff())
    assert (h["width"], h["height"]) == (5490, 5490)
    assert h["scale"] == (20.0, 20.0)
    assert h["origin"] == (499980.0, 900040.0)


def test_parse_big_endian():
    h = parse_tiff_header(make_tiff(endian=">"))
    assert h["width"] == 5490 and h["scale"] == (20.0, 20.0)


def test_parse_bigtiff():
    h = parse_tiff_header(make_tiff(big=True))
    assert h["height"] == 5490 and h["origin"] == (499980.0, 900040.0)


def test_parse_rejects_garbage():
    for bad in (b"", b"not a tiff at all", b"II*\x00\xff\xff\xff\xff"):
        try:
            parse_tiff_header(bad)
            raise AssertionError("should have raised")
        except TiffError:
            pass


def test_parse_truncated_value_fails_closed():
    data = make_tiff()[:40]  # scale/tiepoint values beyond window
    try:
        parse_tiff_header(data)
        raise AssertionError("should have raised")
    except TiffError:
        pass


def test_classify_match():
    actual = parse_tiff_header(make_tiff())
    cls, reasons = classify([5490, 5490], [20, 0, 499980, 0, -20, 900040], actual)
    assert cls == "match" and reasons == []


def test_classify_shape_mismatch_aot_like():
    actual = parse_tiff_header(make_tiff(width=1830, height=1830, scale=(60.0, 60.0)))
    cls, reasons = classify([5490, 5490], [20, 0, 499980, 0, -20, 900040], actual)
    assert cls == "mismatch" and len(reasons) == 2


def test_classify_scale_only_mismatch():
    actual = parse_tiff_header(make_tiff(scale=(10.0, 10.0)))
    cls, _ = classify([5490, 5490], [20, 0, 499980, 0, -20, 900040], actual)
    assert cls == "mismatch"


def test_classify_origin_mismatch():
    actual = parse_tiff_header(make_tiff(origin=(500000.0, 900040.0)))
    cls, _ = classify([5490, 5490], [20, 0, 499980, 0, -20, 900040], actual)
    assert cls == "mismatch"


def test_classify_rotated_indeterminate():
    actual = parse_tiff_header(make_tiff())
    cls, _ = classify([5490, 5490], [20, 1, 499980, 1, -20, 900040], actual)
    assert cls == "indeterminate"


def test_classify_no_shape_indeterminate():
    actual = parse_tiff_header(make_tiff())
    assert classify(None, None, actual)[0] == "indeterminate"


def test_cli_check_item_skips_and_errors():
    item = {"id": "x", "assets": {
        "aot": {"href": "https://example.com/aot.tif", "proj:shape": [5490, 5490],
                "proj:transform": [20, 0, 499980, 0, -20, 900040]},
        "meta": {"href": "https://example.com/meta.xml"},
        "jp2": {"href": "s3://bucket/a.jp2", "proj:shape": [1, 1]},
        "broken": {"href": "https://example.com/broken.tif", "proj:shape": [1, 1]},
    }}

    def fetcher(href, sign=None):
        if "broken" in href:
            raise OSError("boom")
        return make_tiff(width=1830, height=1830, scale=(60.0, 60.0))

    rows = {r["asset"]: r["class"] for r in check_item(item, header_fetcher=fetcher)}
    assert rows == {"aot": "mismatch", "meta": "skipped_no_declaration",
                    "jp2": "skipped_not_https_tiff", "broken": "fetch_error"}
```

## scripts/verify_all.py (verbatim)

```python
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
```

## src/grid_witness/fetch.py (verbatim)

```python
"""Network helpers: STAC search + HTTP Range header reads. Stdlib only.

Header reads reuse one HTTPS connection per host per thread (keep-alive);
a fresh TLS handshake per 16 KB header dominates otherwise. Any connection
error drops the cached connection and propagates (fail closed).
"""
import http.client
import os
import json
import threading
import urllib.parse
import urllib.request

UA = "grid-witness/0.1 (STAC grid declaration audit; range header reads only)"
HEADER_BYTES = 16384
_local = threading.local()


def _open(req, timeout=30):
    return urllib.request.urlopen(req, timeout=timeout)


def search(api, collection, datetime_range, limit=100):
    body = json.dumps({"collections": [collection], "limit": limit,
                       "datetime": datetime_range}).encode()
    req = urllib.request.Request(api.rstrip("/") + "/search", data=body,
                                 headers={"Content-Type": "application/json", "User-Agent": UA})
    with _open(req) as resp:
        return json.load(resp)


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with _open(req) as resp:
        return json.load(resp)


_SIGN_CACHE = {}
_SIGN_LOCK = threading.Lock()


def sign_planetary_computer(href):
    # SAS tokens are container-scoped; cache the query string per container.
    parts = urllib.parse.urlsplit(href)
    container = "/".join(parts.path.split("/")[:2])
    key = (parts.netloc, container)
    with _SIGN_LOCK:
        if key not in _SIGN_CACHE:
            url = "https://planetarycomputer.microsoft.com/api/sas/v1/sign?href=" + \
                urllib.parse.quote(href, safe="")
            signed = get_json(url)["href"]
            _SIGN_CACHE[key] = urllib.parse.urlsplit(signed).query
        query = _SIGN_CACHE[key]
    return href + "?" + query


def _connection(host):
    conns = getattr(_local, "conns", None)
    if conns is None:
        conns = _local.conns = {}
    if host not in conns:
        proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
        if proxy:
            pp = urllib.parse.urlsplit(proxy)
            conn = http.client.HTTPSConnection(pp.hostname, pp.port or 3128, timeout=30)
            headers = {}
            if pp.username:
                import base64
                cred = urllib.parse.unquote(pp.username) + ":" + urllib.parse.unquote(pp.password or "")
                headers["Proxy-Authorization"] = "Basic " + base64.b64encode(cred.encode()).decode()
            conn.set_tunnel(host, 443, headers=headers)
            conns[host] = conn
        else:
            conns[host] = http.client.HTTPSConnection(host, timeout=30)
    return conns[host]


def fetch_header(href, sign=None):
    """Range-read the first HEADER_BYTES of an https URL. Raises on error."""
    if sign == "planetary-computer":
        href = sign_planetary_computer(href)
    try:
        return _fetch_header_once(href, sign)
    except (http.client.RemoteDisconnected, ConnectionResetError):
        return _fetch_header_once(href, sign)  # one retry, fresh connection


def _fetch_header_once(href, sign=None):
    parts = urllib.parse.urlsplit(href)
    if parts.scheme != "https":
        raise ValueError(f"unsupported scheme {parts.scheme}")
    path = parts.path + ("?" + parts.query if parts.query else "")
    conn = _connection(parts.netloc)
    try:
        conn.request("GET", path, headers={
            "Range": f"bytes=0-{HEADER_BYTES - 1}", "User-Agent": UA})
        resp = conn.getresponse()
        data = resp.read(HEADER_BYTES)
        if resp.status not in (200, 206):
            raise OSError(f"HTTP {resp.status} for {parts.netloc}{parts.path}")
        if resp.will_close:
            conn.close()
            _local.conns.pop(parts.netloc, None)
        return data
    except Exception:
        try:
            conn.close()
        finally:
            if hasattr(_local, "conns"):
                _local.conns.pop(parts.netloc, None)
        raise
```
