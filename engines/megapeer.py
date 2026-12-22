# VERSION: 2.0
# AUTHORS: Native qBittorrent standalone plugin (MegaPeer)

from datetime import datetime
import html
from html.parser import HTMLParser
from urllib.parse import quote, unquote, urljoin

from helpers import download_file, retrieve_url
from novaprinter import prettyPrinter


class megapeer:
    """qBittorrent search plugin for megapeer.vip."""

    url = "https://megapeer.vip"
    name = "MegaPeer"
    supported_categories = {"all": "0", "movies": "79", "tv": "6"}

    _MIRRORS = ("https://megapeer.vip", "https://megapeer.org")

    class _TableParser(HTMLParser):
        def __init__(self) -> None:
            super().__init__()
            self.in_row = False
            self.col = -1
            self.cells: list[str] = []
            self.dl_href = ""
            self.det_href = ""
            self.title = ""
            self.in_title = False
            self.in_font = False
            self.fonts: list[str] = []
            self.rows: list[tuple[str, str, str, str, str, str, str]] = []

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            attr_map = dict(attrs)
            if tag == "tr" and "table_fon" in (attr_map.get("class") or ""):
                self.in_row = True
                self.col = -1
                self.cells = []
                self.dl_href = ""
                self.det_href = ""
                self.title = ""
                self.fonts = []
                return
            if not self.in_row:
                return
            if tag == "td":
                self.col += 1
                self.cells.append("")
            elif tag == "a":
                href = (attr_map.get("href") or "").strip()
                cls = attr_map.get("class") or ""
                if href.startswith("/download/") and not self.dl_href:
                    self.dl_href = href
                if "url" in cls.split() and href:
                    self.det_href = href
                    self.in_title = True
            elif tag == "font":
                self.in_font = True
                self.fonts.append("")

        def handle_data(self, data: str) -> None:
            if not self.in_row:
                return
            if 0 <= self.col < len(self.cells):
                self.cells[self.col] += data
            if self.in_title:
                self.title += data
            if self.in_font and self.fonts:
                self.fonts[-1] += data

        def handle_endtag(self, tag: str) -> None:
            if tag == "a":
                self.in_title = False
            elif tag == "font":
                self.in_font = False
            elif tag == "tr" and self.in_row:
                self.in_row = False
                title_clean = html.unescape(" ".join(self.title.split()))
                if self.dl_href and title_clean and len(self.cells) >= 2:
                    seeds = self.fonts[-2].strip() if len(self.fonts) >= 2 else "-1"
                    leech = self.fonts[-1].strip() if len(self.fonts) >= 2 else "-1"
                    self.rows.append(
                        (
                            self.dl_href,
                            self.det_href,
                            title_clean,
                            " ".join(self.cells[-2].split()) or "-1",
                            seeds or "-1",
                            leech or "-1",
                            " ".join(self.cells[0].split()),
                        )
                    )

    def download_torrent(self, info: str) -> None:
        print(download_file(info, referer=f"{self.url}/browse.php"))

    def search(self, what: str, cat: str = "all") -> None:
        query = unquote(what).strip()
        if not query:
            return
        q_enc = quote(query.encode("windows-1251", "replace"))
        rel = f"browse.php?search={q_enc}&cat=0&stype=0&sort=0&ascdesc=0"

        base_url = ""
        body = ""
        for cand in self._MIRRORS:
            resp = retrieve_url(f"{cand}/{rel}", unescape_html_entities=False)
            if resp and "megapeer" in resp.lower() and ("table_fon" in resp or "browse.php" in resp):
                base_url = cand
                body = resp
                break
        if not base_url or not body:
            return

        parser = self._TableParser()
        parser.feed(body)
        parser.close()
        for dl_href, det_href, title, size_str, seeds, leech, raw_dt in parser.rows:
            pub_ts = -1
            for fmt in ("%d.%m.%y", "%d.%m.%Y", "%Y-%m-%d"):
                try:
                    pub_ts = int(datetime.strptime(raw_dt, fmt).timestamp())
                    break
                except ValueError:
                    continue
            prettyPrinter(
                {
                    "link": urljoin(base_url, dl_href),
                    "name": title,
                    "size": size_str,
                    "seeds": seeds,
                    "leech": leech,
                    "engine_url": base_url,
                    "desc_link": urljoin(base_url, det_href),
                    "pub_date": pub_ts,
                }
            )
