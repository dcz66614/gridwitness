"""GridWitness core: TIFF header parsing and STAC grid-declaration classification.

Pure functions, no I/O. The headline class is `mismatch`: an asset-level
proj:shape / proj:transform declaration that disagrees with the GeoTIFF
header (ImageWidth/ImageLength, ModelPixelScale or ModelTransformation,
ModelTiepoint origin). Item-level declarations are never classified here;
callers must only pass asset-level declarations.
"""
import struct

TYPE_SIZES = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 6: 1, 7: 1, 8: 2, 9: 4, 10: 8, 11: 4, 12: 8, 16: 8, 17: 8, 18: 8}
TYPE_FMT = {1: "B", 3: "H", 4: "I", 6: "b", 8: "h", 9: "i", 11: "f", 12: "d", 16: "Q", 17: "q"}


class TiffError(ValueError):
    pass


def _values(data, endian, typ, count, raw, offset):
    size = TYPE_SIZES.get(typ)
    if size is None:
        raise TiffError(f"unknown TIFF type {typ}")
    total = size * count
    if total <= len(raw):
        buf = raw[:total]
    else:
        if offset + total > len(data):
            raise TiffError("tag value beyond fetched header window")
        buf = data[offset:offset + total]
    if typ == 5 or typ == 10:  # rational / srational
        fmt = endian + ("II" if typ == 5 else "ii") * count
        nums = struct.unpack(fmt, buf)
        return [nums[i] / nums[i + 1] if nums[i + 1] else float("inf") for i in range(0, len(nums), 2)]
    if typ in (2, 7):
        return buf
    fmt = endian + TYPE_FMT[typ] * count
    return list(struct.unpack(fmt, buf))


def parse_tiff_header(data):
    """Parse first IFD of a classic TIFF or BigTIFF header window.

    Returns dict(width, height, scale=(sx, sy) or None, origin=(x, y) or None,
    transform=6-tuple or None). Raises TiffError on any malformed/truncated
    input (fail closed: callers record fetch/parse failure, never a match).
    """
    if len(data) < 8:
        raise TiffError("header too short")
    if data[:2] == b"II":
        endian = "<"
    elif data[:2] == b"MM":
        endian = ">"
    else:
        raise TiffError("not a TIFF byte-order mark")
    magic = struct.unpack(endian + "H", data[2:4])[0]
    tags = {}
    if magic == 42:
        ifd_off = struct.unpack(endian + "I", data[4:8])[0]
        if ifd_off + 2 > len(data):
            raise TiffError("IFD offset beyond header window")
        n = struct.unpack(endian + "H", data[ifd_off:ifd_off + 2])[0]
        if n > 512:
            raise TiffError("implausible IFD entry count")
        for i in range(n):
            start = ifd_off + 2 + i * 12
            if start + 12 > len(data):
                raise TiffError("IFD entry truncated")
            tag, typ, count = struct.unpack(endian + "HHI", data[start:start + 8])
            raw = data[start + 8:start + 12]
            offset = struct.unpack(endian + "I", raw)[0]
            tags[tag] = _values(data, endian, typ, count, raw, offset)
    elif magic == 43:  # BigTIFF
        if len(data) < 16:
            raise TiffError("BigTIFF header too short")
        offset_size, zero = struct.unpack(endian + "HH", data[4:8])
        if offset_size != 8 or zero != 0:
            raise TiffError("bad BigTIFF offset size")
        ifd_off = struct.unpack(endian + "Q", data[8:16])[0]
        if ifd_off + 8 > len(data):
            raise TiffError("BigTIFF IFD beyond header window")
        n = struct.unpack(endian + "Q", data[ifd_off:ifd_off + 8])[0]
        if n > 512:
            raise TiffError("implausible BigTIFF entry count")
        for i in range(n):
            start = ifd_off + 8 + i * 20
            if start + 20 > len(data):
                raise TiffError("BigTIFF entry truncated")
            tag, typ, count = struct.unpack(endian + "HHQ", data[start:start + 12])
            raw = data[start + 12:start + 20]
            offset = struct.unpack(endian + "Q", raw)[0]
            tags[tag] = _values(data, endian, typ, count, raw, offset)
    else:
        raise TiffError(f"bad TIFF magic {magic}")
    if 256 not in tags or 257 not in tags:
        raise TiffError("missing ImageWidth/ImageLength")
    width, height = int(tags[256][0]), int(tags[257][0])
    if width <= 0 or height <= 0:
        raise TiffError("non-positive dimensions")
    scale = None
    transform = None
    origin = None
    if 34264 in tags and len(tags[34264]) >= 16:  # ModelTransformationTag
        m = tags[34264]
        transform = (m[0], m[1], m[3], m[4], m[5], m[7])
        scale = (abs(m[0]), abs(m[5]))
        origin = (m[3], m[7])
    if 33550 in tags and len(tags[33550]) >= 2:  # ModelPixelScaleTag
        scale = (abs(tags[33550][0]), abs(tags[33550][1]))
    if 33922 in tags and len(tags[33922]) >= 6:  # ModelTiepointTag
        t = tags[33922]
        if scale is not None:
            origin = (t[3] - t[0] * (transform[0] if transform else scale[0]),
                      t[4] - t[1] * (transform[4] if transform else -scale[1]))
    return {"width": width, "height": height, "scale": scale, "origin": origin, "transform": transform}


def _close(a, b, rel=1e-6, abs_tol=1e-6):
    return abs(a - b) <= max(abs_tol, rel * max(abs(a), abs(b)))


def classify(declared_shape, declared_transform, actual):
    """Classify one asset-level declaration against a parsed header.

    declared_shape is proj:shape [rows, cols]; declared_transform is
    proj:transform [a, b, c, d, e, f] (a 9-element form is truncated).
    Returns (cls, reasons) with cls in {match, mismatch, indeterminate}.
    Shape disagreement alone is a mismatch; scale/origin are checked when
    both sides carry them. Rotated declarations (b or d nonzero) are
    indeterminate unless shape already disagrees, because ModelPixelScale
    cannot express rotation.
    """
    reasons = []
    if not declared_shape or len(declared_shape) != 2:
        return "indeterminate", ["no declared shape"]
    rows, cols = declared_shape
    if int(rows) != actual["height"] or int(cols) != actual["width"]:
        reasons.append(f"shape declared [{rows}, {cols}] vs actual [{actual['height']}, {actual['width']}]")
    if declared_transform and len(declared_transform) >= 6:
        a, b, c, d, e, f = [float(x) for x in declared_transform[:6]]
        if b != 0 or d != 0:
            if reasons:
                return "mismatch", reasons
            return "indeterminate", ["rotated declared transform"]
        if actual["scale"] is not None:
            if not _close(abs(a), actual["scale"][0]) or not _close(abs(e), actual["scale"][1]):
                reasons.append(f"scale declared ({abs(a)}, {abs(e)}) vs actual {actual['scale']}")
        if actual["origin"] is not None:
            if not _close(c, actual["origin"][0], abs_tol=1e-3) or not _close(f, actual["origin"][1], abs_tol=1e-3):
                reasons.append(f"origin declared ({c}, {f}) vs actual {actual['origin']}")
    if reasons:
        return "mismatch", reasons
    return "match", []
