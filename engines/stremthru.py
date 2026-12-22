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

from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
import json
import re
from typing import Any, Optional
from urllib.parse import quote, unquote_plus, urlencode
import xml.etree.ElementTree as ET

from helpers import retrieve_url
from novaprinter import prettyPrinter


class stremthru:
    """qBittorrent search plugin for StremThru Torz Torznab + Cinemeta IMDb lookup."""

    url = "https://stremthru.13377001.xyz"
    name = "StremThru Torz"
    supported_categories = {
        "all": "all",
        "movies": "movie",
        "tv": "series",
    }

    _TORZNAB_API = "https://stremthru.13377001.xyz/v0/torznab/api"
    _CINEMETA_BASE = "https://v3-cinemeta.strem.io/catalog"
    _TORZNAB_NS = "{http://torznab.com/schemas/2015/feed}"
    _SE_EP_RE = re.compile(r"\bS(\d{1,2})(?:E(\d{1,3}))?\b", re.IGNORECASE)
    _YEAR_RE = re.compile(r"\b((?:19\d{2}|20[0-2]\d))\b")
    _HASH_RE = re.compile(r"^[A-Fa-f0-9]{40}$|^[A-Za-z2-7]{32}$")

    @staticmethod
    def _clean_space(text: str) -> str:
        return " ".join(text.replace("|", " ").split())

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

    @staticmethod
    def _parse_pub_date(raw_date: Optional[str]) -> int:
        if not raw_date:
            return -1
        try:
            dt = parsedate_to_datetime(raw_date.strip())
            return int(dt.timestamp())
        except Exception:
            return -1

    @classmethod
    def _parse_query_parts(cls, raw_query: str) -> tuple[str, str, Optional[str], Optional[str], Optional[str]]:
        text = cls._clean_space(unquote_plus(raw_query))
        season: Optional[str] = None
        episode: Optional[str] = None
        year: Optional[str] = None

        se_match = cls._SE_EP_RE.search(text)
        if se_match:
            season = str(int(se_match.group(1)))
            if se_match.group(2):
                episode = str(int(se_match.group(2)))
            text = cls._clean_space(cls._SE_EP_RE.sub(" ", text))

        full_title = text
        years = cls._YEAR_RE.findall(text)
        if years:
            # Prefer trailing release year if the title itself doesn't rely exclusively on it
            candidate = years[-1]
            stripped = cls._clean_space(re.sub(rf"\b{candidate}\b", " ", text, count=1))
            if stripped:
                year = candidate
                text = stripped

        return text, full_title, year, season, episode

    @classmethod
    def _search_cinemeta(cls, title: str, media_type: str) -> list[dict[str, Any]]:
        url = f"{cls._CINEMETA_BASE}/{media_type}/top/search={quote(title)}.json"
        raw = retrieve_url(url, custom_headers={"Accept": "application/json"}, unescape_html_entities=False)
        if not raw:
            return []
        try:
            metas = json.loads(raw).get("metas") or []
            return metas if isinstance(metas, list) else []
        except json.JSONDecodeError:
            return []

    @classmethod
    def _lookup_imdb_ids(cls, title: str, full_title: str, year: Optional[str], media_type: str) -> list[str]:
        if not title:
            return []
        metas = cls._search_cinemeta(title, media_type)

        norm_target = re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()
        norm_full = re.sub(r"[^a-z0-9]+", " ", (full_title or "").lower()).strip()

        def _pick(items: list[dict[str, Any]], check_year: Optional[str]) -> Optional[str]:
            candidates: list[tuple[int, int, str]] = []
            for idx, meta in enumerate(items[:8]):
                imdb_id = str(meta.get("id") or "").strip()
                if not imdb_id.startswith("tt"):
                    continue
                rel = str(meta.get("releaseInfo") or "")
                norm_name = re.sub(r"[^a-z0-9]+", " ", str(meta.get("name") or "").lower()).strip()
                year_ok = bool(check_year and rel.startswith(check_year))
                if check_year and not year_ok:
                    continue
                exact_title = norm_name in (norm_target, norm_full)
                score = (2 if exact_title else 0) + (1 if year_ok else 0)
                candidates.append((-score, idx, imdb_id))
            if candidates:
                candidates.sort()
                return candidates[0][2]
            return None

        if year:
            matched = _pick(metas, year)
            if matched:
                return [matched]
            if full_title and full_title.lower() != title.lower():
                matched = _pick(cls._search_cinemeta(full_title, media_type), None)
                if matched:
                    return [matched]

        matched = _pick(metas, None)
        return [matched] if matched else []

    @classmethod
    def _fetch_torznab(cls, query_url: str) -> list[dict[str, Any]]:
        raw_xml = retrieve_url(query_url, unescape_html_entities=False)
        if not raw_xml:
            return []
        try:
            root = ET.fromstring(raw_xml)
        except ET.ParseError:
            return []

        rows: list[dict[str, Any]] = []
        for item in root.findall("./channel/item"):
            name = cls._clean_space(item.findtext("title") or "")
            if not name:
                continue

            attrs: dict[str, str] = {}
            for attr in item.findall(f".//{cls._TORZNAB_NS}attr"):
                k = attr.attrib.get("name", "")
                if k:
                    attrs[k] = attr.attrib.get("value", "")

            infohash = attrs.get("infohash", "").strip()
            link = (attrs.get("magneturl") or item.findtext("link") or "").strip()
            if not link.lower().startswith("magnet:") and cls._HASH_RE.match(infohash):
                link = f"magnet:?xt=urn:btih:{infohash}&{urlencode({'dn': name})}"
            elif link.lower().startswith("magnet:") and "&dn=" not in link.lower() and "?dn=" not in link.lower():
                link = f"{link}&{urlencode({'dn': name})}"
            if not link:
                continue

            size_val = cls._to_int(attrs.get("size"), -1)
            if size_val < 0:
                size_val = cls._to_int(item.findtext("size"), -1)

            desc_link = (item.findtext("comments") or item.findtext("guid") or "").strip()
            if not desc_link.startswith(("http://", "https://")):
                desc_link = f"https://www.imdb.com/title/tt{attrs['imdb'].lstrip('t')}/" if attrs.get("imdb") else cls.url

            rows.append({
                "infohash": infohash.upper() if infohash else link,
                "link": link,
                "name": name,
                "size": f"{size_val} B" if size_val >= 0 else "-1",
                "seeds": cls._to_int(attrs.get("seeders"), -1),
                "leech": cls._to_int(attrs.get("leechers"), -1),
                "engine_url": cls.url,
                "desc_link": desc_link,
                "pub_date": cls._parse_pub_date(item.findtext("pubDate")),
            })
        return rows

    def search(self, what: str, cat: str = "all") -> None:
        raw_text = self._clean_space(unquote_plus(what))
        if not raw_text:
            return

        clean_title, full_title, year, season, episode = self._parse_query_parts(what)
        torznab_urls: list[str] = [f"{self._TORZNAB_API}?t=search&q={quote(raw_text)}"]

        # Enrich with IMDb IDs so alternate-language/RARBG/pack releases for classic titles appear too
        media_types: list[str]
        if cat == "movies":
            media_types = ["movie"]
        elif cat == "tv" or season is not None:
            media_types = ["series"]
        else:
            media_types = ["movie", "series"]

        imdb_hits: list[tuple[str, str]] = []
        with ThreadPoolExecutor(max_workers=2) as pool:
            futs = [(mt, pool.submit(self._lookup_imdb_ids, clean_title, full_title, year, mt)) for mt in media_types]
            for mt, fut in futs:
                for iid in fut.result():
                    imdb_hits.append((mt, iid))
                if year and mt == "movie" and imdb_hits:
                    # Exact year movie matched; skip generic series noise unless user wanted TV
                    break

        for mt, imdb_id in imdb_hits:
            if mt == "movie":
                torznab_urls.append(f"{self._TORZNAB_API}?t=movie&imdbid={imdb_id}")
            else:
                q_url = f"{self._TORZNAB_API}?t=tvsearch&imdbid={imdb_id}"
                if season:
                    q_url += f"&season={season}"
                    if episode:
                        q_url += f"&ep={episode}"
                torznab_urls.append(q_url)

        seen: set[str] = set()
        with ThreadPoolExecutor(max_workers=min(4, len(torznab_urls))) as pool:
            for batch in pool.map(self._fetch_torznab, torznab_urls):
                for row in batch:
                    dedup_key = row.pop("infohash")
                    if dedup_key in seen:
                        continue
                    seen.add(dedup_key)
                    prettyPrinter(row)
