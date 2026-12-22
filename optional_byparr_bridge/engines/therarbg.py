# VERSION: 2.0
# AUTHORS: Native nova3 plugin using TheRARBG JSON API + nova_core mirrors

import json
import re
from urllib.parse import quote, unquote

from nova_core import build_magnet, download_magnet_or_cache, emit_batch, fetch_with_mirrors


class therarbg:
    """qBittorrent search plugin for TheRARBG JSON API with automatic mirror failover."""

    url = "https://therarbg.to"
    name = "TheRARBG"
    mirrors = (
        "https://therarbg.to",
        "https://therarbg.com",
        "https://rarbg.ninjaproxy1.com",
        "https://rarbg.proxyninja.org",
        "https://rarbg.torrentbay.st",
    )
    supported_categories = {
        "all": "",
        "movies": "Movies",
        "tv": "TV",
        "anime": "Anime",
        "music": "Music",
        "games": "Games",
        "software": "Apps",
        "books": "Books",
    }

    def download_torrent(self, info: str) -> None:
        print(download_magnet_or_cache(info))

    def search(self, what: str, cat: str = "all") -> None:
        cleaned_words = re.sub(r"\W+", " ", unquote(what)).strip()
        if not cleaned_words:
            return
        cat_name = self.supported_categories.get(cat.lower(), "")
        cat_seg = f":category:{cat_name}" if cat_name else ""
        rel_path = f"/get-posts/order:-se{cat_seg}:keywords:{quote(cleaned_words)}:paginate_by:100:format:json/"

        base_url, body = fetch_with_mirrors(
            "therarbg",
            self.mirrors,
            rel_path,
            custom_headers={"Accept": "application/json"},
            validator=lambda txt: '"results"' in txt,
        )
        if not body:
            return
        try:
            payload = json.loads(body)
        except ValueError:
            return

        terms = [t.lower() for t in cleaned_words.split() if t]
        rows = []
        for row in payload.get("results") or []:
            title = str(row.get("n") or "").strip()
            infohash = str(row.get("h") or "").strip()
            pk = str(row.get("pk") or "").strip()
            if not title or not infohash:
                continue
            low = title.lower()
            if not all(term in low for term in terms):
                continue

            slug = re.sub(r"\s+", "-", title.lower())
            desc_link = f"{base_url}/post-detail/{pk}/{quote(slug)}/" if pk else base_url
            rows.append(
                {
                    "link": build_magnet(infohash, title),
                    "name": title,
                    "size": row.get("s") or -1,
                    "seeds": row.get("se"),
                    "leech": row.get("le"),
                    "engine_url": self.url,
                    "desc_link": desc_link,
                    "pub_date": row.get("a"),
                }
            )
        emit_batch(rows)
