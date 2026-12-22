# VERSION: 1.0
# AUTHORS: Custom Python 3.14 TLS 1.3 plugin for anibt.net (bypasses Win10 SChannel TLS 1.3 gap)

import email.utils
import xml.etree.ElementTree as ET
from urllib.parse import quote, unquote

from helpers import download_file, retrieve_url
from novaprinter import prettyPrinter


_DEFAULT_TRACKERS = (
    "&tr=http%3A%2F%2Fnyaa.tracker.wf%3A7777%2Fannounce"
    "&tr=udp%3A%2F%2Ftracker.opentrackr.org%3A1337%2Fannounce"
    "&tr=udp%3A%2F%2Fopen.stealth.si%3A80%2Fannounce"
    "&tr=udp%3A%2F%2Ftracker.torrent.eu.org%3A451%2Fannounce"
)


class anibt:
    """qBittorrent search plugin for anibt.net RSS feed."""

    url = "https://anibt.net"
    name = "Anibt"
    supported_categories = {
        "all": "rss/magnets.xml",
        "anime": "rss/magnets.xml",
        "books": "rss/other/manga.xml",
        "music": "rss/other/music.xml",
    }

    _NS_ANIBT = "{https://anibt.net/xmlns/rss/1.0/}"
    _NS_TORRENT = "{https://anibt.moe/xmlns/0.1/}"

    def download_torrent(self, info: str) -> None:
        if info.startswith("magnet:?"):
            print(info + " " + info)
        else:
            print(download_file(info))

    def search(self, what: str, cat: str = "all") -> None:
        query = quote(unquote(what).strip())
        feed_path = self.supported_categories.get(cat.lower(), "rss/magnets.xml")
        feed_url = f"{self.url}/{feed_path}?q={query}"
        xml_text = retrieve_url(feed_url, unescape_html_entities=False)
        if not xml_text:
            return
        try:
            root = ET.fromstring(xml_text)
        except ET.ParseError:
            return

        for item in root.findall("./channel/item"):
            title = (item.findtext("title") or "").strip()
            if not title:
                continue
            torrent_el = item.find(f"{self._NS_TORRENT}torrent")
            infohash = torrent_el.findtext("infohash") if torrent_el is not None else None
            if not infohash and torrent_el is not None:
                infohash = torrent_el.findtext(f"{self._NS_TORRENT}infohash")

            enclosure = item.find("enclosure")
            dl_url = enclosure.attrib.get("url", "") if enclosure is not None else ""
            if infohash:
                dl_link = f"magnet:?xt=urn:btih:{infohash}&dn={quote(title)}{_DEFAULT_TRACKERS}"
            elif dl_url:
                dl_link = dl_url
            else:
                continue

            size_txt = item.findtext(f"{self._NS_ANIBT}fileSize") or (
                enclosure.attrib.get("length", "") if enclosure is not None else ""
            )
            pub_raw = item.findtext("pubDate") or ""
            try:
                pub_ts = int(email.utils.parsedate_to_datetime(pub_raw).timestamp()) if pub_raw else -1
            except (TypeError, ValueError):
                pub_ts = -1

            prettyPrinter(
                {
                    "link": dl_link,
                    "name": title,
                    "size": f"{size_txt} B" if size_txt.isdigit() and int(size_txt) > 0 else "-1",
                    "seeds": -1,
                    "leech": -1,
                    "engine_url": self.url,
                    "desc_link": (item.findtext("link") or "").strip() or self.url,
                    "pub_date": pub_ts,
                }
            )
