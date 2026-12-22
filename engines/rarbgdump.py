# VERSION: 1.00
# AUTHORS: Custom qBittorrent Plugin

import html
import re
from urllib.parse import quote, unquote_plus

from helpers import retrieve_url
from novaprinter import prettyPrinter


def _parse_int(value: str) -> int:
    cleaned = re.sub(r"[^\d]", "", value or "")
    return int(cleaned) if cleaned else -1


def _extract_btih(magnet: str) -> str:
    match = re.search(r"urn:btih:([a-zA-Z0-9]+)", magnet, re.IGNORECASE)
    return match.group(1).lower() if match else magnet.lower()


class rarbgdump:
    url = "https://rarbgdump.com"
    name = "RARBG Dump"
    supported_categories = {
        "all": "",
        "movies": "Movies",
        "tv": "TV",
    }

    _MAGNET_RE = re.compile(
        r'<a[^>]+aria-label="Magnet link for ([^"]+)"[^>]+href="(magnet:\?xt=urn:btih:[^"]+)"',
        re.IGNORECASE,
    )
    _TITLE_RE = re.compile(
        r'font-\[ui-monospace[^\]]*\]">([^<]+)</div>',
        re.IGNORECASE,
    )
    _CAT_RE = re.compile(r'rounded-full"></span>([^<]+)</button>', re.IGNORECASE)
    _SIZE_RE = re.compile(r'w-\[clamp\(80px,8vw,104px\)\][^"]*">([^<]+)</div>', re.IGNORECASE)
    _SEEDS_LEECH_RE = re.compile(
        r'w-\[clamp\(84px,8vw,104px\)\][^"]*"><span[^>]*>([^<]+)</span><span[^>]*>/\s*([^<]+)</span></div>',
        re.IGNORECASE,
    )

    def download_torrent(self, info: str) -> None:
        print(info + ' ' + info)

    def search(self, what: str, cat: str = "all") -> None:
        raw_query = " ".join(unquote_plus(what).split())
        if not raw_query:
            return

        target_cat = self.supported_categories.get(cat, "").lower()
        search_url = f"{self.url}/search/{quote(raw_query)}"
        raw_html = retrieve_url(search_url, unescape_html_entities=False)
        if not raw_html:
            return

        matches = list(self._MAGNET_RE.finditer(raw_html))
        if not matches:
            return

        seen_hashes = set()
        for idx, match in enumerate(matches):
            block_start = matches[idx - 1].end() if idx > 0 else max(0, match.start() - 4000)
            block = raw_html[block_start:match.end()]

            cat_match = self._CAT_RE.search(block)
            card_cat = " ".join(html.unescape(cat_match.group(1)).split()).lower() if cat_match else ""
            if target_cat and card_cat != target_cat:
                continue

            magnet = html.unescape(match.group(2)).strip()
            btih = _extract_btih(magnet)
            if btih in seen_hashes:
                continue
            seen_hashes.add(btih)

            title = " ".join(html.unescape(match.group(1)).split())
            if not title:
                title_matches = self._TITLE_RE.findall(block)
                if title_matches:
                    title = " ".join(html.unescape(title_matches[-1]).split())
            if not title:
                continue

            size_match = self._SIZE_RE.search(block)
            size_str = " ".join(html.unescape(size_match.group(1)).split()) if size_match else "-1"

            sl_match = self._SEEDS_LEECH_RE.search(block)
            seeds = _parse_int(sl_match.group(1)) if sl_match else -1
            leech = _parse_int(sl_match.group(2)) if sl_match else -1

            prettyPrinter(
                {
                    "link": magnet,
                    "name": title,
                    "size": size_str,
                    "seeds": seeds,
                    "leech": leech,
                    "engine_url": self.url,
                    "desc_link": search_url,
                    "pub_date": -1,
                }
            )
