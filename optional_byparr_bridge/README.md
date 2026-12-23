<div align="center">

# 🛡️ Optional Byparr Bridge & Cloudflare-Gated Engines

<p>
  <img src="https://img.shields.io/badge/Bridge%20Engines-12-06b6d4?style=flat-square" alt="12 Bridge Engines" />
  <img src="https://img.shields.io/badge/Backend-Byparr%20%2F%20FlareSolverr%20v1-8b5cf6?style=flat-square" alt="Byparr / FlareSolverr API" />
  <img src="https://img.shields.io/badge/Deps-beautifulsoup4%20%7C%20curl__cffi-f59e0b?style=flat-square" alt="Python Dependencies" />
  <a href="../LICENSE"><img src="https://img.shields.io/badge/License-GPL--3.0-blue?style=flat-square" alt="GPL-3.0 License" /></a>
</p>

</div>

> ⚠️ **Pure-Stdlib Separation Notice:**  
> Do **not** submit this folder to `LightDestory/qBittorrent-Search-Plugins` or `qbittorrent/search-plugins` core `nova3`. Those repositories strictly prohibit third-party libraries and external browser solvers.  
> Use this companion pack only if you self-host **Byparr** (or any FlareSolverr-compatible v1 server at `http://127.0.0.1:8191/v1`).

---

## ⚙️ How the 3-Tier Solver Works

```mermaid
sequenceDiagram
    participant P as Plugin (12 engines)
    participant C as nova_core.py
    participant B as Local Byparr (:8191)
    participant S as Cloudflare Site

    P->>C: retrieve_url(url)
    C->>S: Tier 1: curl_cffi TLS + cached cf_cookies.json
    alt HTTP 200 (Clean HTML/JSON)
        S-->>P: Instant response
    else Cloudflare Turnstile / IUAM detected
        C->>B: Tier 2 (file-locked per host): POST /v1 request.get
        B->>S: Solve challenge & fetch page
        S-->>C: Save cookies + UA (45m TTL)
        C-->>P: Return solved HTML
    end
```

### Included Core Helpers
- [`nova_core.py`](./nova_core.py) — Shared HTTP/TLS/Byparr solver, host lockfiles (`.cf_locks/`), mirror failover (`mirror_state.json`), BEP-15 UDP tracker live scraping, and InfoHash magnet enrichment (`magnet_meta_cache.json`).
- [`cf_helper.py`](./cf_helper.py) — Minimal drop-in shim exposing `retrieve_url`, `download_file`, and `get_download_headers`.
- [`requirements.txt`](./requirements.txt) — `beautifulsoup4>=4.12.0` (required by `btdirectory`, `damagnet`, `extratorrent`, `torrent9`, `x1337x`) + optional `curl_cffi>=0.7.0`.

---

## 📦 Included Bridge Engines (`12`)

| Plugin | Target Site | Raw Link | Notes |
| --- | --- | :---: | --- |
| `bt4g.py` | `bt4gprx.com` | [📥 Raw](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/optional_byparr_bridge/engines/bt4g.py) | `cf_helper` Cloudflare solver + `notion-list-item` parser |
| `btdirectory.py` | `btmulu.*` | [📥 Raw](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/optional_byparr_bridge/engines/btdirectory.py) | Multi-mirror failover + BeautifulSoup4 |
| `damagnet.py` | `damag.net` | [📥 Raw](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/optional_byparr_bridge/engines/damagnet.py) | `nova_core` + BeautifulSoup4 |
| `extratorrent.py` | `extratorrent.st` | [📥 Raw](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/optional_byparr_bridge/engines/extratorrent.py) | Multi-mirror failover + BeautifulSoup4 |
| `therarbg.py` | `therarbg.com` | [📥 Raw](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/optional_byparr_bridge/engines/therarbg.py) | JSON API + mirror failover |
| `torrent9.py` | `torrent9.to` | [📥 Raw](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/optional_byparr_bridge/engines/torrent9.py) | French tracker + mirror failover + BeautifulSoup4 |
| `torrentdownload.py` | `torrentdownload.info` | [📥 Raw](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/optional_byparr_bridge/engines/torrentdownload.py) | `cf_helper` Cloudflare bypass |
| `torrentdownloads.py` | `torrentdownloads.pro` | [📥 Raw](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/optional_byparr_bridge/engines/torrentdownloads.py) | `cf_helper` Cloudflare bypass |
| `torrentquest.py` | `torrentquest.com` | [📥 Raw](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/optional_byparr_bridge/engines/torrentquest.py) | `cf_helper` Cloudflare bypass |
| `uindex.py` | `uindex.org` | [📥 Raw](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/optional_byparr_bridge/engines/uindex.py) | MIT (`tolotp`) + `cf_helper` |
| `x1337x.py` | `1337x.to` | [📥 Raw](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/optional_byparr_bridge/engines/x1337x.py) | Multi-mirror failover + parallel magnets + BeautifulSoup4 |
| `megasearch.py` | Aggregator | [📥 Raw](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/optional_byparr_bridge/engines/megasearch.py) | InfoHash-merging fan-out engine across installed `engines/` |

---

## 🛠️ Setup Steps

1. Run **Byparr** locally on `http://127.0.0.1:8191` *(see [ThePhaseless/Byparr#474](https://github.com/ThePhaseless/Byparr/pull/474) for our concurrency & `networkidle` timeout improvements)*.
2. Install Python dependencies into the interpreter used by qBittorrent:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `nova_core.py` and `cf_helper.py` to your `nova3/` root directory (next to `helpers.py`), and place desired files from `engines/` into `nova3/engines/`.
4. All runtime state (`cf_cookies.json`, `mirror_state.json`, `magnet_meta_cache.json`) is generated automatically locally — zero credentials or pre-seeded cookies are included.
