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
