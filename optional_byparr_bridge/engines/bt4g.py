# VERSION: 2.0
# AUTHORS: LightDestory (https://github.com/LightDestory), updated for notion-list-item layout

from datetime import datetime
import html
import re
from urllib.parse import quote, unquote

from cf_helper import retrieve_url
from novaprinter import prettyPrinter


class bt4g:
    """qBittorrent search plugin for bt4gprx.com."""

    url = "https://bt4gprx.com/"
    name = "BT4G"
    supported_categories = {
        "all": "",
        "movies": "movie",
        "music": "audio",
        "books": "doc",
        "software": "app",
    }

    _ITEM_SPLIT = re.compile(r'<div class="notion-list-item">')
    _TITLE_RE = re.compile(r'<a[^>]*title="([^"]+)"[^>]*href="(/magnet/[^"]+)"', re.S)
    _DATE_RE = re.compile(r'Creation Time:\s*(\d{4}-\d{2}-\d{2})')
    _SIZE_RE = re.compile(r'Total Size:\s*<b[^>]*>([0-9,.]+\s*(?:TB|GB|MB|KB))</b>', re.I)
    _SEEDS_RE = re.compile(r'class="notion-seeders"[^>]*>([0-9,]+)<')
    _LEECH_RE = re.compile(r'class="notion-leechers"[^>]*>([0-9,]+)<')

    def download_torrent(self, info: str) -> None:
        page_html = retrieve_url(unquote(info))
        magnet_match = re.search(r'(magnet:\?[^"\']+)', page_html)
        if magnet_match:
            print(f"{html.unescape(magnet_match.group(1))} {info}")

    def _parse_page(self, page_html: str) -> int:
        chunks = self._ITEM_SPLIT.split(page_html)
        count = 0
        for block in chunks[1:]:
            title_m = self._TITLE_RE.search(block)
            if not title_m:
                continue
            date_m = self._DATE_RE.search(block)
            size_m = self._SIZE_RE.search(block)
            seeds_m = self._SEEDS_RE.search(block)
            leech_m = self._LEECH_RE.search(block)

            pub_ts = -1
            if date_m:
                try:
                    pub_ts = int(datetime.strptime(date_m.group(1), "%Y-%m-%d").timestamp())
                except ValueError:
                    pub_ts = -1

            desc_link = f"{self.url.rstrip('/')}{title_m.group(2)}"
            prettyPrinter(
                {
                    "link": quote(desc_link),
                    "name": html.unescape(title_m.group(1)),
                    "size": size_m.group(1).replace(",", "") if size_m else "-1",
                    "seeds": seeds_m.group(1).replace(",", "") if seeds_m else "-1",
                    "leech": leech_m.group(1).replace(",", "") if leech_m else "-1",
                    "engine_url": self.url,
                    "desc_link": desc_link,
                    "pub_date": pub_ts,
                }
            )
            count += 1
        return count

    def search(self, what: str, cat: str = "all") -> None:
        cat_slug = self.supported_categories.get(cat.lower(), "")
        cat_param = f"&category={cat_slug}" if cat_slug else ""
        for current_page in range(1, 3):
            page_url = f"{self.url}search?q={what}{cat_param}&p={current_page}"
            html_text = retrieve_url(page_url)
            if not html_text or self._parse_page(html_text) == 0:
                break
