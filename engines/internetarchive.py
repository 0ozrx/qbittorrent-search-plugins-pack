# VERSION: 2.1
# AUTHORS: Native qBittorrent standalone plugin (archive.org)

from datetime import datetime
import json
from urllib.parse import quote, unquote, urlencode

from helpers import download_file, retrieve_url
from novaprinter import prettyPrinter


class internetarchive:
    """qBittorrent search plugin for archive.org BitTorrent film & media archive."""

    url = "https://archive.org"
    name = "Internet Archive"
    supported_categories = {"all": "", "movies": "movies", "tv": "movies"}

    _DEFAULT_TRACKERS = (
        "&tr=http%3A%2F%2Fbt1.archive.org%3A6969%2Fannounce"
        "&tr=http%3A%2F%2Fbt2.archive.org%3A6969%2Fannounce"
        "&tr=udp%3A%2F%2Ftracker.opentrackr.org%3A1337%2Fannounce"
    )

    def download_torrent(self, info: str) -> None:
        if info.lower().startswith("magnet:?"):
            print(info + " " + info)
        else:
            print(download_file(info, referer=self.url))

    def search(self, what: str, cat: str = "all") -> None:
        query = unquote(what).strip()
        if not query:
            return

        q_expr = f'({query}) AND format:("Archive BitTorrent") AND mediatype:(movies)'
        params = urlencode(
            {
                "q": q_expr,
                "fl[]": ["identifier", "title", "mediatype", "item_size", "btih", "publicdate"],
                "rows": 100,
                "page": 1,
                "output": "json",
            },
            doseq=True,
        )
        raw = retrieve_url(
            f"{self.url}/advancedsearch.php?{params}",
            custom_headers={"Accept": "application/json"},
            unescape_html_entities=False,
        )
        if not raw:
            return
        try:
            data = json.loads(raw)
        except ValueError:
            return

        docs = ((data or {}).get("response") or {}).get("docs") or []
        for doc in docs:
            ident = (doc.get("identifier") or "").strip()
            if not ident:
                continue
            title = doc.get("title") or ident
            if isinstance(title, list):
                title = " ".join(str(x) for x in title)
            title = " ".join(str(title).split())

            enc_id = quote(ident, safe="")
            direct_tor = f"{self.url}/download/{enc_id}/{enc_id}_archive.torrent"
            btih = (doc.get("btih") or "").strip()
            link = (
                f"magnet:?xt=urn:btih:{btih}&dn={quote(title)}{self._DEFAULT_TRACKERS}"
                if btih
                else direct_tor
            )

            size_val = doc.get("item_size")
            try:
                size_bytes = int(size_val)
            except (TypeError, ValueError):
                size_bytes = -1

            pub_ts = -1
            raw_date = doc.get("publicdate")
            if isinstance(raw_date, str) and raw_date:
                try:
                    pub_ts = int(datetime.fromisoformat(raw_date.replace("Z", "+00:00")).timestamp())
                except ValueError:
                    pub_ts = -1

            prettyPrinter(
                {
                    "link": link,
                    "name": title,
                    "size": f"{size_bytes} B" if size_bytes > 0 else "-1",
                    "seeds": -1,
                    "leech": -1,
                    "engine_url": self.url,
                    "desc_link": f"{self.url}/details/{enc_id}",
                    "pub_date": pub_ts,
                }
            )
