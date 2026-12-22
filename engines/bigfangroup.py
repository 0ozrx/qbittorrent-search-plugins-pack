# VERSION: 2.0
# AUTHORS: Native qBittorrent standalone plugin (BigFANGroup)

import html
from html.parser import HTMLParser
from urllib.parse import quote, unquote, urljoin

from helpers import download_file, retrieve_url
from novaprinter import prettyPrinter


class bigfangroup:
    """qBittorrent search plugin for bigfangroup.org."""

    url = "https://bigfangroup.org"
    name = "BigFANGroup"
    supported_categories = {"all": "0", "movies": "0", "tv": "0"}

    _MIRRORS = ("https://bigfangroup.org", "https://www.freebfg.org")

    class _TableParser(HTMLParser):
        def __init__(self) -> None:
            super().__init__()
            self.in_row = False
            self.col = -1
            self.cells: list[str] = []
            self.det_href = ""
            self.title = ""
            self.in_det = False
            self.rows: list[tuple[str, str, str, str, str]] = []

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            attr_map = dict(attrs)
            if tag == "tr":
                self.in_row = True
                self.col = -1
                self.cells = []
                self.det_href = ""
                self.title = ""
                self.in_det = False
            elif self.in_row and tag == "td":
                self.col += 1
                self.cells.append("")
            elif self.in_row and tag == "a":
                href = (attr_map.get("href") or "").strip()
                if href.startswith("details.php?id=") and not self.det_href:
                    self.det_href = href
                    self.in_det = True

        def handle_data(self, data: str) -> None:
            if not self.in_row:
                return
            if 0 <= self.col < len(self.cells):
                self.cells[self.col] += data
            if self.in_det:
                self.title += data

        def handle_endtag(self, tag: str) -> None:
            if tag == "a":
                self.in_det = False
            elif tag == "tr" and self.in_row:
                self.in_row = False
                title_clean = html.unescape(" ".join(self.title.split()))
                if self.det_href and title_clean and len(self.cells) > 7:
                    self.rows.append(
                        (
                            self.det_href,
                            title_clean,
                            " ".join(self.cells[5].split()) or "-1",
                            self.cells[6].strip() or "-1",
                            self.cells[7].strip() or "-1",
                        )
                    )

    def download_torrent(self, info: str) -> None:
        print(download_file(info, referer=f"{self.url}/browse.php"))

    def search(self, what: str, cat: str = "all") -> None:
        query = unquote(what).strip()
        if not query:
            return
        q_enc = quote(query.encode("windows-1251", "replace"))
        rel = f"browse.php?ajax=1&search={q_enc}&cat=0&incldead=1&year=0&format=0"

        base_url = ""
        body = ""
        for cand in self._MIRRORS:
            resp = retrieve_url(f"{cand}/{rel}", unescape_html_entities=False)
            if resp and ("highlighted" in resp or "details.php" in resp or "bigfangroup" in resp.lower()):
                base_url = cand
                body = resp
                break
        if not base_url or not body:
            return

        parser = self._TableParser()
        parser.feed(body)
        parser.close()
        for det_href, title, size_str, seeds, leech in parser.rows:
            dl_href = det_href.replace("details.php", "download.php", 1)
            prettyPrinter(
                {
                    "link": urljoin(f"{base_url}/", dl_href),
                    "name": title,
                    "size": size_str,
                    "seeds": seeds,
                    "leech": leech,
                    "engine_url": base_url,
                    "desc_link": urljoin(f"{base_url}/", det_href),
                }
            )
