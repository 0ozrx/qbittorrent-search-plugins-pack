"""Shared self-healing network, anti-bot, mirror-failover, and normalization core for qBittorrent nova3."""

import base64
import contextlib
import datetime
import gzip
import hashlib
import html
import io
import json
import os
import random
import re
import socket
import ssl
import struct
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Iterator, Mapping, Optional, Sequence

try:
    import msvcrt
except ImportError:
    msvcrt = None  # type: ignore[assignment]

try:
    from curl_cffi import requests as _cffi_requests
except ImportError:
    _cffi_requests = None  # type: ignore[assignment]

from novaprinter import prettyPrinter

_BASE_DIR = os.path.dirname(os.path.realpath(__file__))
_ENGINES_DIR = os.path.join(_BASE_DIR, "engines")
_COOKIE_FILE = os.path.join(_BASE_DIR, "cf_cookies.json")
_MIRROR_FILE = os.path.join(_BASE_DIR, "mirror_state.json")
_MAGNET_CACHE_FILE = os.path.join(_BASE_DIR, "magnet_meta_cache.json")
_LOCK_DIR = os.path.join(_BASE_DIR, ".cf_locks")
_BYPARR_URL = "http://127.0.0.1:8191/v1"
_CACHE_TTL_SECONDS = 2700  # 45 minutes
_MAGNET_CACHE_LIMIT = 5000

_CF_MARKERS = (
    "Just a moment",
    "cf-turnstile",
    "cf-browser-verification",
    "Enable JavaScript and cookies to continue",
    "Attention Required! | Cloudflare",
)
_PRE_JSON_RE = re.compile(r"<pre[^>]*>\s*([{\[].*?[}\]])\s*</pre>", re.S | re.I)

# Top 25 live-verified UDP trackers ordered by measured response speed & swarm coverage
DEFAULT_TRACKERS: tuple[str, ...] = (
    "udp://tracker.opentrackr.org:1337/announce",
    "udp://open.stealth.si:80/announce",
    "udp://tracker.qu.ax:6969/announce",
    "udp://tracker.torrent.eu.org:451/announce",
    "udp://tracker.t-rb.org:6969/announce",
    "udp://tracker.edkj.club:6969/announce",
    "udp://tracker.ixuexi.click:6969/announce",
    "udp://tracker-udp.gbitt.info:80/announce",
    "udp://retracker01-msk-virt.corbina.net:80/announce",
    "udp://tracker.skynetcloud.site:6969/announce",
    "udp://tracker.flatuslifir.is:6969/announce",
    "udp://tracker.tryhackx.org:6969/announce",
    "udp://tracker.filemail.com:6969/announce",
    "udp://tracker.ducks.party:1984/announce",
    "udp://tracker.torrents.observer:80/announce",
    "udp://tracker.nyaa.vc:6969/announce",
    "udp://tracker.fnix.net:6969/announce",
    "udp://tracker.peerfect.org:6969/announce",
    "udp://tracker.opentrackr.com:6969/announce",
    "udp://mail.segso.net:6969/announce",
    "udp://tracker.ilibr.org:6969/announce",
    "udp://bittorrent-tracker.e-n-c-r-y-p-t.net:1337/announce",
    "udp://seedpeer.net:6969/announce",
    "udp://evan.im:6969/announce",
    "udp://tracker.bittor.pw:1337/announce",
)

# Fastest BEP-15 UDP scrape trackers empirically returning live peer/seed counts
SCRAPE_TRACKERS: tuple[tuple[str, int], ...] = (
    ("tracker.opentrackr.org", 1337),
    ("open.stealth.si", 80),
    ("tracker.qu.ax", 6969),
    ("tracker.t-rb.org", 6969),
    ("tracker.ixuexi.click", 6969),
    ("tracker-udp.gbitt.info", 80),
)


def _default_user_agent() -> str:
    base_date = datetime.date(2024, 4, 16)
    months = (datetime.date.today() - base_date).days // 30
    ver = 125 + months
    return f"Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:{ver}.0) Gecko/20100101 Firefox/{ver}.0"


_DEFAULT_HEADERS: dict[str, str] = {"User-Agent": _default_user_agent()}


def _decode_bytes(raw: bytes, content_type: str = "", encoding: Optional[str] = None) -> str:
    if raw[:2] == b"\x1f\x8b":
        with io.BytesIO(raw) as stream, gzip.GzipFile(fileobj=stream) as gz:
            raw = gz.read()
    charset = encoding or "utf-8"
    if not encoding and "charset=" in content_type:
        parsed = content_type.split("charset=", 1)[1].split(";", 1)[0].strip().strip("\"'")
        if parsed:
            charset = parsed
    try:
        return raw.decode(charset, "replace")
    except LookupError:
        return raw.decode("utf-8", "replace")


