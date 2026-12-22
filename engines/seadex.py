# VERSION: 1.00
# AUTHORS: Custom qBittorrent Plugin

import http.client
import json
import re
import socket
import ssl
from datetime import datetime, timezone
from urllib.parse import quote, unquote_plus, urljoin, urlsplit

from helpers import retrieve_url
from novaprinter import prettyPrinter


def _fetch_json_ipv4_first(url: str, timeout: float = 8.0, _redirects: int = 3) -> str:
    """Resolve IPv4 first to avoid multi-second IPv6 SYN timeouts on SeaDex endpoints."""
    parts = urlsplit(url)
    host = parts.hostname or ""
    port = parts.port or 443
    path = parts.path or "/"
    if parts.query:
        path += f"?{parts.query}"

    try:
        ipv4_addrs = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
    except OSError:
        ipv4_addrs = []

    if ipv4_addrs:
        ip_addr = ipv4_addrs[0][4][0]
        ctx = ssl.create_default_context()
        raw_sock = None
        tls_sock = None
        conn = http.client.HTTPSConnection(host, port=port, timeout=timeout, context=ctx)
        try:
            raw_sock = socket.create_connection((ip_addr, port), timeout=timeout)
            tls_sock = ctx.wrap_socket(raw_sock, server_hostname=host)
            conn.sock = tls_sock
            conn.request(
                "GET",
                path,
                headers={
                    "Host": host,
                    "Accept": "application/json",
                    "User-Agent": "Mozilla/5.0",
                    "Connection": "close",
                },
            )
            resp = conn.getresponse()
            body = resp.read()
            if resp.status in (301, 302, 307, 308) and _redirects > 0:
                loc = resp.getheader("Location")
                if loc:
                    return _fetch_json_ipv4_first(urljoin(url, loc), timeout=timeout, _redirects=_redirects - 1)
            if 200 <= resp.status < 300:
                return body.decode("utf-8", errors="replace")
        except OSError:
            pass
        finally:
            try:
                conn.close()
            except Exception:
                pass
            if tls_sock is not None:
                try:
                    tls_sock.close()
                except Exception:
                    pass
            elif raw_sock is not None:
                try:
                    raw_sock.close()
                except Exception:
                    pass

    return retrieve_url(
        url,
        custom_headers={"Accept": "application/json"},
        unescape_html_entities=False,
    )


_TRACKERS = (
    "http://nyaa.tracker.wf:7777/announce",
    "udp://tracker.opentrackr.org:1337/announce",
    "udp://open.stealth.si:80/announce",
    "udp://tracker.torrent.eu.org:451/announce",
    "udp://open.demonii.com:1337/announce",
)

_PRIVATE_TRACKERS = {
    "ab",
    "animebytes",
    "bhd",
    "beyond-hd",
    "ptp",
    "btn",
    "hdb",
    "aither",
    "uhdbits",
    "blu",
}


def _parse_iso_timestamp(value: str) -> int:
    if not value or not isinstance(value, str):
        return -1
    try:
        normalized = value.strip().replace("Z", "+00:00")
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return int(dt.timestamp())
    except ValueError:
        return -1


def _build_magnet(info_hash: str, title: str) -> str:
    params = [f"xt=urn:btih:{info_hash}", f"dn={quote(title)}"]
    for tr in _TRACKERS:
        params.append(f"tr={quote(tr, safe='')}")
    return "magnet:?" + "&".join(params)


