# VERSION: 2.0
# AUTHORS: Native qBittorrent standalone plugin for showRSS XML feed

import email.utils
from urllib.parse import unquote
import xml.etree.ElementTree as ET

from helpers import download_file, retrieve_url
from novaprinter import prettyPrinter


class showrss:
    """qBittorrent search plugin for showRSS TV feed."""

    url = "https://showrss.info"
    name = "showRSS"
    supported_categories = {
        "all": "",
        "tv": "",
    }

    def download_torrent(self, info: str) -> None:
        if info.lower().startswith("magnet:?"):
            print(info + " " + info)
        else:
            print(download_file(info, referer=self.url))

    def search(self, what: str, cat: str = "all") -> None:
        terms = [t.lower() for t in unquote(what).split() if t]
        if not terms:
            return
        xml_text = retrieve_url(f"{self.url}/other/all.rss", unescape_html_entities=False)
        if not xml_text:
            return
        try:
            root = ET.fromstring(xml_text)
        except ET.ParseError:
            return

        for item in root.findall("./channel/item"):
            title = (
                item.findtext("{http://showrss.info/}raw_title")
                or item.findtext("title")
                or ""
            ).strip()
            link = (item.findtext("link") or "").strip()
            if not title or not link:
                continue
            low = title.lower()
            if not all(term in low for term in terms):
                continue

            pub_raw = (item.findtext("pubDate") or "").strip()
            try:
                pub_ts = int(email.utils.parsedate_to_datetime(pub_raw).timestamp()) if pub_raw else -1
            except (TypeError, ValueError):
                pub_ts = -1

            prettyPrinter(
                {
                    "link": link,
                    "name": title,
                    "size": "-1",
                    "seeds": -1,
                    "leech": -1,
                    "engine_url": self.url,
                    "desc_link": self.url,
                    "pub_date": pub_ts,
                }
            )
