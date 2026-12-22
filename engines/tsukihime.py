# VERSION: 1.01
# AUTHORS: dominc8
# CONTRIBUTORS: Custom concurrent refactor (v1.01, 2026)
#
# LICENSING INFORMATION
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
#
# Copyright (c) 2026 dominc8

import json
import re
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote, unquote_plus

from helpers import retrieve_url
from novaprinter import prettyPrinter


_FALLBACK_TRACKERS = (
    "https://tracker.nekobt.to/api/tracker/public/announce",
    "http://nyaa.tracker.wf:7777/announce",
    "udp://tracker.opentrackr.org:1337/announce",
    "udp://open.stealth.si:80/announce",
    "udp://tracker.torrent.eu.org:451/announce",
)


def _safe_int(value, default: int = -1) -> int:
    try:
        num = int(value)
        return num if num >= 0 else default
    except (TypeError, ValueError):
        return default


def _build_magnet(btih: str, title: str, trackers: list) -> str:
    params = [f"xt=urn:btih:{btih}", f"dn={quote(title)}"]
    seen_tr = set()
    for tr in list(trackers) + list(_FALLBACK_TRACKERS):
        if isinstance(tr, str):
            tr_clean = tr.strip()
            if tr_clean and tr_clean not in seen_tr:
                seen_tr.add(tr_clean)
                params.append(f"tr={quote(tr_clean, safe='')}")
    return "magnet:?" + "&".join(params)


class tsukihime:
    url = "https://tsukihime.org"
    name = "Tsukihime"
    supported_categories = {
        "all": "0",
        "anime": "7",
    }

    _API_BASE = "https://api.tsukihime.org"

    def _fetch_detail(self, item_id: int) -> dict:
        raw = retrieve_url(
            f"{self._API_BASE}/v1/torrents/{item_id}",
            custom_headers={"Accept": "application/json"},
            unescape_html_entities=False,
        )
        if not raw:
            return {}
        try:
            data = json.loads(raw)
            return data if isinstance(data, dict) else {}
        except ValueError:
            return {}

    def search(self, what: str, cat: str = "all") -> None:
        if cat not in self.supported_categories:
            return

        raw_query = " ".join(unquote_plus(what).split())
        if not raw_query:
            return

        search_url = f"{self._API_BASE}/v1/search/torrents?q={quote(raw_query)}"
        raw = retrieve_url(
            search_url,
            custom_headers={"Accept": "application/json"},
            unescape_html_entities=False,
        )
        if not raw:
            return

        try:
            payload = json.loads(raw)
        except ValueError:
            return

        results = payload.get("results") or []
        if not isinstance(results, list) or not results:
            return

        filtered = []
        seen_hashes = set()
        for item in results:
            if not isinstance(item, dict):
                continue
            if item.get("is_adult"):
                continue
            item_id = item.get("id")
            btih = str(item.get("btih") or "").strip().lower()
            if not isinstance(item_id, int) or not re.fullmatch(r"[a-f0-9]{40}|[a-z2-7]{32}", btih):
                continue
            if btih in seen_hashes:
                continue
            seen_hashes.add(btih)
            filtered.append(item)

        if not filtered:
            return

        details_by_id = {}
        with ThreadPoolExecutor(max_workers=10) as pool:
            futures = {pool.submit(self._fetch_detail, item["id"]): item["id"] for item in filtered}
            for fut, item_id in futures.items():
                try:
                    details_by_id[item_id] = fut.result() or {}
                except Exception:
                    details_by_id[item_id] = {}

        for item in filtered:
            item_id = item["id"]
            btih = str(item["btih"]).strip().lower()
            title = " ".join(str(item.get("name") or "").replace("|", " ").split())
            if not title:
                continue

            detail = details_by_id.get(item_id, {})
            trackers_data = detail.get("trackers") or []
            tracker_urls = []
            seeds_list = []
            leech_list = []

            if isinstance(trackers_data, list):
                for tr in trackers_data:
                    if not isinstance(tr, dict):
                        continue
                    tr_url = tr.get("url")
                    if isinstance(tr_url, str) and tr_url.strip():
                        tracker_urls.append(tr_url.strip())
                    if tr.get("seeders") is not None:
                        s_val = _safe_int(tr.get("seeders"), -1)
                        if s_val >= 0:
                            seeds_list.append(s_val)
                    if tr.get("leechers") is not None:
                        l_val = _safe_int(tr.get("leechers"), -1)
                        if l_val >= 0:
                            leech_list.append(l_val)

            seeds = max(seeds_list) if seeds_list else -1
            leech = max(leech_list) if leech_list else -1
            total_size = _safe_int(item.get("totalsize"), -1)
            pub_date = _safe_int(item.get("source_date") or item.get("added_date"), -1)

            prettyPrinter(
                {
                    "link": _build_magnet(btih, title, tracker_urls),
                    "name": title,
                    "size": total_size,
                    "seeds": seeds,
                    "leech": leech,
                    "engine_url": self.url,
                    "desc_link": f"{self.url}/view/{item_id}",
                    "pub_date": pub_date,
                }
            )
