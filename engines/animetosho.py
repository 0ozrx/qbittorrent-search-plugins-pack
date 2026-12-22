# VERSION: 1.0
# AUTHORS: Custom direct plugin for animetosho.net (avoids feed API Cloudflare loop)

import datetime
import html
import re
from urllib.parse import quote, unquote

from helpers import retrieve_url
from novaprinter import prettyPrinter


class animetosho:
    """qBittorrent search plugin for animetosho.net HTML search."""

    url = "https://animetosho.net"
    name = "Anime Tosho"
    supported_categories = {
        "all": "",
        "anime": "",
    }

    _ENTRY_SPLIT = re.compile(r'<div class="home_list_entry\b')
    _DATE_RE = re.compile(r'<div class="date" title="([^"]+)">')
    _SIZE_BYTES_RE = re.compile(r'<div class="size" title="Total file size:\s*(\d+)\s*bytes">')
    _SIZE_TEXT_RE = re.compile(r'<div class="size"[^>]*>([^<]+)</div>')
    _LINK_TITLE_RE = re.compile(r'<div class="link"><a href="(/view/\d+)"[^>]*>(.*?)</a></div>', re.S)
    _MAGNET_RE = re.compile(r'href="(magnet:\?xt=[^"]+)"')
    _TORRENT_RE = re.compile(r'href="(/download/\d+/torrent)"')
    _SWARM_RE = re.compile(r'title="Seeders:\s*(\d+)\s*/\s*Leechers:\s*(\d+)"')

    def download_torrent(self, info: str) -> None:
        print(info + " " + info)

    @staticmethod
    def _parse_date(raw: str) -> int:
        try:
            return int(datetime.datetime.strptime(raw.strip(), "%d/%m/%Y %H:%M").timestamp())
        except ValueError:
            return -1

    def search(self, what: str, cat: str = "all") -> None:
        query = quote(unquote(what).strip())
        for page in (1, 2):
            page_url = f"{self.url}/search?q={query}&page={page}"
            webpage = retrieve_url(page_url)
            if not webpage:
                break
            entries = self._ENTRY_SPLIT.split(webpage)
            parsed = 0
            for entry in entries[1:]:
                link_m = self._LINK_TITLE_RE.search(entry)
                if not link_m:
                    continue
                magnet_m = self._MAGNET_RE.search(entry)
                torrent_m = self._TORRENT_RE.search(entry)
                dl_link = (
                    html.unescape(magnet_m.group(1))
                    if magnet_m
                    else (self.url + torrent_m.group(1) if torrent_m else "")
                )
                if not dl_link:
                    continue

                size_bytes_m = self._SIZE_BYTES_RE.search(entry)
                size_text_m = self._SIZE_TEXT_RE.search(entry)
                size_str = (
                    f"{size_bytes_m.group(1)} B"
                    if size_bytes_m
                    else (size_text_m.group(1).strip() if size_text_m else "-1")
                )

                swarm_m = self._SWARM_RE.search(entry)
                date_m = self._DATE_RE.search(entry)
                clean_title = html.unescape(re.sub(r"<[^>]+>", "", link_m.group(2)).strip())

                prettyPrinter(
                    {
                        "link": dl_link,
                        "name": clean_title,
                        "size": size_str,
                        "seeds": int(swarm_m.group(1)) if swarm_m else -1,
                        "leech": int(swarm_m.group(2)) if swarm_m else -1,
                        "engine_url": self.url,
                        "desc_link": self.url + link_m.group(1),
                        "pub_date": self._parse_date(date_m.group(1)) if date_m else -1,
                    }
                )
                parsed += 1
            if parsed < 75:
                break