def _unwrap_firefox_json(body: str) -> str:
    if "<pre" in body.lower() and body.lstrip().startswith("<"):
        m = _PRE_JSON_RE.search(body)
        if m:
            return html.unescape(m.group(1))
    return body


def _looks_like_cf_challenge(status: int, text: str) -> bool:
    if status in (403, 503):
        return True
    # Content pages >= 35 KB with HTTP 200 are never Cloudflare interstitials (may embed comment turnstiles)
    if status == 200 and len(text) > 35000:
        return False
    return any(m in text for m in _CF_MARKERS)


@contextlib.contextmanager
def _file_lock(key: str) -> Iterator[None]:
    os.makedirs(_LOCK_DIR, exist_ok=True)
    safe = re.sub(r"[^a-zA-Z0-9._-]", "_", key)[:64]
    lock_path = os.path.join(_LOCK_DIR, f"{safe}.lock")
    fh = open(lock_path, "a+", encoding="utf-8")
    try:
        if msvcrt is not None:
            for _ in range(180):
                try:
                    msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    time.sleep(0.25)
        yield
    finally:
        if msvcrt is not None:
            with contextlib.suppress(OSError):
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
        fh.close()


def _read_json_store(path: str) -> dict[str, Any]:
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
            return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_json_store(path: str, lock_name: str, updater: Any) -> None:
    with _file_lock(lock_name):
        data = _read_json_store(path)
        updater(data)
        tmp = f"{path}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
        os.replace(tmp, path)


def _get_cached_cf(host: str) -> Optional[dict[str, Any]]:
    with _file_lock("cache_json"):
        entry = _read_json_store(_COOKIE_FILE).get(host)
    if not isinstance(entry, dict):
        return None
    if time.time() - float(entry.get("ts", 0)) > _CACHE_TTL_SECONDS:
        return None
    return entry


def _save_cached_cf(host: str, ua: str, cookie_header: str) -> None:
    def _upd(d: dict[str, Any]) -> None:
        d[host] = {"ua": ua, "cookie": cookie_header, "ts": time.time()}

    _write_json_store(_COOKIE_FILE, "cache_json", _upd)


def _clear_cached_cf(host: str) -> None:
    def _upd(d: dict[str, Any]) -> None:
        d.pop(host, None)

    _write_json_store(_COOKIE_FILE, "cache_json", _upd)


def _merge_cookie_headers(base_cookie: str, override_cookie: str) -> str:
    jar: dict[str, str] = {}
    for chunk in (base_cookie, override_cookie):
        for part in chunk.split(";"):
            if "=" in part:
                k, v = part.strip().split("=", 1)
                if k:
                    jar[k.strip()] = v.strip()
    return "; ".join(f"{k}={v}" for k, v in jar.items())


def _build_headers(custom_headers: Mapping[str, str], cached: Optional[dict[str, Any]]) -> dict[str, str]:
    merged = dict(_DEFAULT_HEADERS)
    for k, v in custom_headers.items():
        if k.lower() != "cookie":
            merged[k] = v
    custom_cookie = next((v for k, v in custom_headers.items() if k.lower() == "cookie"), "")
    has_custom_ua = any(k.lower() == "user-agent" for k in custom_headers)
    if cached:
        if cached.get("ua") and not has_custom_ua:
            merged["User-Agent"] = str(cached["ua"])
        cached_cookie = str(cached.get("cookie") or "")
        if cached_cookie or custom_cookie:
            merged["Cookie"] = _merge_cookie_headers(cached_cookie, custom_cookie)
    elif custom_cookie:
        merged["Cookie"] = custom_cookie
    return merged


def _pick_impersonate(ua: str) -> str:
    return "firefox" if "firefox" in ua.lower() else "chrome"


def _tier12_fetch(
    url: str,
    headers: Mapping[str, str],
    request_data: Optional[Any],
    ssl_context: Any,
    timeout: float,
    encoding: Optional[str],
    method: Optional[str] = None,
) -> tuple[int, str, bytes]:
    """Tier 1+2 fetch: curl_cffi TLS/HTTP2 impersonation when available, else urllib."""
    if _cffi_requests is not None and ssl_context is None:
        ua = headers.get("User-Agent", "")
        imp = _pick_impersonate(ua)
        http_method = (method or ("POST" if request_data is not None else "GET")).upper()
        kwargs: dict[str, Any] = {
            "headers": dict(headers),
            "impersonate": imp,
            "timeout": timeout,
            "allow_redirects": True,
        }
        if request_data is not None:
            kwargs["data"] = request_data
        resp = _cffi_requests.request(http_method, url, **kwargs)
        ctype = resp.headers.get("content-type", "")
        return int(resp.status_code), ctype, bytes(resp.content)

    req = urllib.request.Request(url, request_data, dict(headers), method=method)
    with urllib.request.urlopen(req, context=ssl_context, timeout=timeout) as resp:
        return int(resp.status), resp.getheader("Content-Type", ""), resp.read()