class seadex:
    url = "https://seadex.moe"
    name = "SeaDex"
    supported_categories = {
        "all": "",
        "anime": "anime",
    }

    _ANILIST_URL = "https://graphql.anilist.co"
    _ANILIST_QUERY = (
        "query($s:String){Page(perPage:10){"
        "media(search:$s,type:ANIME){id title{romaji english}}}}"
    )
    _QUALITY_STRIP_RE = re.compile(
        r"\b(?:19\d\d|20\d\d|1080p|720p|480p|2160p|4k|bd|bluray|remux|x264|x265|hevc|av1|flac|aac)\b",
        re.IGNORECASE,
    )

    def _query_anilist(self, query_text: str) -> list:
        payload = json.dumps(
            {
                "query": self._ANILIST_QUERY,
                "variables": {"s": query_text},
            }
        ).encode("utf-8")
        raw = retrieve_url(
            self._ANILIST_URL,
            custom_headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            request_data=payload,
            unescape_html_entities=False,
        )
        if not raw:
            return []
        try:
            data = json.loads(raw)
        except ValueError:
            return []
        page = (data.get("data") or {}).get("Page") or {}
        media = page.get("media") or []
        return media if isinstance(media, list) else []

    def search(self, what: str, cat: str = "all") -> None:
        if cat not in self.supported_categories:
            return

        raw_query = " ".join(unquote_plus(what).split())
        if not raw_query:
            return

        media = self._query_anilist(raw_query)
        if not media:
            cleaned_query = " ".join(self._QUALITY_STRIP_RE.sub(" ", raw_query).split())
            if cleaned_query and cleaned_query.lower() != raw_query.lower():
                media = self._query_anilist(cleaned_query)

        if not media:
            return

        titles_by_id = {}
        al_ids = []
        for item in media:
            al_id = item.get("id")
            if not isinstance(al_id, int):
                continue
            al_ids.append(al_id)
            title_obj = item.get("title") or {}
            best_title = title_obj.get("english") or title_obj.get("romaji") or raw_query
            titles_by_id[al_id] = " ".join(str(best_title).split())

        if not al_ids:
            return

        filter_expr = "(" + "||".join(f"alID={al_id}" for al_id in al_ids) + ")"
        seadex_url = (
            f"{self.url}/api/collections/entries/records"
            f"?perPage=50&filter={quote(filter_expr, safe='')}&expand=trs"
        )
        raw_seadex = _fetch_json_ipv4_first(seadex_url)
        if not raw_seadex:
            return

        try:
            seadex_data = json.loads(raw_seadex)
        except ValueError:
            return

        items = seadex_data.get("items") or []
        if not isinstance(items, list):
            return

        seen_hashes = set()
        for entry in items:
            al_id = entry.get("alID")
            anime_title = titles_by_id.get(al_id, raw_query)
            trs = (entry.get("expand") or {}).get("trs") or []
            if not isinstance(trs, list):
                continue

            for tr in trs:
                if not isinstance(tr, dict):
                    continue
                tracker = " ".join(str(tr.get("tracker") or "").split())
                tr_url = " ".join(str(tr.get("url") or "").split())
                if tracker.lower() in _PRIVATE_TRACKERS or "animebytes.tv" in tr_url.lower():
                    continue

                info_hash = str(tr.get("infoHash") or "").strip().lower()
                if not re.fullmatch(r"[a-f0-9]{40}|[a-z2-7]{32}", info_hash):
                    continue
                if info_hash in seen_hashes:
                    continue
                seen_hashes.add(info_hash)

                group = " ".join(str(tr.get("releaseGroup") or "").split())
                parts = [f"[{group}] {anime_title}" if group else anime_title]
                if tr.get("isBest"):
                    parts.append("[Best]")
                if tr.get("dualAudio"):
                    parts.append("[Dual-Audio]")
                for tag in tr.get("tags") or []:
                    clean_tag = " ".join(str(tag).split())
                    if clean_tag:
                        parts.append(f"[{clean_tag}]")
                if tracker:
                    parts.append(f"[{tracker}]")

                files = tr.get("files") or []
                total_size = -1
                if isinstance(files, list) and files:
                    byte_sum = sum(
                        f.get("length", 0)
                        for f in files
                        if isinstance(f, dict) and isinstance(f.get("length"), int) and f.get("length") > 0
                    )
                    if byte_sum > 0:
                        total_size = byte_sum
                    parts.append(f"({len(files)} files)" if len(files) > 1 else "(1 file)")

                display_name = " ".join(" ".join(parts).replace("|", " ").split())
                magnet = _build_magnet(info_hash, display_name)
                desc_link = tr_url if tr_url.startswith("http") else f"{self.url}/?anilist={al_id}"
                pub_date = _parse_iso_timestamp(tr.get("updated") or tr.get("created") or "")

                prettyPrinter(
                    {
                        "link": magnet,
                        "name": display_name,
                        "size": total_size,
                        "seeds": -1,
                        "leech": -1,
                        "engine_url": self.url,
                        "desc_link": desc_link,
                        "pub_date": pub_date,
                    }
                )
