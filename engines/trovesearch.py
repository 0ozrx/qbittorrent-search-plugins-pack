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
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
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
from urllib.parse import parse_qsl, quote, urlencode

from helpers import download_file, retrieve_url
from novaprinter import prettyPrinter


class trovesearch:
    """qBittorrent search plugin for trovesearch.org."""

    url = "https://trovesearch.org"
    name = "Trove Search"
    supported_categories = {"all": ""}

    _NEXT_CHUNK_RE = re.compile(r'self\.__next_f\.push\(\[1,"((?:\\.|[^"\\])*)"\]\)')
    _RESULTS_ARRAY_RE = re.compile(r'"variant":"results".*?"items":\[')
    _FALLBACK_ARRAY_RE = re.compile(r'"items":\[')
    _BTIH_RE = re.compile(r"xt=urn(?::|%3A)btih(?::|%3A)([a-zA-Z0-9]{32,40})", re.IGNORECASE)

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
    def _decode_rsc_chunks(cls, html_body: str) -> str:
        decoded: list[str] = []
        for raw_chunk in cls._NEXT_CHUNK_RE.findall(html_body):
            try:
                part = json.loads(f'"{raw_chunk}"')
            except json.JSONDecodeError:
                continue
            if isinstance(part, str):
                decoded.append(part)
        return "".join(decoded)

    @classmethod
    def _extract_items(cls, rsc_payload: str) -> list[dict[str, Any]]:
        match = cls._RESULTS_ARRAY_RE.search(rsc_payload) or cls._FALLBACK_ARRAY_RE.search(rsc_payload)
        if match is None:
            return []
        array_start = match.end() - 1
        try:
            items, _ = json.JSONDecoder().raw_decode(rsc_payload, array_start)
        except json.JSONDecodeError:
            return []
        return items if isinstance(items, list) else []

    @classmethod
    def _build_link(cls, item: dict[str, Any], title: str) -> str:
        link = str(item.get("resource_url") or "").strip()
        kind = str(item.get("resource_kind") or "").strip().lower()
        lower_link = link.lower()
        if lower_link.startswith("magnet:?"):
            query_str = link[len("magnet:?"):]
            btih_match = cls._BTIH_RE.search(query_str)
            if not btih_match:
                if "&dn=" not in lower_link and "?dn=" not in lower_link and title:
                    return f"{link}&{urlencode({'dn': title})}"
                return link
            # Canonicalize magnet links so xt=urn:btih:<hash> always appears first unescaped
            params = [
                (k, v)
                for k, v in parse_qsl(query_str, keep_blank_values=True)
                if not (k.lower() == "xt" and "btih" in v.lower())
            ]
            has_dn = any(k.lower() == "dn" and v for k, v in params)
            if not has_dn and title:
                params.insert(0, ("dn", title))
            tail = f"&{urlencode(params)}" if params else ""
            return f"magnet:?xt=urn:btih:{btih_match.group(1)}{tail}"
        if kind == "torrent" and lower_link.startswith(("http://", "https://")):
            return link
        return ""

    def download_torrent(self, info: str) -> None:
        if info.lower().startswith('magnet:?'):
            print(info + ' ' + info)
        else:
            print(download_file(info, referer=self.url))

    def search(self, what: str, cat: str = "all") -> None:
        query = what.strip()
        if not query:
            return
        if " " in query:
            query = quote(query)

        search_url = f"{self.url}/search?q={query}"
        html_body = retrieve_url(search_url, unescape_html_entities=False)
        if not html_body:
            return

        rsc_payload = self._decode_rsc_chunks(html_body)
        if not rsc_payload:
            return

        seen_keys: set[str] = set()
        for item in self._extract_items(rsc_payload):
            if not isinstance(item, dict):
                continue

            title = str(item.get("title") or "").strip()
            link = self._build_link(item, title)
            if not link:
                continue

            if not title:
                title = str(item.get("resource_id") or "").strip()
            if not title:
                continue

            btih_match = self._BTIH_RE.search(link)
            dedup_key = btih_match.group(1).upper() if btih_match else link
            if dedup_key in seen_keys:
                continue
            seen_keys.add(dedup_key)

            size_bytes = self._to_int(item.get("total_size_bytes"), -1)
            size_str = f"{size_bytes} B" if size_bytes >= 0 else "-1"
            seeds = self._to_int(item.get("seed"), -1)

            pub_date = self._to_int(item.get("create_time"), -1)
            if pub_date > 10**11:
                pub_date //= 1000

            resource_id = str(item.get("resource_id") or "").strip()
            desc_link = f"{self.url}/r/{quote(resource_id)}" if resource_id else search_url

            prettyPrinter({
                "link": link,
                "name": title,
                "size": size_str,
                "seeds": seeds,
                "leech": -1,
                "engine_url": self.url,
                "desc_link": desc_link,
                "pub_date": pub_date,
            })
