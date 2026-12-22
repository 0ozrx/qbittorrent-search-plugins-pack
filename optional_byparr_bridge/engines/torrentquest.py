# VERSION: 1.1
# AUTHORS: LightDestory (https://github.com/LightDestory), updated HTML selectors

import re
from urllib.parse import quote, unquote

from cf_helper import retrieve_url
from novaprinter import prettyPrinter


class torrentquest:
    """qBittorrent search plugin for torrentquest.com."""

    url = "https://torrentquest.com/"
    name = "TorrentQuest"

    _ROW_RE = re.compile(r'<tr><td class="m">.*?</tr>', re.S)
    _MAGNET_RE = re.compile(r'href="(magnet:\?[^"]+)"')
    _TITLE_RE = re.compile(r'<td class="n"><a href="([^"]+)"[^>]*title="([^"]+)"', re.S)
    _SIZE_RE = re.compile(r'<td>([0-9,.]+\s*(?:TB|GB|MB|KB))</td>', re.I)
    _SEEDS_RE = re.compile(r'<td class="s">([0-9,]+)</td>')
    _LEECH_RE = re.compile(r'<td class="l">([0-9,]+)</td>')

    def download_torrent(self, info: str) -> None:
        unquoted_magnet = unquote(info)
        print(unquoted_magnet + " " + unquoted_magnet)

    def _parse_rows(self, html_text: str) -> int:
        count = 0
        for row in self._ROW_RE.findall(html_text):
            mag_m = self._MAGNET_RE.search(row)
            tit_m = self._TITLE_RE.search(row)
            if not mag_m or not tit_m:
                continue
            size_m = self._SIZE_RE.search(row)
            seeds_m = self._SEEDS_RE.search(row)
            leech_m = self._LEECH_RE.search(row)
            prettyPrinter(
                {
                    "link": quote(mag_m.group(1)),
                    "name": tit_m.group(2),
                    "size": size_m.group(1).replace(",", "") if size_m else "-1",
                    "seeds": seeds_m.group(1).replace(",", "") if seeds_m else "-1",
                    "leech": leech_m.group(1).replace(",", "") if leech_m else "-1",
                    "engine_url": self.url,
                    "desc_link": self.url.rstrip("/") + tit_m.group(1),
                }
            )
            count += 1
        return count

    def search(self, what: str, cat: str = "all") -> None:
        slug = unquote(what).strip().lower().replace(" ", "-")
        if not slug:
            return
        bucket = slug[0] if slug[0].isalpha() else "c"
        for current_page in range(1, 3):
            page_url = f"{self.url}{bucket}/{slug}/{current_page}/"
            html_text = re.sub(r"\s+", " ", retrieve_url(page_url)).strip()
            if not html_text or self._parse_rows(html_text) == 0:
                break
