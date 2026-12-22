# VERSION: 2.1
# AUTHORS: Native qBittorrent standalone plugin (api.knaben.org)

from datetime import datetime
import json
from urllib.parse import quote, unquote

from helpers import download_file, retrieve_url
from novaprinter import prettyPrinter


class knaben:
    """qBittorrent search plugin for knaben.org JSON API."""

    url = "https://knaben.org"
    name = "Knaben"
    supported_categories = {"all": "", "movies": "3000000", "tv": "2000000"}

    _API_URL = "https://api.knaben.org/v1"
    _DEFAULT_TRACKERS = (
        "&tr=udp%3A%2F%2Ftracker.opentrackr.org%3A1337%2Fannounce"
        "&tr=udp%3A%2F%2Fopen.stealth.si%3A80%2Fannounce"
        "&tr=udp%3A%2F%2Ftracker.torrent.eu.org%3A451%2Fannounce"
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

        payload: dict[str, object] = {
            "query": query,
            "size": 100,
            "order_by": "seeders",
            "hide_unsafe": False,
        }
        cat_id = self.supported_categories.get(cat.lower(), "")
        if cat_id:
            payload["categories"] = [int(cat_id)]

        raw = retrieve_url(
            self._API_URL,
            custom_headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            request_data=json.dumps(payload).encode("utf-8"),
            unescape_html_entities=False,
        )
        if not raw:
            return
        try:
            data = json.loads(raw)
        except ValueError:
            return
        if not isinstance(data, dict):
            return

        for hit in data.get("hits") or []:
            if not isinstance(hit, dict):
                continue
            title = (hit.get("title") or "").strip()
            if not title:
                continue

            infohash = (hit.get("hash") or "").strip()
            link = (hit.get("magnetUrl") or hit.get("link") or "").strip()
            if not link and infohash:
                link = f"magnet:?xt=urn:btih:{infohash}&dn={quote(title)}{self._DEFAULT_TRACKERS}"
            if not link:
                continue

            size_bytes = hit.get("bytes")
            size_val = f"{int(size_bytes)} B" if isinstance(size_bytes, (int, float)) and size_bytes > 0 else "-1"
            seeds = int(hit.get("seeders") or 0)
            total_peers = int(hit.get("peers") or 0)
            leech = max(0, total_peers - seeds) if total_peers >= seeds else total_peers

            pub_ts = -1
            raw_date = hit.get("date")
            if isinstance(raw_date, str) and raw_date:
                try:
                    pub_ts = int(datetime.fromisoformat(raw_date.replace("Z", "+00:00")).timestamp())
                except ValueError:
                    pub_ts = -1

            prettyPrinter(
                {
                    "link": link,
                    "name": title,
                    "size": size_val,
                    "seeds": seeds,
                    "leech": leech,
                    "engine_url": self.url,
                    "desc_link": hit.get("details") or self.url,
                    "pub_date": pub_ts,
                }
            )
