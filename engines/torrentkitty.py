# VERSION: 2.2
# AUTHORS: Native qBittorrent standalone plugin (torrentkitty)

from datetime import datetime
import html
from html.parser import HTMLParser
from urllib.parse import quote, unquote, urljoin

from helpers import retrieve_url
from novaprinter import prettyPrinter


class torrentkitty:
    """qBittorrent search plugin for TorrentKitty."""

    url = "https://www.torrentkitty.tv"
    name = "TorrentKitty"
    supported_categories = {"all": ""}

    _MIRRORS = (
        "https://www.torrentkitty.tv",
        "https://www.torrentkitty.cam",
        "https://www.torrentkitty.ink",
        "https://www.torrentkitty.io",
        "https://www.torrentkitty.vip",
        "https://www.torrentkitty.app",
    )

    class _TableParser(HTMLParser):
        def __init__(self, base_url: str) -> None:
            super().__init__()
            self.base_url = base_url
            self.in_table = False
            self.in_row = False
            self.td_class = ""
            self.row: dict[str, str] = {}
            self.items: list[dict[str, str]] = []

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            attr_map = dict(attrs)
            if tag == "table" and attr_map.get("id") == "archiveResult":
                self.in_table = True
                return
            if not self.in_table:
                return
            if tag == "tr":
                self.in_row = True
                self.row = {}
                return
            if not self.in_row:
                return
            if tag == "td":
                self.td_class = attr_map.get("class") or ""
            elif tag == "a" and "action" in self.td_class and attr_map.get("href"):
                href = (attr_map["href"] or "").strip()
                if href.startswith("magnet:?"):
                    self.row["link"] = href
                elif href.startswith("/information/"):
                    self.row["desc_link"] = urljoin(self.base_url, href)

        def handle_data(self, data: str) -> None:
            if not self.in_row:
                return
            text = data.strip()
            if not text:
                return
            if "name" in self.td_class:
                self.row["name"] = (self.row.get("name", "") + " " + text).strip()
            elif "size" in self.td_class:
                self.row["size"] = (self.row.get("size", "") + " " + text).strip()
            elif "date" in self.td_class:
                self.row["date"] = text

        def handle_endtag(self, tag: str) -> None:
            if tag == "td":
                self.td_class = ""
            elif tag == "tr" and self.in_row:
                self.in_row = False
                if self.row.get("name") and self.row.get("link"):
                    self.items.append(self.row)
            elif tag == "table" and self.in_table:
                self.in_table = False

    def download_torrent(self, info: str) -> None:
        print(info + " " + info)

    def _emit_page(self, base_url: str, body: str) -> int:
        parser = self._TableParser(base_url)
        parser.feed(body)
        parser.close()
        for row in parser.items:
            pub_ts = -1
            raw_dt = row.get("date", "")
            if raw_dt:
                try:
                    pub_ts = int(datetime.strptime(raw_dt, "%Y-%m-%d").timestamp())
                except ValueError:
                    pub_ts = -1
            prettyPrinter(
                {
                    "link": row["link"],
                    "name": html.unescape(row["name"]),
                    "size": row.get("size", "-1"),
                    "seeds": -1,
                    "leech": -1,
                    "engine_url": base_url,
                    "desc_link": row.get("desc_link") or base_url,
                    "pub_date": pub_ts,
                }
            )
        return len(parser.items)

    def search(self, what: str, cat: str = "all") -> None:
        query = unquote(what).strip()
        if not query:
            return
        q_enc = quote(query)

        base_url = ""
        first_html = ""
        for cand in self._MIRRORS:
            body = retrieve_url(f"{cand}/search/{q_enc}/", unescape_html_entities=False)
            if body and ("archiveResult" in body or "No result" in body):
                base_url = cand
                first_html = body
                break
        if not base_url or not first_html:
            return

        if self._emit_page(base_url, first_html) >= 20:
            body2 = retrieve_url(f"{base_url}/search/{q_enc}/2", unescape_html_entities=False)
            if body2:
                self._emit_page(base_url, body2)