def _solve_with_byparr(url: str, max_timeout_sec: int = 35) -> Optional[dict[str, Any]]:
    payload = json.dumps({"cmd": "request.get", "url": url, "maxTimeout": max_timeout_sec * 1000}).encode("utf-8")
    req = urllib.request.Request(_BYPARR_URL, data=payload, headers={"Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=max_timeout_sec + 30) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
            return data.get("solution") if isinstance(data, dict) else None
    except Exception:
        return None


_SUPPRESS_BYPARR: bool = False


def _fetch_raw(
    url: str,
    custom_headers: Mapping[str, str] = {},
    request_data: Optional[Any] = None,
    ssl_context: Any = None,
    timeout: float = 12.0,
    encoding: Optional[str] = None,
    method: Optional[str] = None,
    allow_byparr: bool = True,
) -> tuple[int, str]:
    host = urllib.parse.urlsplit(url).netloc.lower()
    if not host or host.startswith(("127.0.0.1", "localhost")):
        status, ctype, raw = _tier12_fetch(
            url, _build_headers(custom_headers, None), request_data, ssl_context, timeout, encoding, method
        )
        return status, _decode_bytes(raw, ctype, encoding)

    cached = _get_cached_cf(host)
    headers = _build_headers(custom_headers, cached)

    need_byparr = False
    try:
        status, ctype, raw = _tier12_fetch(url, headers, request_data, ssl_context, timeout, encoding, method)
        text = _decode_bytes(raw, ctype, encoding)
        if not _looks_like_cf_challenge(status, text):
            return status, text
        need_byparr = True
    except urllib.error.HTTPError as exc:
        err_body = ""
        with contextlib.suppress(Exception):
            err_body = _decode_bytes(exc.read(), "", encoding) if exc.fp else ""
        if exc.code in (403, 503) or _looks_like_cf_challenge(exc.code, err_body):
            status = exc.code
            need_byparr = True
        else:
            raise

    if not need_byparr or not allow_byparr or _SUPPRESS_BYPARR:
        return status, ""

    with _file_lock(f"solve_{host}"):
        fresh_cached = _get_cached_cf(host)
        if fresh_cached and fresh_cached != cached:
            with contextlib.suppress(Exception):
                st2, ctype2, raw2 = _tier12_fetch(
                    url, _build_headers(custom_headers, fresh_cached), request_data, ssl_context, timeout, encoding, method
                )
                txt2 = _decode_bytes(raw2, ctype2, encoding)
                if not _looks_like_cf_challenge(st2, txt2):
                    return st2, txt2

        _clear_cached_cf(host)
        sol = _solve_with_byparr(url)
        if not sol:
            return 503, ""

        ua = str(sol.get("userAgent") or _DEFAULT_HEADERS["User-Agent"])
        cookies_list = sol.get("cookies") or []
        cookie_str = "; ".join(
            f"{c['name']}={c['value']}" for c in cookies_list if isinstance(c, dict) and c.get("name")
        )
        if cookie_str:
            _save_cached_cf(host, ua, cookie_str)

        if request_data is not None or encoding:
            retry_headers = _build_headers(custom_headers, {"ua": ua, "cookie": cookie_str})
            with contextlib.suppress(Exception):
                st3, ctype3, raw3 = _tier12_fetch(url, retry_headers, request_data, ssl_context, timeout, encoding, method)
                txt3 = _decode_bytes(raw3, ctype3, encoding)
                if not _looks_like_cf_challenge(st3, txt3):
                    return st3, txt3

        html_resp = sol.get("response")
        sol_status = int(sol.get("status") or 200)
        if isinstance(html_resp, str) and html_resp:
            return sol_status, _unwrap_firefox_json(html_resp)
        return sol_status, ""


def retrieve_url(
    url: str,
    custom_headers: Mapping[str, str] = {},
    request_data: Optional[Any] = None,
    ssl_context: Optional[ssl.SSLContext] = None,
    unescape_html_entities: bool = True,
    timeout: float = 12.0,
    encoding: Optional[str] = None,
    method: Optional[str] = None,
) -> str:
    """Drop-in resilient fetch across Tier 1 (cached cookies), Tier 2 (curl_cffi), Tier 3 (Byparr)."""
    try:
        status, data_str = _fetch_raw(
            url, custom_headers, request_data=request_data, ssl_context=ssl_context, timeout=timeout, encoding=encoding, method=method
        )
    except urllib.error.URLError as err:
        print(f"Connection error: {err.reason}", file=sys.stderr)
        return ""
    except Exception as exc:
        print(f"Connection error: {exc}", file=sys.stderr)
        return ""

    if not data_str or status >= 400:
        return ""
    if unescape_html_entities:
        data_str = html.unescape(data_str)
    return data_str


def fetch_json(
    url: str,
    *,
    custom_headers: Mapping[str, str] = {},
    json_body: Optional[Any] = None,
    timeout: float = 12.0,
) -> Any:
    """Fetch JSON via GET or POST with full 3-tier anti-bot protection."""
    hdrs = dict(custom_headers)
    data = None
    method = "GET"
    if json_body is not None:
        data = json.dumps(json_body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
        hdrs.setdefault("Accept", "application/json")
        method = "POST"
    text = retrieve_url(url, custom_headers=hdrs, request_data=data, unescape_html_entities=False, timeout=timeout, method=method)
    if not text:
        return None
    try:
        return json.loads(text)
    except ValueError:
        return None


def _ordered_mirrors(plugin_id: str, mirrors: Sequence[str]) -> list[str]:
    clean = [m.rstrip("/") for m in mirrors if m]
    with _file_lock("mirror_json"):
        preferred = _read_json_store(_MIRROR_FILE).get(plugin_id)
    if isinstance(preferred, str) and preferred.rstrip("/") in clean:
        pref = preferred.rstrip("/")
        return [pref] + [m for m in clean if m != pref]
    return clean


def _record_good_mirror(plugin_id: str, base_url: str) -> None:
    base = base_url.rstrip("/")

    def _upd(d: dict[str, Any]) -> None:
        d[plugin_id] = base

    _write_json_store(_MIRROR_FILE, "mirror_json", _upd)


def fetch_with_mirrors(
    plugin_id: str,
    mirrors: Sequence[str],
    rel_path: str,
    *,
    custom_headers: Mapping[str, str] = {},
    request_data: Optional[Any] = None,
    unescape_html_entities: bool = False,
    timeout: float = 12.0,
    encoding: Optional[str] = None,
    validator: Any = None,
) -> tuple[str, str]:
    """Try mirrors via fast Tier-1/2 first, falling back to Byparr on at most primary mirror."""
    path = rel_path if rel_path.startswith("/") else f"/{rel_path}"
    ordered = _ordered_mirrors(plugin_id, mirrors)
    cf_candidates: list[str] = []

    for base in ordered:
        full_url = f"{base}{path}"
        try:
            status, body = _fetch_raw(
                full_url,
                custom_headers=custom_headers,
                request_data=request_data,
                timeout=min(timeout, 6.0),
                encoding=encoding,
                allow_byparr=False,
            )
        except Exception:
            continue
        if status in (403, 503):
            cf_candidates.append(base)
            continue
        if status >= 400 or not body:
            continue
        if unescape_html_entities:
            body = html.unescape(body)
        if validator is not None and not validator(body):
            continue
        _record_good_mirror(plugin_id, base)
        return base, body

    if not _SUPPRESS_BYPARR:
        for base in cf_candidates[:2]:
            full_url = f"{base}{path}"
            try:
                status, body = _fetch_raw(
                    full_url,
                    custom_headers=custom_headers,
                    request_data=request_data,
                    timeout=timeout,
                    encoding=encoding,
                    allow_byparr=True,
                )
            except Exception:
                continue
            if status >= 400 or not body:
                continue
            if unescape_html_entities:
                body = html.unescape(body)
            if validator is not None and not validator(body):
                continue
            _record_good_mirror(plugin_id, base)
            return base, body

    return "", ""


def download_file(
    url: str,
    referer: Optional[str] = None,
    ssl_context: Optional[ssl.SSLContext] = None,
    custom_headers: Mapping[str, str] = {},
) -> str:
    """Resilient .torrent download supporting magnet links, cached cookies, custom headers, curl_cffi, and Byparr."""
    if url.lower().startswith("magnet:"):
        return f"{url} {url}"
    host = urllib.parse.urlsplit(url).netloc.lower()
    extra = dict(custom_headers)
    if referer and not any(k.lower() == "referer" for k in extra):
        extra["Referer"] = referer
    cached = _get_cached_cf(host)
    headers = _build_headers(extra, cached)
    try:
        status, _, data = _tier12_fetch(url, headers, None, ssl_context, 15.0, None)
    except Exception:
        # Handle HTTP 302 redirects pointing to magnet: URIs cleanly without libcurl URL error
        if _cffi_requests is not None:
            r0 = _cffi_requests.get(url, headers=headers, impersonate=_pick_impersonate(headers.get("User-Agent", "")), allow_redirects=False, timeout=15.0)
            loc = r0.headers.get("location", "")
            if loc.lower().startswith("magnet:"):
                return f"{loc} {url}"
        raise
    if status in (403, 503):
        root = urllib.parse.urlunsplit((urllib.parse.urlsplit(url).scheme, host, "/", "", ""))
        sol = _solve_with_byparr(root)
        if sol:
            ua = str(sol.get("userAgent") or _DEFAULT_HEADERS["User-Agent"])
            cookie_str = "; ".join(
                f"{c['name']}={c['value']}"
                for c in (sol.get("cookies") or [])
                if isinstance(c, dict) and c.get("name")
            )
            if cookie_str:
                _save_cached_cf(host, ua, cookie_str)
            headers = _build_headers(extra, {"ua": ua, "cookie": cookie_str})
            status, _, data = _tier12_fetch(url, headers, None, ssl_context, 15.0, None)

    if data[:2] == b"\x1f\x8b":
        with io.BytesIO(data) as stream, gzip.GzipFile(fileobj=stream) as gz:
            data = gz.read()

    fd, path = tempfile.mkstemp()
    with os.fdopen(fd, "wb") as fp:
        fp.write(data)
    return f"{path} {url}"


def build_magnet(infohash: str, title: str = "", trackers: Sequence[str] = DEFAULT_TRACKERS) -> str:
    clean_hash = normalize_infohash(infohash) or infohash.strip()
    dn = f"&dn={urllib.parse.quote(title.strip())}" if title else ""
    trs = "".join(f"&tr={urllib.parse.quote(t, safe='')}" for t in _dedup_trackers(trackers)[:35])
    return f"magnet:?xt=urn:btih:{clean_hash}{dn}{trs}"


_BTIH_RE = re.compile(r"(?:urn:btih:|/torrent/)([A-Za-z0-9]{32,40})", re.I)


def normalize_infohash(raw: str) -> str:
    """Normalize 40-char hex or 32-char Base32 infohash to 40-char uppercase hex."""
    tok = raw.strip()
    if len(tok) == 40 and all(c in "0123456789abcdefABCDEF" for c in tok):
        return tok.upper()
    if len(tok) == 32:
        with contextlib.suppress(Exception):
            return base64.b32decode(tok.upper()).hex().upper()
    return ""


def extract_infohash(link: str) -> str:
    m = _BTIH_RE.search(link or "")
    return normalize_infohash(m.group(1)) if m else ""


def extract_trackers(link: str) -> list[str]:
    if not link or not link.lower().startswith("magnet:"):
        return []
    qs = urllib.parse.urlsplit(link).query
    parsed = urllib.parse.parse_qs(qs, keep_blank_values=False)
    return [t.strip() for t in parsed.get("tr", []) if t.strip()]


def _dedup_trackers(*lists: Sequence[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for lst in lists:
        for t in lst:
            clean = t.strip()
            low = clean.lower()
            if clean and low not in seen and low.startswith(("udp://", "http://", "https://", "wss://")):
                seen.add(low)
                out.append(clean)
    return out


def enrich_magnet(link: str, title: str = "", extra_trackers: Sequence[str] = DEFAULT_TRACKERS) -> str:
    hex40 = extract_infohash(link)
    if not hex40:
        return link
    qs = urllib.parse.urlsplit(link).query
    parsed = urllib.parse.parse_qs(qs, keep_blank_values=False)
    dn = (parsed.get("dn") or [title])[0] or title
    merged_trs = _dedup_trackers(parsed.get("tr", []), extra_trackers)
    return build_magnet(hex40, dn, merged_trs)


def _udp_scrape_tracker(tracker: tuple[str, int], hex_hashes: Sequence[str], timeout: float) -> dict[str, tuple[int, int]]:
    host, port = tracker
    out: dict[str, tuple[int, int]] = {}
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    try:
        tid = random.randint(0, 0xFFFFFFFF)
        sock.sendto(struct.pack(">QII", 0x41727101980, 0, tid), (host, port))
        data, _ = sock.recvfrom(1024)
        if len(data) < 16:
            return out
        action, rtid, conn_id = struct.unpack(">IIQ", data[:16])
        if action != 0 or rtid != tid:
            return out
        tid2 = random.randint(0, 0xFFFFFFFF)
        payload = struct.pack(">QII", conn_id, 2, tid2) + b"".join(bytes.fromhex(h) for h in hex_hashes)
        sock.sendto(payload, (host, port))
        sdata, _ = sock.recvfrom(4096)
        if len(sdata) < 8:
            return out
        act2, rtid2 = struct.unpack(">II", sdata[:8])
        if act2 != 2 or rtid2 != tid2:
            return out
        for i, hh in enumerate(hex_hashes):
            off = 8 + i * 12
            if off + 12 <= len(sdata):
                seeds, _, leechers = struct.unpack(">III", sdata[off : off + 12])
                out[hh] = (seeds, leechers)
    except Exception:
        return out
    finally:
        sock.close()
    return out


def live_scrape_batch(hex_hashes: Sequence[str], timeout: float = 0.65) -> dict[str, tuple[int, int]]:
    """Query BEP-15 UDP scrape trackers concurrently and return max (seeds, leech) per hash."""
    clean = list(dict.fromkeys(h for h in (normalize_infohash(x) for x in hex_hashes) if h))
    if not clean:
        return {}
    merged: dict[str, tuple[int, int]] = {}
    chunks = [clean[i : i + 70] for i in range(0, len(clean), 70)]
    for chunk in chunks:
        with ThreadPoolExecutor(max_workers=len(SCRAPE_TRACKERS)) as pool:
            for tr_res in pool.map(lambda tr: _udp_scrape_tracker(tr, chunk, timeout), SCRAPE_TRACKERS):
                for hh, (s, l) in tr_res.items():
                    prev_s, prev_l = merged.get(hh, (-1, -1))
                    if s > prev_s or (s == prev_s and l > prev_l):
                        merged[hh] = (s, l)
    return merged


def _bencode_decode_with_info_slice(buf: bytes) -> Optional[tuple[dict[bytes, Any], bytes]]:
    """Decode bencoded top-level dict while preserving raw byte slice of 'info' to protect infohash."""
    info_slice: list[bytes] = []

    def _read(pos: int, capture_info: bool = False) -> tuple[Any, int]:
        if pos >= len(buf):
            raise ValueError("EOF")
        ch = buf[pos : pos + 1]
        if ch == b"i":
            end = buf.index(b"e", pos + 1)
            return int(buf[pos + 1 : end]), end + 1
        if ch == b"l":
            pos += 1
            lst = []
            while buf[pos : pos + 1] != b"e":
                val, pos = _read(pos)
                lst.append(val)
            return lst, pos + 1
        if ch == b"d":
            pos += 1
            dct: dict[bytes, Any] = {}
            while buf[pos : pos + 1] != b"e":
                k, pos = _read(pos)
                if not isinstance(k, bytes):
                    raise ValueError("Non-bytes dict key")
                v_start = pos
                val, pos = _read(pos)
                if capture_info and k == b"info":
                    info_slice.append(buf[v_start:pos])
                dct[k] = val
            return dct, pos + 1
        if b"0" <= ch <= b"9":
            colon = buf.index(b":", pos)
            length = int(buf[pos:colon])
            start = colon + 1
            end = start + length
            if end > len(buf):
                raise ValueError("Truncated bytes")
            return buf[start:end], end
        raise ValueError(f"Invalid bencode token at {pos}")

    try:
        top, _ = _read(0, capture_info=True)
        if not isinstance(top, dict) or not info_slice:
            return None
        return top, info_slice[0]
    except Exception:
        return None


def _bencode_encode(val: Any) -> bytes:
    if isinstance(val, int):
        return f"i{val}e".encode("ascii")
    if isinstance(val, bytes):
        return f"{len(val)}:".encode("ascii") + val
    if isinstance(val, str):
        raw = val.encode("utf-8")
        return f"{len(raw)}:".encode("ascii") + raw
    if isinstance(val, list):
        return b"l" + b"".join(_bencode_encode(x) for x in val) + b"e"
    if isinstance(val, dict):
        items = sorted(
            ((k if isinstance(k, bytes) else str(k).encode("utf-8"), v) for k, v in val.items()),
            key=lambda kv: kv[0],
        )
        return b"d" + b"".join(_bencode_encode(k) + _bencode_encode(v) for k, v in items) + b"e"
    raise TypeError(f"Unsupported bencode type: {type(val)}")


def _inject_trackers_into_torrent(raw_torrent: bytes, expected_hex40: str, extra_trackers: Sequence[str]) -> Optional[bytes]:
    parsed = _bencode_decode_with_info_slice(raw_torrent)
    if not parsed:
        return None
    top, raw_info = parsed
    actual_hex40 = hashlib.sha1(raw_info).hexdigest().upper()
    if expected_hex40 and actual_hex40 != expected_hex40.upper():
        return None

    # Never inject public trackers into private-flagged torrents
    info_dict = top.get(b"info")
    if isinstance(info_dict, dict) and info_dict.get(b"private") == 1:
        return raw_torrent

    existing: list[str] = []
    if isinstance(top.get(b"announce"), bytes):
        existing.append(top[b"announce"].decode("utf-8", "ignore"))
    if isinstance(top.get(b"announce-list"), list):
        for tier in top[b"announce-list"]:
            if isinstance(tier, list):
                for u in tier:
                    if isinstance(u, bytes):
                        existing.append(u.decode("utf-8", "ignore"))

    combined = _dedup_trackers(existing, extra_trackers, DEFAULT_TRACKERS)[:35]
    if not combined:
        return raw_torrent

    top[b"announce"] = combined[0].encode("utf-8")
    top[b"announce-list"] = [[t.encode("utf-8")] for t in combined]

    # Rebuild top-level dict preserving untouched raw_info bytes
    out_parts = [b"d"]
    raw_items: list[tuple[bytes, bytes]] = []
    for k, v in top.items():
        kb = k if isinstance(k, bytes) else str(k).encode("utf-8")
        if kb == b"info":
            raw_items.append((kb, raw_info))
        else:
            raw_items.append((kb, _bencode_encode(v)))
    raw_items.sort(key=lambda kv: kv[0])
    for kb, vb in raw_items:
        out_parts.append(_bencode_encode(kb))
        out_parts.append(vb)
    out_parts.append(b"e")
    return b"".join(out_parts)


def remember_magnets(entries: Mapping[str, Mapping[str, Any]]) -> None:
    """Persist title & merged trackers by 40-hex infohash so download_torrent restores them cleanly."""
    if not entries:
        return

    def _upd(store: dict[str, Any]) -> None:
        now = int(time.time())
        for hh, meta in entries.items():
            clean_h = normalize_infohash(hh)
            if not clean_h:
                continue
            prev = store.get(clean_h) if isinstance(store.get(clean_h), dict) else {}
            prev_trs = prev.get("trs", []) if isinstance(prev.get("trs"), list) else []
            new_trs = meta.get("trs", []) if isinstance(meta.get("trs"), list) else []
            store[clean_h] = {
                "dn": (meta.get("dn") or prev.get("dn") or "").strip(),
                "trs": _dedup_trackers(prev_trs, new_trs)[:25],
                "ts": now,
            }
        if len(store) > _MAGNET_CACHE_LIMIT:
            oldest = sorted(store.items(), key=lambda kv: (kv[1].get("ts", 0) if isinstance(kv[1], dict) else 0))
            for k, _ in oldest[: len(store) - _MAGNET_CACHE_LIMIT]:
                store.pop(k, None)

    _write_json_store(_MAGNET_CACHE_FILE, "magnet_cache", _upd)


def _lookup_cached_magnet_meta(hex40: str) -> tuple[str, list[str]]:
    with _file_lock("magnet_cache"):
        entry = _read_json_store(_MAGNET_CACHE_FILE).get(hex40.upper())
    if not isinstance(entry, dict):
        return "", []
    return str(entry.get("dn") or ""), [str(t) for t in (entry.get("trs") or []) if isinstance(t, str)]


def download_magnet_or_cache(url_or_magnet: str, cache_timeout: float = 1.2) -> str:
    """Resolve infohash to cached .torrent in <=cache_timeout (zero metadata wait), else enriched magnet."""
    hex40 = extract_infohash(url_or_magnet)
    if not hex40:
        return f"{url_or_magnet} {url_or_magnet}"

    cached_dn, cached_trs = _lookup_cached_magnet_meta(hex40)
    inline_trs = extract_trackers(url_or_magnet)
    all_trs = _dedup_trackers(inline_trs, cached_trs, DEFAULT_TRACKERS)

    # Fast cache lookup on itorrents.org (strict short timeout so uncached rare items fall back immediately)
    if _cffi_requests is not None:
        cache_url = f"https://itorrents.org/torrent/{hex40}.torrent"
        with contextlib.suppress(Exception):
            resp = _cffi_requests.get(
                cache_url,
                headers={"User-Agent": _DEFAULT_HEADERS["User-Agent"], "Accept": "application/x-bittorrent,*/*"},
                impersonate="firefox",
                timeout=cache_timeout,
            )
            raw = bytes(resp.content)
            if resp.status_code == 200 and raw[:1] == b"d" and b"4:info" in raw:
                injected = _inject_trackers_into_torrent(raw, hex40, all_trs)
                if injected is not None:
                    fd, path = tempfile.mkstemp(suffix=".torrent")
                    with os.fdopen(fd, "wb") as fp:
                        fp.write(injected)
                    return f"{path} {url_or_magnet}"

    qs = urllib.parse.urlsplit(url_or_magnet).query
    inline_dn = (urllib.parse.parse_qs(qs).get("dn") or [""])[0]
    title = inline_dn or cached_dn
    magnet = build_magnet(hex40, title, all_trs)
    return f"{magnet} {url_or_magnet}"


_SUPPRESS_BATCH_IO: bool = False


def emit_batch(items: Sequence[Mapping[str, Any]], *, scrape: bool = True, use_cache_link: bool = True) -> int:
    """Batch-scrape missing/zero seeds via UDP BEP-15, cache magnet metadata, and emit cleanly."""
    if not items:
        return 0

    if _SUPPRESS_BATCH_IO:
        scrape = False
        use_cache_link = False

    normalized: list[dict[str, Any]] = []
    need_scrape: list[str] = []
    cache_entries: dict[str, dict[str, Any]] = {}

    for raw in items:
        row = dict(raw)
        link = str(row.get("link") or "")
        hex40 = extract_infohash(link)
        row["_hex40"] = hex40
        if hex40 and link.lower().startswith("magnet:"):
            trs = extract_trackers(link)
            cache_entries[hex40] = {"dn": str(row.get("name") or ""), "trs": trs}
            try:
                cur_seeds = int(str(row.get("seeds", -1)).replace(",", "").strip())
            except (TypeError, ValueError):
                cur_seeds = -1
            if scrape and cur_seeds <= 0:
                need_scrape.append(hex40)
        normalized.append(row)

    scraped = live_scrape_batch(need_scrape) if (scrape and need_scrape) else {}
    if cache_entries and not _SUPPRESS_BATCH_IO:
        remember_magnets(cache_entries)

    emitted = 0
    for row in normalized:
        hex40 = row.get("_hex40") or ""
        link = str(row.get("link") or "")
        seeds = row.get("seeds", -1)
        leech = row.get("leech", -1)

        if hex40 and hex40 in scraped:
            live_s, live_l = scraped[hex40]
            try:
                orig_s = int(str(seeds).replace(",", "").strip())
            except (TypeError, ValueError):
                orig_s = -1
            if orig_s < 0 or live_s > orig_s:
                seeds = live_s
                leech = live_l

        if use_cache_link and hex40 and link.lower().startswith("magnet:"):
            out_link = f"https://itorrents.org/torrent/{hex40}.torrent"
        elif hex40 and link.lower().startswith("magnet:"):
            out_link = enrich_magnet(link, str(row.get("name") or ""))
        else:
            out_link = link

        if emit_result(
            link=out_link,
            name=str(row.get("name") or ""),
            size=row.get("size", -1),
            seeds=seeds,
            leech=leech,
            engine_url=str(row.get("engine_url") or ""),
            desc_link=str(row.get("desc_link") or ""),
            pub_date=row.get("pub_date", -1),
        ):
            emitted += 1
    return emitted


def _clean_field(val: str) -> str:
    return " ".join(val.replace("|", "%7C").splitlines()).strip()


def emit_result(
    *,
    link: str,
    name: str,
    size: Any = -1,
    seeds: Any = -1,
    leech: Any = -1,
    engine_url: str,
    desc_link: str = "",
    pub_date: Any = -1,
) -> bool:
    """Sanitize fields (guaranteed zero newlines / unescaped pipes) and emit via prettyPrinter."""
    clean_link = _clean_field(str(link or ""))
    clean_name = _clean_field(str(name or ""))
    if not clean_link or not clean_name:
        return False

    def _int_or_neg1(v: Any) -> int:
        try:
            return int(str(v).replace(",", "").strip())
        except (TypeError, ValueError):
            return -1

    clean_size = str(size).replace("\xa0", " ").replace(",", "").strip() if size not in (None, "", -1, "-1") else "-1"
    if isinstance(size, int) and size > 0:
        clean_size = f"{size} B"

    prettyPrinter(
        {
            "link": clean_link,
            "name": clean_name,
            "size": clean_size,
            "seeds": _int_or_neg1(seeds),
            "leech": _int_or_neg1(leech),
            "engine_url": _clean_field(engine_url),
            "desc_link": _clean_field(desc_link or engine_url),
            "pub_date": _int_or_neg1(pub_date),
        }
    )
    return True


def parse_size_str(raw: str) -> str:
    norm = re.sub(r"([0-9])\s*([TGMK])o\b", r"\1 \2B", raw, flags=re.I)
    m = re.search(r"([0-9]+(?:[.,][0-9]+)?)\s*(TB|TiB|GB|GiB|MB|MiB|KB|KiB|B)\b", norm, re.I)
    if not m:
        return "-1"
    raw_num = m.group(1)
    if "," in raw_num and "." not in raw_num and len(raw_num.rsplit(",", 1)[1]) <= 2:
        num = raw_num.replace(",", ".")
    else:
        num = raw_num.replace(",", "")
    unit = m.group(2).upper().replace("IB", "B")
    return f"{num} {unit}"


def load_plugin_config(name: str, defaults: Mapping[str, Any]) -> dict[str, Any]:
    path = os.path.join(_ENGINES_DIR, f"{name}.json")
    cfg = dict(defaults)
    if os.path.exists(path):
        with contextlib.suppress(OSError, ValueError):
            loaded = json.load(open(path, encoding="utf-8"))
            if isinstance(loaded, dict):
                cfg.update(loaded)
    return cfg


def get_download_headers(url: str, base_headers: Mapping[str, str]) -> dict[str, str]:
    host = urllib.parse.urlsplit(url).netloc.lower()
    return _build_headers({}, _get_cached_cf(host))
