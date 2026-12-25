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
