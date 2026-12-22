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
import json
import re
from typing import Any, Optional
from urllib.parse import quote, unquote_plus, urlencode

from helpers import retrieve_url
from novaprinter import prettyPrinter


class torrentio:
    """qBittorrent search plugin for Torrentio via Cinemeta IMDb lookup."""

    url = "https://torrentio.strem.fun"
    name = "Torrentio"
    supported_categories = {
        "all": "all",
        "movies": "movie",
        "tv": "series",
    }

    _CINEMETA_BASE = "https://v3-cinemeta.strem.io/catalog"
    _SE_EP_RE = re.compile(r"\bS(\d{1,2})(?:E(\d{1,3}))?\b", re.IGNORECASE)
    _YEAR_RE = re.compile(r"\b((?:19\d{2}|20[0-2]\d))\b")
    _SEEDS_RE = re.compile(r"👤\s*(\d+)")
    _SIZE_RE = re.compile(r"💾\s*(\d+(?:\.\d+)?\s*[KMGT]?i?B)\b", re.IGNORECASE)
    _SRC_RE = re.compile(r"⚙️\s*([^\n]+)")
    _FALLBACK_TRACKERS = (
        "udp://tracker.opentrackr.org:1337/announce",
        "udp://open.stealth.si:80/announce",
        "udp://tracker.torrent.eu.org:451/announce",
    )

    @staticmethod
    def _clean_space(text: str) -> str:
        return " ".join(text.replace("|", " ").split())

    @classmethod
    def _parse_query_parts(cls, raw_query: str) -> tuple[str, str, Optional[str], Optional[str], Optional[str]]:
        text = cls._clean_space(unquote_plus(raw_query))
        season: Optional[str] = None
        episode: Optional[str] = None
        year: Optional[str] = None

        se_match = cls._SE_EP_RE.search(text)
        if se_match:
            season = str(int(se_match.group(1)))
            episode = str(int(se_match.group(2))) if se_match.group(2) else "1"
            text = cls._clean_space(cls._SE_EP_RE.sub(" ", text))

        full_title = text
        years = cls._YEAR_RE.findall(text)
        if years:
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
    def _build_magnet(cls, info_hash: str, title: str, sources: Any) -> str:
        params: list[tuple[str, str]] = [("dn", title)]
        has_tr = False
        if isinstance(sources, list):
            for src in sources:
                if isinstance(src, str) and src.startswith("tracker:"):
                    tr = src[len("tracker:"):].strip()
                    if tr:
                        params.append(("tr", tr))
                        has_tr = True
        if not has_tr:
            for tr in cls._FALLBACK_TRACKERS:
                params.append(("tr", tr))
        return f"magnet:?xt=urn:btih:{info_hash}&{urlencode(params)}"

    @classmethod
    def _fetch_streams(cls, target: tuple[str, str, str]) -> list[dict[str, Any]]:
        media_type, imdb_id, stream_id = target
        stream_url = f"{cls.url}/stream/{media_type}/{stream_id}.json"
        raw = retrieve_url(stream_url, custom_headers={"Accept": "application/json"}, unescape_html_entities=False)
        if not raw:
            return []
        try:
            streams = json.loads(raw).get("streams") or []
        except json.JSONDecodeError:
            return []

        rows: list[dict[str, Any]] = []
        desc_link = f"https://www.imdb.com/title/{imdb_id}/"
        for stream in streams:
            if not isinstance(stream, dict):
                continue
            info_hash = str(stream.get("infoHash") or "").strip()
            if not info_hash:
                continue

            raw_title = str(stream.get("title") or "")
            lines = [cls._clean_space(ln) for ln in raw_title.splitlines() if cls._clean_space(ln)]
            display_name = lines[0] if lines else cls._clean_space(str(stream.get("name") or imdb_id))

            hints = stream.get("behaviorHints") if isinstance(stream.get("behaviorHints"), dict) else {}
            fname = cls._clean_space(str(hints.get("filename") or ""))
            if fname and fname.lower() not in display_name.lower():
                display_name = f"{display_name} [{fname}]"

            src_match = cls._SRC_RE.search(raw_title)
            if src_match:
                src_label = cls._clean_space(src_match.group(1).split()[0])
                if src_label and f"[{src_label.lower()}]" not in display_name.lower():
                    display_name = f"{display_name} [{src_label}]"

            seeds_m = cls._SEEDS_RE.search(raw_title)
            size_m = cls._SIZE_RE.search(raw_title)
            seeds = int(seeds_m.group(1)) if seeds_m else -1
            size_str = size_m.group(1).strip() if size_m else "-1"

            rows.append({
                "dedup": info_hash.upper(),
                "link": cls._build_magnet(info_hash, display_name, stream.get("sources")),
                "name": display_name,
                "size": size_str,
                "seeds": seeds,
                "leech": -1,
                "engine_url": cls.url,
                "desc_link": desc_link,
                "pub_date": -1,
            })
        return rows

    def search(self, what: str, cat: str = "all") -> None:
        clean_title, full_title, year, season, episode = self._parse_query_parts(what)
        if not clean_title:
            return

        if cat == "movies":
            media_types = ["movie"]
        elif cat == "tv" or season is not None:
            media_types = ["series"]
        else:
            media_types = ["movie", "series"]

        targets: list[tuple[str, str, str]] = []
        with ThreadPoolExecutor(max_workers=2) as pool:
            futs = [(mt, pool.submit(self._lookup_imdb_ids, clean_title, full_title, year, mt)) for mt in media_types]
            for mt, fut in futs:
                for imdb_id in fut.result():
                    if mt == "movie":
                        targets.append((mt, imdb_id, imdb_id))
                    else:
                        targets.append((mt, imdb_id, f"{imdb_id}:{season or '1'}:{episode or '1'}"))
                if year and mt == "movie" and targets:
                    break

        if not targets:
            return

        seen: set[str] = set()
        with ThreadPoolExecutor(max_workers=min(4, len(targets))) as pool:
            for batch in pool.map(self._fetch_streams, targets):
                for row in batch:
                    dedup_key = row.pop("dedup")
                    if dedup_key in seen:
                        continue
                    seen.add(dedup_key)
                    prettyPrinter(row)
