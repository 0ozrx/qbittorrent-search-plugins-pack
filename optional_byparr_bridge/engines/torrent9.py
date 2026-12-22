# VERSION: 2.1
# AUTHORS: Native qBittorrent Engine (nova_core)

import sys
import os
import re
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import nova_core


class torrent9:
    url = "https://www7.torrent9.to"
    name = "Torrent9"
    supported_categories = {"all": "", "movies": "movies", "tv": "tv"}

    _MIRRORS = (
        "https://www7.torrent9.to",
        "https://www.torrent9.to",
        "https://torrent9.to",
        "https://ww2.torrent9.to",
        "https://www5.torrent9.to",
    )
    _HDRS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7",
    }
    _MAG_RE = re.compile(r'magnet:\?xt=urn:btih:[A-Za-z0-9]{32,40}[^"\'\s<]*')

    def _is_valid(self, body: str) -> bool:
        return len(body) > 500 and ("torrent9" in body.lower() or "table-striped" in body)

    def download_torrent(self, info: str) -> None:
        print(nova_core.download_magnet_or_cache(info))

    def _resolve_detail(self, item):
        time.sleep(0.15)
        html = nova_core.retrieve_url(
            item["desc_link"],
            custom_headers={**self._HDRS, "Referer": f"{item['engine_url']}/"},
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
        query = urllib.parse.unquote(what).strip().lower()
        if not query:
            return

        slug = re.sub(r"[^a-z0-9]+", "-", query).strip("-")
        if not slug:
            slug = urllib.parse.quote(query)

        base_url, html = nova_core.fetch_with_mirrors(
            "torrent9",
            self._MIRRORS,
            f"search_torrent/{slug}.html",
            custom_headers=self._HDRS,
            unescape_html_entities=False,
            timeout=14.0,
            validator=self._is_valid,
        )
        if not base_url or not html:
            return

        soup = BeautifulSoup(html, "html.parser")
        candidates = []
        non_year_terms = [t for t in re.split(r"[^a-z0-9]+", query) if len(t) >= 3 and not t.isdigit() and t not in ("the", "and", "for")]
        rows = soup.select("table.table-striped tbody tr") or soup.select("table.table-striped tr")
        for tr in rows:
            det_a = tr.select_one('a[href*="/torrent/"]')
            if not det_a:
                continue

            icon_el = tr.select_one("i.fa")
            icon_cls = " ".join(icon_el.get("class") or []).lower() if icon_el else ""
            if any(non_vid in icon_cls for non_vid in ("gamepad", "music", "book", "mobile", "android", "apple", "linux")):
                continue
            if cat == "movies" and any(tv_cls in icon_cls for tv_cls in ("television", "fa-tv")):
                continue
            if cat == "tv" and not any(tv_cls in icon_cls for tv_cls in ("television", "fa-tv")):
                continue

            title = (det_a.get("title") or det_a.get("title") or det_a.get_text(" ", strip=True)).strip()
            href = (det_a.get("href") or "").strip()
            if not title or not href:
                continue
            if non_year_terms and not any(t in title.lower() for t in non_year_terms):
                continue

            tds = tr.select("td")
            pub_ts = -1
            size_str = "-1"
            seeds = -1
            leech = -1
            if len(tds) >= 5:
                raw_dt = tds[1].get_text(strip=True)
                try:
                    pub_ts = int(datetime.strptime(raw_dt, "%d/%m/%Y").timestamp())
                except ValueError:
                    pub_ts = -1

                size_str = nova_core.parse_size_str(tds[2].get_text(" ", strip=True))
                s_txt = re.sub(r"[^\d]", "", tds[3].get_text(strip=True))
                l_txt = re.sub(r"[^\d]", "", tds[4].get_text(strip=True))
                seeds = int(s_txt) if s_txt else 0
                leech = int(l_txt) if l_txt else 0

            candidates.append(
                {
                    "name": title,
                    "size": size_str,
                    "seeds": seeds,
                    "leech": leech,
                    "engine_url": base_url,
                    "desc_link": urllib.parse.urljoin(f"{base_url}/", href.lstrip("/")),
                    "pub_date": pub_ts,
                }
            )
            if len(candidates) >= 15:
                break

        if not candidates:
            return

        resolved_rows = []
        with ThreadPoolExecutor(max_workers=2) as pool:
            for resolved in pool.map(self._resolve_detail, candidates):
                if resolved:
                    resolved_rows.append(resolved)
        nova_core.emit_batch(resolved_rows)
