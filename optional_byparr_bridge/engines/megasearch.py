# VERSION: 1.1
# AUTHORS: Native qBittorrent InfoHash-Merged SuperSearch Aggregator

import importlib
import os
import re
import sys
import threading
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import nova_core
import novaprinter


class megasearch:
    url = "https://megasearch.local"
    name = "MegaSearch (Merged)"
    supported_categories = {"all": "", "movies": "", "tv": ""}

    # Fast, verified EN + EU Movies & TV native engines (excludes Anime/Books/Broken/Self)
    _ENGINES = (
        "knaben",
        "therarbg",
        "extratorrent",
        "x1337x",
        "torrentkitty",
        "btdirectory",
        "internetarchive",
        "damagnet",
        "showrss",
        "nonameclub",
        "megapeer",
        "bigfangroup",
        "torrent9",
        "divxtotal",
        "thepiratebay",
        "torlock",
        "rutor",
        "solidtorrents",
        "bitsearch",
        "uindex",
        "theblackholebay",
        "trovesearch",
        "eztvx",
        "yts",
    )

    _DOMAIN_NAMES = {
        "knaben": "Knaben",
        "therarbg": "TheRARBG",
        "rarbg": "TheRARBG",
        "extratorrent": "ExtraTorrent",
        "1337x": "1337x",
        "torrentkitty": "TorrentKitty",
        "torkitty": "TorrentKitty",
        "btmulu": "BTdirectory",
        "archive.org": "Archive",
        "damag": "DaMagNet",
        "showrss": "showRSS",
        "nnm": "NoNaMe",
        "megapeer": "MegaPeer",
        "bigfangroup": "BigFAN",
        "freebfg": "BigFAN",
        "torrent9": "Torrent9",
        "divxtotal": "DivxTotal",
        "piratebay": "TPB",
        "tpb": "TPB",
        "torlock": "TorLock",
        "rutor": "Rutor",
        "solidtorrents": "SolidTorrents",
        "bitsearch": "BitSearch",
        "uindex": "UIndex",
        "theblackholebay": "BlackHole",
        "trovesearch": "Trove",
        "eztv": "EZTV",
        "yts": "YTS",
    }

    _FANOUT_DEADLINE_SEC = 8.5

    def _source_label(self, engine_url: str) -> str:
        low = (engine_url or "").lower()
        for key, label in self._DOMAIN_NAMES.items():
            if key in low:
                return label
        host = urllib.parse.urlsplit(engine_url or "").netloc.lower()
        return host.split(":")[0] or "Unknown"

    def _delegate_plugin(self, module_name: str, info: str) -> None:
        mod = importlib.import_module(f"engines.{module_name}")
        cls = getattr(mod, module_name)
        cls().download_torrent(info)

    def download_torrent(self, info: str) -> None:
        low = (info or "").lower()
        if "itorrents.org/torrent/" in low or low.startswith("magnet:"):
            print(nova_core.download_magnet_or_cache(info))
            return
        if "nnmclub" in low or "nnm-club" in low:
            self._delegate_plugin("nonameclub", info)
            return
        if "megapeer" in low:
            self._delegate_plugin("megapeer", info)
            return
        if "bigfangroup" in low or "freebfg" in low:
            self._delegate_plugin("bigfangroup", info)
            return
        if "divxtotal" in low:
            self._delegate_plugin("divxtotal", info)
            return
        if "damag.net" in low:
            self._delegate_plugin("damagnet", info)
            return
        print(nova_core.download_file(info))

    @staticmethod
    def _to_int(val, default=-1):
        try:
            return int(str(val).replace(",", "").strip())
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _clean_name_base(name: str) -> str:
        cleaned = re.sub(r"\s*\[(?:KickassTorrents|MagnetDL|1337x|ThePirateBay)\]\s*$", "", name.strip(), flags=re.I)
        return cleaned.strip() or name.strip()

    @staticmethod
    def _size_rank(size_val) -> int:
        norm = nova_core.parse_size_str(str(size_val or ""))
        m = re.match(r"^([0-9]+(?:\.[0-9]+)?)\s*(TB|GB|MB|KB|B)$", norm, re.I)
        if not m:
            return -1
        num = float(m.group(1))
        unit = m.group(2).upper()
        mult = {"B": 1, "KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4}[unit]
        return int(num * mult)

    @staticmethod
    def _relevance_score(name: str, query_terms: list[str]) -> int:
        if not query_terms:
            return 0
        low = re.sub(r"[^a-z0-9]+", " ", name.lower())
        return sum(1 for t in query_terms if t in low)

    def _format_sources(self, sources: list[str]) -> str:
        if len(sources) <= 1:
            return f"[{sources[0]}]" if sources else ""
        shown = "+".join(sources[:3])
        rest = f" +{len(sources) - 3}" if len(sources) > 3 else ""
        return f"[{len(sources)} sources: {shown}{rest}]"

    def search(self, what, cat="all"):
        query = urllib.parse.unquote(what).strip()
        if not query:
            return
        q_enc = urllib.parse.quote(query)

        captured: list[dict] = []
        cap_lock = threading.Lock()
        fanout_active = True
        orig_np_printer = novaprinter.prettyPrinter
        orig_nc_printer = nova_core.prettyPrinter
        orig_stdout = sys.stdout

        class _SilentStdout:
            def write(self, s):
                return len(s)

            def flush(self):
                pass

        def _capture_printer(d):
            if not fanout_active or not isinstance(d, dict):
                return
            link = str(d.get("link") or "").strip()
            name = str(d.get("name") or "").strip()
            if not link or not name:
                return
            with cap_lock:
                if fanout_active:
                    captured.append(dict(d))

        novaprinter.prettyPrinter = _capture_printer
        nova_core.prettyPrinter = _capture_printer
        nova_core._SUPPRESS_BATCH_IO = True
        nova_core._SUPPRESS_BYPARR = True
        sys.stdout = _SilentStdout()

        sem = threading.Semaphore(14)

        def _worker(eng_name: str):
            with sem:
                if not fanout_active:
                    return
                try:
                    mod = importlib.import_module(f"engines.{eng_name}")
                    cls = getattr(mod, eng_name, None)
                    if cls is None:
                        return
                    if "prettyPrinter" in mod.__dict__:
                        setattr(mod, "prettyPrinter", _capture_printer)
                    eng = cls()
                    supported = getattr(eng, "supported_categories", {"all": ""})
                    use_cat = cat if cat in supported else "all"
                    eng.search(q_enc, use_cat)
                except Exception:
                    return

        threads = []
        try:
            for name in self._ENGINES:
                t = threading.Thread(target=_worker, args=(name,), daemon=True)
                t.start()
                threads.append(t)

            deadline = time.monotonic() + self._FANOUT_DEADLINE_SEC
            for t in threads:
                rem = deadline - time.monotonic()
                if rem <= 0:
                    break
                t.join(timeout=rem)
        finally:
            with cap_lock:
                fanout_active = False
                snapshot = list(captured)
            sys.stdout = orig_stdout
            nova_core._SUPPRESS_BATCH_IO = False
            nova_core._SUPPRESS_BYPARR = False
            novaprinter.prettyPrinter = orig_np_printer
            nova_core.prettyPrinter = orig_nc_printer

        # Merge strictly by exact normalized InfoHash; keep non-hash (.torrent) links separate
        by_hash: dict[str, dict] = {}
        non_hash: dict[str, dict] = {}

        for item in snapshot:
            link = str(item.get("link") or "").strip()
            name = self._clean_name_base(str(item.get("name") or ""))
            if not link or not name:
                continue

            src = self._source_label(str(item.get("engine_url") or ""))
            seeds = self._to_int(item.get("seeds"), -1)
            leech = self._to_int(item.get("leech"), -1)
            pub_date = self._to_int(item.get("pub_date"), -1)
            size_val = item.get("size", -1)
            desc_link = str(item.get("desc_link") or item.get("engine_url") or self.url)
            hex40 = nova_core.extract_infohash(link)

            if hex40:
                trs = nova_core.extract_trackers(link)
                slot = by_hash.get(hex40)
                if slot is None:
                    by_hash[hex40] = {
                        "hex40": hex40,
                        "name": name,
                        "size": size_val,
                        "size_bytes": self._size_rank(size_val),
                        "seeds": seeds,
                        "leech": leech,
                        "best_seeds_for_desc": seeds,
                        "desc_link": desc_link,
                        "pub_date": pub_date,
                        "trackers": list(trs),
                        "sources": [src],
                    }
                else:
                    if src not in slot["sources"]:
                        slot["sources"].append(src)
                    slot["trackers"].extend(trs)
                    if seeds > slot["seeds"]:
                        slot["seeds"] = seeds
                    if leech > slot["leech"]:
                        slot["leech"] = leech
                    if seeds > slot["best_seeds_for_desc"]:
                        slot["best_seeds_for_desc"] = seeds
                        slot["desc_link"] = desc_link
                    if len(name) > len(slot["name"]):
                        slot["name"] = name
                    sb = self._size_rank(size_val)
                    if sb > slot["size_bytes"]:
                        slot["size_bytes"] = sb
                        slot["size"] = size_val
                    if pub_date > 0 and (slot["pub_date"] <= 0 or pub_date > slot["pub_date"]):
                        slot["pub_date"] = pub_date
            else:
                if link not in non_hash:
                    non_hash[link] = {
                        "link": link,
                        "name": f"{name} [{src}]",
                        "size": size_val,
                        "seeds": seeds,
                        "leech": leech,
                        "engine_url": str(item.get("engine_url") or self.url),
                        "desc_link": desc_link,
                        "pub_date": pub_date,
                    }
                else:
                    nh = non_hash[link]
                    if seeds > self._to_int(nh["seeds"], -1):
                        nh["seeds"] = seeds
                    if leech > self._to_int(nh["leech"], -1):
                        nh["leech"] = leech

        merged_rows = []
        for hex40, slot in by_hash.items():
            tag = self._format_sources(slot["sources"])
            disp_name = f"{slot['name']} {tag}" if tag else slot["name"]
            merged_rows.append(
                {
                    "link": nova_core.build_magnet(hex40, slot["name"], (*slot["trackers"], *nova_core.DEFAULT_TRACKERS)),
                    "name": disp_name,
                    "size": slot["size"],
                    "seeds": slot["seeds"],
                    "leech": slot["leech"],
                    "engine_url": self.url,
                    "desc_link": slot["desc_link"],
                    "pub_date": slot["pub_date"],
                    "_src_cnt": len(slot["sources"]),
                }
            )
        merged_rows.extend(non_hash.values())

        q_terms = [t for t in re.split(r"[^a-z0-9]+", query.lower()) if len(t) >= 2 and t not in ("the", "and", "of", "in")]
        merged_rows.sort(
            key=lambda r: (
                self._relevance_score(str(r.get("name") or ""), q_terms),
                1 if self._to_int(r.get("seeds"), -1) > 0 else 0,
                int(r.get("_src_cnt") or 1),
                self._to_int(r.get("seeds"), -1),
                self._size_rank(r.get("size")),
            ),
            reverse=True,
        )
        nova_core.emit_batch(merged_rows, scrape=True, use_cache_link=True)
