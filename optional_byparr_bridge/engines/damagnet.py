# VERSION: 2.2
# AUTHORS: Native qBittorrent Engine (nova_core)

import sys
import os
import re
import urllib.parse

from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import nova_core


class damagnet:
    url = "https://damag.net"
    name = "DaMagNet"
    supported_categories = {"all": ""}

    _MAG_RE = re.compile(r'magnet:\?xt=urn:btih:[A-Za-z0-9]{32,40}[^"\'\s<]*')

    def download_torrent(self, info):
        """Resolve short damag.net link to magnet URI, then resolve .torrent cache (<=1.2s) or enriched magnet."""
        if "itorrents.org/torrent/" in info or info.lower().startswith("magnet:"):
            print(nova_core.download_magnet_or_cache(info))
            return
        html = nova_core.retrieve_url(
            info,
            custom_headers={"Referer": f"{self.url}/"},
            unescape_html_entities=True,
            timeout=12.0,
        )
        m = self._MAG_RE.search(html or "")
        if m:
            # Resolve through .torrent cache (<=1.2s) + Top 25 live UDP trackers
            res = nova_core.download_magnet_or_cache(m.group(0))
            first_tok = res.split()[0] if res else m.group(0)
            print(f"{first_tok} {info}")
        else:
            print(f"{info} {info}")

    def search(self, what, cat="all"):
        query = urllib.parse.unquote(what).strip()
        if not query:
            return

        search_url = f"{self.url}/?q={urllib.parse.quote_plus(query)}&wanted=100"
        html = nova_core.retrieve_url(
            search_url,
            custom_headers={"Referer": f"{self.url}/"},
            unescape_html_entities=False,
            timeout=12.0,
        )
        if not html:
            return

        soup = BeautifulSoup(html, "html.parser")
        for tr in soup.select("table.table-striped tr"):
            a_tag = tr.select_one('a[href^="/"]')
            if not a_tag:
                continue
            title = a_tag.get_text(" ", strip=True)
            href = (a_tag.get("href") or "").strip()
            if not title or not href:
                continue

            size_span = tr.select_one('span[id^="size"]')
            size_val = -1
            if size_span:
                raw_size = size_span.get_text(strip=True).replace(",", "")
                if raw_size.isdigit():
                    size_val = int(raw_size)
                else:
                    size_val = nova_core.parse_size_str(raw_size)

            detail_url = urllib.parse.urljoin(self.url, href)
            nova_core.emit_result(
                link=detail_url,
                name=title,
                size=size_val,
                seeds=-1,
                leech=-1,
                engine_url=self.url,
                desc_link=detail_url,
            )
