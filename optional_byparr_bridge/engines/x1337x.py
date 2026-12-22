# VERSION: 2.1
# AUTHORS: Native qBittorrent Engine (nova_core)

import sys
import os
import re
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import nova_core


class x1337x:
    url = "https://1337x.to"
    name = "1337x"
    supported_categories = {"all": "", "movies": "Movies", "tv": "TV"}

    _MIRRORS = (
        "https://1337x.to",
        "https://1337x.st",
        "https://x1337x.ws",
        "https://x1337x.eu",
        "https://x1337x.cc",
    )
    _MAG_RE = re.compile(r'magnet:\?xt=urn:btih:[A-Za-z0-9]{32,40}[^"\'\s<]*')

    def _is_valid(self, body: str) -> bool:
        return "table-list" in body or "No results were returned" in body

    def download_torrent(self, info: str) -> None:
        print(nova_core.download_magnet_or_cache(info))

    def _resolve_magnet(self, item):
        html = nova_core.retrieve_url(
            item["desc_link"],
            custom_headers={"Referer": f"{item['engine_url']}/"},
            unescape_html_entities=True,
            timeout=12.0,
        )
        if not html:
            return None
        m = self._MAG_RE.search(html)
        if not m:
            return None
        item["link"] = m.group(0)
        return item

    def search(self, what, cat="all"):
        query = re.sub(r"(?i)blood(y)?", " ", urllib.parse.unquote(what)).strip()
        if not query:
            return
        q_enc = urllib.parse.quote(query)

        cat_seg = self.supported_categories.get(cat, "")
        if cat_seg:
            rel = f"category-search/{q_enc}/{cat_seg}/1/"
        else:
            rel = f"search/{q_enc}/1/"

        base_url, html = nova_core.fetch_with_mirrors(
            "x1337x",
            self._MIRRORS,
            rel,
            unescape_html_entities=False,
            timeout=15.0,
            validator=self._is_valid,
        )
        if not base_url or not html:
            return

        soup = BeautifulSoup(html, "html.parser")
        candidates = []
        for tr in soup.select("table.table-list tbody tr"):
            name_td = tr.select_one("td.coll-1")
            if not name_td:
                continue
            det_a = name_td.select_one('a[href^="/torrent/"]')
            if not det_a:
                continue
            title = det_a.get_text(" ", strip=True)
            href = (det_a.get("href") or "").strip()
            if not title or not href:
                continue

            seeds_td = tr.select_one("td.coll-2")
            leech_td = tr.select_one("td.coll-3")
            size_td = tr.select_one("td.coll-4")
            if size_td:
                for sp in size_td.select("span"):
                    sp.decompose()
                size_str = nova_core.parse_size_str(size_td.get_text(" ", strip=True))
            else:
                size_str = "-1"

            candidates.append(
                {
                    "name": title,
                    "size": size_str,
                    "seeds": seeds_td.get_text(strip=True) if seeds_td else -1,
                    "leech": leech_td.get_text(strip=True) if leech_td else -1,
                    "engine_url": base_url,
                    "desc_link": urllib.parse.urljoin(base_url, href),
                }
            )
            if len(candidates) >= 25:
                break

        if not candidates:
            return

        rows = []
        with ThreadPoolExecutor(max_workers=8) as pool:
            for resolved in pool.map(self._resolve_magnet, candidates):
                if resolved:
                    rows.append(resolved)
        nova_core.emit_batch(rows)
