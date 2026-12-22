# VERSION: 2.1
# AUTHORS: Native qBittorrent Engine (nova_core)

import sys
import os
import re
import urllib.parse
from datetime import datetime

from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import nova_core


class btdirectory:
    url = "https://www.btmulu.cyou"
    name = "BTdirectory"
    supported_categories = {"all": ""}

    _MIRRORS = (
        "https://www.btmulu.cyou",
        "https://www.btmulu.cfd",
        "https://www.btmulu.help",
        "https://www.btmulu.beauty",
    )
    _HASH_RE = re.compile(r"/hash/([A-Fa-f0-9]{40})\.html", re.I)
    _SIZE_RE = re.compile(r"Size[：:]\s*([0-9.,]+\s*(?:TB|TiB|GB|GiB|MB|MiB|KB|KiB|B))", re.I)

    def _has_results(self, body: str) -> bool:
        return "article" in body or "btmulu" in body.lower()

    def download_torrent(self, info: str) -> None:
        print(nova_core.download_magnet_or_cache(info))

    def search(self, what, cat="all"):
        query = urllib.parse.unquote(what).strip()
        if not query:
            return

        rel = f"en/search.html?name={urllib.parse.quote(query)}"
        base_url, html = nova_core.fetch_with_mirrors(
            "btdirectory",
            self._MIRRORS,
            rel,
            unescape_html_entities=False,
            timeout=12.0,
            validator=self._has_results,
        )
        if not base_url or not html:
            return

        soup = BeautifulSoup(html, "html.parser")
        rows = []
        for art in soup.select("article.item"):
            a_tag = art.select_one('a[href*="/hash/"]')
            if not a_tag:
                continue
            href = (a_tag.get("href") or "").strip()
            hm = self._HASH_RE.search(href)
            if not hm:
                continue
            infohash = hm.group(1).lower()

            h4 = a_tag.select_one("h4")
            if h4:
                for lbl in h4.select("span.label"):
                    lbl.decompose()
                title = h4.get_text(" ", strip=True)
            else:
                title = a_tag.get_text(" ", strip=True)
            if not title:
                continue

            meta_p = a_tag.select_one("p")
            meta_txt = meta_p.get_text(" ", strip=True) if meta_p else a_tag.get_text(" ", strip=True)
            sm = self._SIZE_RE.search(meta_txt)
            size_str = nova_core.parse_size_str(sm.group(1)) if sm else "-1"

            pub_ts = -1
            time_el = a_tag.select_one("time[datetime]")
            if time_el:
                raw_dt = (time_el.get("datetime") or "").strip()
                try:
                    pub_ts = int(datetime.fromisoformat(raw_dt.replace("Z", "+00:00")).timestamp())
                except ValueError:
                    pub_ts = -1

            rows.append(
                {
                    "link": nova_core.build_magnet(infohash, title),
                    "name": title,
                    "size": size_str,
                    "seeds": -1,
                    "leech": -1,
                    "engine_url": base_url,
                    "desc_link": urllib.parse.urljoin(base_url, href),
                    "pub_date": pub_ts,
                }
            )
        nova_core.emit_batch(rows)
