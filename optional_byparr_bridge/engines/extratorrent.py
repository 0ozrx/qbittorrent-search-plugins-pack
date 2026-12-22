# VERSION: 2.1
# AUTHORS: Native qBittorrent Engine (nova_core)

import sys
import os
import urllib.parse

from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import nova_core


class extratorrent:
    url = "https://extratorrent.st"
    name = "ExtraTorrent"
    supported_categories = {"all": "", "movies": "4", "tv": "8"}

    _MIRRORS = (
        "https://extratorrent.st",
        "https://extratorrent.ninjaproxy1.com",
        "https://extratorrent.proxyninja.org",
    )

    def _is_valid(self, body: str) -> bool:
        return "ExtraTorrent" in body or 'class="tl' in body

    def download_torrent(self, info: str) -> None:
        print(nova_core.download_magnet_or_cache(info))

    def search(self, what, cat="all"):
        query = urllib.parse.unquote(what).strip()
        if not query:
            return
        dots_q = urllib.parse.quote(query.replace(" ", "."))
        cat_param = self.supported_categories.get(cat, "")
        cat_qs = f"&cid={cat_param}" if cat_param else ""
        rel = f"search/?srt=added&order=desc&search={dots_q}&new=1&x=0&y=0{cat_qs}"

        base_url, html = nova_core.fetch_with_mirrors(
            "extratorrent",
            self._MIRRORS,
            rel,
            unescape_html_entities=False,
            timeout=14.0,
            validator=self._is_valid,
        )
        if not base_url or not html:
            return

        soup = BeautifulSoup(html, "html.parser")
        rows = []
        for tr in soup.select('tr[class^="tl"]'):
            mag_a = tr.select_one('a[href^="magnet:?"]')
            det_a = tr.select_one('a[href^="/torrent/"]')
            if not mag_a or not det_a:
                continue

            link = (mag_a.get("href") or "").strip()
            title = det_a.get_text(" ", strip=True)
            if not title:
                continue
            desc_link = urllib.parse.urljoin(base_url, det_a.get("href") or "")

            tds = tr.select("td")
            size_str = nova_core.parse_size_str(tds[3].get_text(" ", strip=True)) if len(tds) > 3 else "-1"
            seeds = tds[4].get_text(strip=True) if len(tds) > 4 else -1
            leech = tds[5].get_text(strip=True) if len(tds) > 5 else -1

            rows.append(
                {
                    "link": link,
                    "name": title,
                    "size": size_str,
                    "seeds": seeds,
                    "leech": leech,
                    "engine_url": base_url,
                    "desc_link": desc_link,
                }
            )
        nova_core.emit_batch(rows)
