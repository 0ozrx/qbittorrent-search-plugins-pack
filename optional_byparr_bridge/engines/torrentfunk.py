# VERSION: 2.0
# AUTHORS: mauricci, updated for tf-torrentlist layout + cf_helper

from datetime import datetime
import html
import re

from cf_helper import download_file, retrieve_url
from novaprinter import prettyPrinter


class torrentfunk:
    """qBittorrent search plugin for torrentfunk2.com."""

    url = "https://www.torrentfunk2.com"
    name = "TorrentFunk"
    supported_categories = {
        "all": "all",
        "movies": "movie",
        "tv": "television",
        "music": "music",
        "games": "games",
        "anime": "anime",
        "software": "software",
    }

    _ROW_RE = re.compile(r'<tr class="tfr">.*?</tr>', re.S)
    _NAME_RE = re.compile(r'<a class="tfr-name"[^>]*href="(/torrent/[^"]+)"[^>]*>(.*?)</a>', re.S)
    _DATE_RE = re.compile(r'datetime="(\d{4}-\d{2}-\d{2})"')
    _SIZE_RE = re.compile(r'<td class="tfr-size">([^<]+)</td>')
    _SEEDS_RE = re.compile(r'title="Seeds"[^>]*>(?:<em>.*?</em>)?\s*([0-9,]+)', re.S)
    _LEECH_RE = re.compile(r'title="Peers"[^>]*>(?:<em>.*?</em>)?\s*([0-9,]+)', re.S)

    def download_torrent(self, info: str) -> None:
        page_html = retrieve_url(info)
        mag_m = re.search(r'(magnet:\?[^"\']+)', page_html)
        if mag_m:
            print(f"{html.unescape(mag_m.group(1))} {info}")
            return
        tor_m = re.search(r'href="(/tor/[^"\']+)"', page_html)
        if tor_m:
            print(download_file(self.url + tor_m.group(1)))

    def search(self, what: str, cat: str = "all") -> None:
        curr_cat = self.supported_categories.get(cat.lower(), "all")
        slug = what.replace("%20", "-")
        page_url = f"{self.url}/{curr_cat}/torrents/{slug}.html?sort=seed&o=desc&i=250"
        page_html = retrieve_url(page_url)
        if not page_html:
            return

        for row in self._ROW_RE.findall(page_html):
            if "Sponsored" in row:
                continue
            name_m = self._NAME_RE.search(row)
            if not name_m:
                continue
            clean_name = html.unescape(re.sub(r"<[^>]+>", "", name_m.group(2)).strip())
            desc_link = self.url + name_m.group(1)
            size_m = self._SIZE_RE.search(row)
            seeds_m = self._SEEDS_RE.search(row)
            leech_m = self._LEECH_RE.search(row)
            date_m = self._DATE_RE.search(row)

            pub_ts = -1
            if date_m:
                try:
                    pub_ts = int(datetime.strptime(date_m.group(1), "%Y-%m-%d").timestamp())
                except ValueError:
                    pub_ts = -1

            prettyPrinter(
                {
                    "link": desc_link,
                    "name": clean_name,
                    "size": size_m.group(1).strip() if size_m else "-1",
                    "seeds": seeds_m.group(1).replace(",", "") if seeds_m else "-1",
                    "leech": leech_m.group(1).replace(",", "") if leech_m else "-1",
                    "engine_url": self.url,
                    "desc_link": desc_link,
                    "pub_date": pub_ts,
                }
            )
