# VERSION: 2.0
# AUTHORS: Native qBittorrent standalone plugin (NoNaMe Club)

import html
from html.parser import HTMLParser
from urllib.parse import unquote, urlencode, urljoin

from helpers import download_file, retrieve_url
from novaprinter import prettyPrinter


class nonameclub:
    """qBittorrent search plugin for nnmclub.to."""

    url = "https://nnmclub.to"
    name = "NoNaMe Club"
    supported_categories = {"all": "", "movies": "", "tv": ""}

    _MIRRORS = ("https://nnmclub.to", "https://nnm-club.name", "https://nnm-club.me")

    class _TableParser(HTMLParser):
        def __init__(self) -> None:
            super().__init__()
            self.in_row = False
            self.col = -1
            self.td_class = ""
            self.cells: list[str] = []
            self.title = ""
            self.det_href = ""
            self.dl_href = ""
            self.in_title = False
            self.in_u = False
            self.u_vals: dict[int, str] = {}
            self.seeds = "-1"
            self.leech = "-1"
            self.rows: list[tuple[str, str, str, str, str, str, int]] = []

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            attr_map = dict(attrs)
            cls = attr_map.get("class") or ""
            if tag == "tr" and any(c in cls.split() for c in ("prow1", "prow2")):
                self.in_row = True
                self.col = -1
                self.cells = []
                self.title = ""
                self.det_href = ""
                self.dl_href = ""
                self.u_vals = {}
                self.seeds = "-1"
                self.leech = "-1"
                return
            if not self.in_row:
                return
            if tag == "td":
                self.col += 1
                self.td_class = cls
                self.cells.append("")
            elif tag == "a":
                href = (attr_map.get("href") or "").strip()
                if "topictitle" in cls.split() and href:
                    self.det_href = href
                    self.in_title = True
                elif href.startswith("download.php?id=") and not self.dl_href:
                    self.dl_href = href
            elif tag == "u":
                self.in_u = True
                self.u_vals[self.col] = ""

        def handle_data(self, data: str) -> None:
            if not self.in_row:
                return
            if 0 <= self.col < len(self.cells):
                self.cells[self.col] += data
            if self.in_title:
                self.title += data
            if self.in_u:
                self.u_vals[self.col] = self.u_vals.get(self.col, "") + data
            t = data.strip()
            if t:
                if "seedmed" in self.td_class:
                    self.seeds = t
                elif "leechmed" in self.td_class:
                    self.leech = t

        def handle_endtag(self, tag: str) -> None:
            if tag == "a":
                self.in_title = False
            elif tag == "u":
                self.in_u = False
            elif tag == "td":
                self.td_class = ""
            elif tag == "tr" and self.in_row:
                self.in_row = False
                title_clean = html.unescape(" ".join(self.title.split()))
                if title_clean and self.dl_href:
                    raw_b = (self.u_vals.get(5, "")).replace(",", "").strip()
                    size_str = f"{raw_b} B" if raw_b.isdigit() else (self.cells[5].strip() if len(self.cells) > 5 else "-1")
                    raw_ts = self.u_vals.get(self.col, "").strip()
                    pub_ts = int(raw_ts) if raw_ts.isdigit() else -1
                    self.rows.append((self.dl_href, self.det_href, title_clean, size_str, self.seeds, self.leech, pub_ts))

    def download_torrent(self, info: str) -> None:
        print(download_file(info, referer=urljoin(info, "/forum/tracker.php")))

    def search(self, what: str, cat: str = "all") -> None:
        query = unquote(what).strip()
        if not query:
            return
        post_data = urlencode(
            {"nm": query.encode("windows-1251", "replace"), "o": "10", "s": "2"}
        ).encode("ascii")

        base_url = ""
        body = ""
        for cand in self._MIRRORS:
            resp = retrieve_url(
                f"{cand}/forum/tracker.php",
                request_data=post_data,
                unescape_html_entities=False,
            )
            if resp and "nnm" in resp.lower() and ("tracker.php" in resp or "prow1" in resp or "topictitle" in resp):
                base_url = cand
                body = resp
                break
        if not base_url or not body:
            return

        parser = self._TableParser()
        parser.feed(body)
        parser.close()
        for dl_href, det_href, title, size_str, seeds, leech, pub_ts in parser.rows:
            prettyPrinter(
                {
                    "link": urljoin(f"{base_url}/forum/", dl_href),
                    "name": title,
                    "size": size_str,
                    "seeds": seeds,
                    "leech": leech,
                    "engine_url": base_url,
                    "desc_link": urljoin(f"{base_url}/forum/", det_href),
                    "pub_date": pub_ts,
                }
            )
