# Optional Byparr Bridge & Cloudflare-Protected Engines

> **Do NOT submit this folder to standard pure-stdlib plugin repos** like `LightDestory/qBittorrent-Search-Plugins` or `qbittorrent/search-plugins` core `nova3`. Those repositories strictly require zero third-party dependencies and zero external local services.
>
> Use this package only in a **standalone companion repository/branch** for self-hosted users who already run **Byparr** (or FlareSolverr-compatible API on `http://127.0.0.1:8191/v1`) and want native qBittorrent `nova3` support for Cloudflare-protected sites.

---

## Why This Exists

Sites like `bt4gprx.com`, `1337x.to`, `extratorrent.st`, `torrentdownload.info`, `torlock.com`, `uindex.org`, `torrentquest.com`, and `damag.net` use Cloudflare Turnstile / JavaScript challenges. Standard Python `urllib.request` in qBittorrent's `helpers.py` cannot solve these challenges on its own.

`nova_core.py` (with `cf_helper.py` shim) provides a tiered fetcher:
1. Direct fetch via `curl_cffi` TLS/HTTP2 browser impersonation (when installed) or `urllib`.
2. Reuse of cached per-domain clearance cookies + matching `User-Agent` (`cf_cookies.json`, 45-minute TTL).
3. Automatic fallback to Byparr (`POST http://127.0.0.1:8191/v1`, `request.get`) only when Cloudflare markers are detected, protected by per-host lockfiles under `.cf_locks/`.
4. Persistent mirror preference tracking (`mirror_state.json`) and optional BEP-15 UDP tracker live scraping + metadata caching (`magnet_meta_cache.json`).

---

## Included Files

- [`nova_core.py`](./nova_core.py) — Shared HTTP/TLS/Byparr solver, mirror failover, UDP tracker scraper, and magnet enricher.
- [`cf_helper.py`](./cf_helper.py) — Minimal drop-in shim exposing `retrieve_url`, `download_file`, and `get_download_headers` via `nova_core`.
- [`requirements.txt`](./requirements.txt) — `beautifulsoup4>=4.12.0` (required by `btdirectory.py`, `damagnet.py`, `extratorrent.py`, `torrent9.py`, `x1337x.py`) and optional `curl_cffi>=0.7.0`.
- `engines/` (`15` plugins):
  - `bt4g.py`
  - `btdirectory.py`
  - `damagnet.py`
  - `extratorrent.py`
  - `eztv.py`
  - `therarbg.py`
  - `torlock.py`
  - `torrent9.py`
  - `torrentdownload.py`
  - `torrentdownloads.py`
  - `torrentfunk.py`
  - `torrentquest.py`
  - `uindex.py`
  - `x1337x.py`
  - `megasearch.py` — Optional InfoHash-merging aggregator across available engines in `engines/`.

---

## Installation (Opt-In for Self-Hosted Users)

1. Run **Byparr** on `http://127.0.0.1:8191` (see [`../../04_ThePhaseless_Byparr/`](../../04_ThePhaseless_Byparr/) for our concurrency-cap and `networkidle` timeout improvements).
2. Install Python dependencies into the Python environment used by qBittorrent `nova3`:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `nova_core.py` and `cf_helper.py` alongside qBittorrent's `nova3` root (`helpers.py` / `novaprinter.py`), and copy desired files from `engines/` into `nova3/engines/`.
4. All JSON caches (`cf_cookies.json`, `mirror_state.json`, `magnet_meta_cache.json`) are generated dynamically at runtime — no pre-seeded cookies, credentials, or passkeys are shipped.
