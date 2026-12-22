# VERSION: 1.0
# AUTHORS: custom for qBittorrent

# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#
#    * Redistributions of source code must retain the above copyright notice,
#      this list of conditions and the following disclaimer.
#    * Redistributions in binary form must reproduce the above copyright
#      notice, this list of conditions and the following disclaimer in the
#      documentation and/or other materials provided with the distribution.
#    * Neither the name of the author nor the names of its contributors may be
#      used to endorse or promote products derived from this software without
#      specific prior written permission.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
# ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT OWNER OR CONTRIBUTORS BE
# LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR
# CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
# SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
# INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
# CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
# ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
# POSSIBILITY OF SUCH DAMAGE.

import json
import re
from typing import Any
from urllib.parse import quote, urlencode

from helpers import retrieve_url
from novaprinter import prettyPrinter


class theblackholebay:
    """qBittorrent search plugin for theblackholebay.lol."""

    url = "https://theblackholebay.lol"
    name = "The Black Hole Bay"
    supported_categories = {
        "all": "0",
        "movies": "200",
        "tv": "200",
        "music": "100",
        "software": "300",
        "games": "400",
        "books": "601",
    }

    _BOOK_HINT_RE = re.compile(r"epub|pdf|ebook|e-book|comic|manga|book", re.IGNORECASE)
    _INFOHASH_RE = re.compile(r"^[A-Za-z0-9]{32,40}$")
    _TV_SUBCATS = {205, 208}

    @staticmethod
    def _to_int(value: Any, default: int = -1) -> int:
        if isinstance(value, bool):
            return default
        if isinstance(value, (int, float)):
            return int(value)
        if isinstance(value, str):
            text = value.strip()
            if text.isdigit():
                return int(text)
        return default

    @classmethod
    def _matches_category(cls, item: dict[str, Any], cat: str) -> bool:
        code = cls._to_int(item.get("category"), 0)
        if cat == "all":
            return not (500 <= code < 600)
        if cat == "movies":
            return 200 <= code < 300 and code not in cls._TV_SUBCATS
        if cat == "tv":
            return code in (200, 205, 208, 212)
        if cat == "music":
            return 100 <= code < 200
        if cat == "software":
            return 300 <= code < 400
        if cat == "games":
            return 400 <= code < 500
        if cat == "books":
            if code in (601, 602):
                return True
            if 600 <= code < 700:
                return bool(cls._BOOK_HINT_RE.search(str(item.get("name") or "")))
            return False
        return True

    @classmethod
    def _resolve_size(cls, item: dict[str, Any]) -> str:
        size_bytes = cls._to_int(item.get("size"), -1)
        if size_bytes >= 0:
            return f"{size_bytes} B"
        label = str(item.get("sizeLabel") or "").strip()
        return label if label else "-1"

    @classmethod
    def _build_link(cls, item: dict[str, Any], name: str) -> str:
        magnet = str(item.get("magnet") or "").strip()
        if magnet.lower().startswith("magnet:"):
            return magnet
        info_hash = str(item.get("info_hash") or "").strip()
        if cls._INFOHASH_RE.match(info_hash):
            return f"magnet:?xt=urn:btih:{info_hash}&{urlencode({'dn': name})}"
        return ""

    def download_torrent(self, info: str) -> None:
        print(info + ' ' + info)

    def search(self, what: str, cat: str = "all") -> None:
        query = what.strip()
        if not query:
            return
        if " " in query:
            query = quote(query)

        cat_code = self.supported_categories.get(cat, "0")
        search_url = f"{self.url}/api/search?q={query}&category={cat_code}&page=0"
        raw = retrieve_url(
            search_url,
            custom_headers={"Accept": "application/json, text/plain, */*"},
            unescape_html_entities=False,
        )
        if not raw:
            return

        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            return

        results = payload.get("results") if isinstance(payload, dict) else None
        if not isinstance(results, list):
            return

        seen_keys: set[str] = set()
        for item in results:
            if not isinstance(item, dict):
                continue
            if not self._matches_category(item, cat):
                continue

            name = str(item.get("name") or "").strip()
            if not name:
                continue

            link = self._build_link(item, name)
            if not link:
                continue

            info_hash = str(item.get("info_hash") or "").strip().upper()
            dedup_key = info_hash if info_hash else link
            if dedup_key in seen_keys:
                continue
            seen_keys.add(dedup_key)

            seeds = self._to_int(item.get("seeders"), -1)
            leech = self._to_int(item.get("leechers"), -1)
            pub_date = self._to_int(item.get("added"), -1)
            if pub_date > 10**11:
                pub_date //= 1000

            item_id = str(item.get("id") or "").strip()
            desc_link = f"{self.url}/torrent.html?id={quote(item_id)}" if item_id else self.url

            prettyPrinter({
                "link": link,
                "name": name,
                "size": self._resolve_size(item),
                "seeds": seeds,
                "leech": leech,
                "engine_url": self.url,
                "desc_link": desc_link,
                "pub_date": pub_date,
            })
