<div align="center">

<img src="assets/banner.svg" alt="qBittorrent Search Plugins Pack" width="100%" />

<p>
  <a href="https://github.com/0ozrx/qbittorrent-search-plugins-pack/stargazers"><img src="https://img.shields.io/github/stars/0ozrx/qbittorrent-search-plugins-pack?style=for-the-badge&logo=github&color=eab308" alt="GitHub Stars" /></a>
  <a href="https://github.com/0ozrx/qbittorrent-search-plugins-pack/commits/main"><img src="https://img.shields.io/github/last-commit/0ozrx/qbittorrent-search-plugins-pack?style=for-the-badge&color=22c55e" alt="Last Commit" /></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-GPL--3.0-blue?style=for-the-badge" alt="License: GPL-3.0" /></a>
  <img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.9+" />
  <img src="https://img.shields.io/badge/qBittorrent-v4.6%2B%20%7C%20v5.x-2F67BA?style=for-the-badge&logo=qbittorrent&logoColor=white" alt="qBittorrent v4.6+ / v5.x" />
  <img src="https://img.shields.io/badge/Pure--Stdlib%20Engines-25-10b981?style=for-the-badge" alt="25 Pure-Stdlib Engines" />
  <img src="https://img.shields.io/badge/Optional%20Byparr%20Bridge-12-06b6d4?style=for-the-badge" alt="12 Optional Byparr Bridge Engines" />
</p>

<h3>Fast, clean, drop-in search plugins for qBittorrent — built with zero bloat and tested end-to-end.</h3>

<p>
  <a href="#-quick-install">⚡ Quick Install</a> •
  <a href="#-25-pure-stdlib-plugins-engines">📦 25 Pure-Stdlib Plugins</a> •
  <a href="#%EF%B8%8F-optional-byparr-cloudflare-bridge-12-engines">🛡️ Byparr Bridge (12)</a> •
  <a href="#-architecture">🧭 Architecture</a> •
  <a href="#-upstream-contributions">🚀 Upstream PRs</a> •
  <a href="#%EF%B8%8F-license--attribution">⚖️ License</a>
</p>

</div>

---

## ✨ Why This Pack?

Most community plugin lists break silently due to dead domains, unbounded pagination loops, missing dependencies, or Cloudflare challenges. Every engine in [`engines/`](./engines/) is:

- **100% Pure Python 3 Standard Library** (`helpers.py` + `novaprinter.py` only — **no** `pip install`, **no** Jackett/Prowlarr needed).
- **Drop-In Verified**: tested directly against stock qBittorrent `nova2.py --capabilities`, `python -W error::SyntaxWarning`, and live `search()` / `download_torrent()` runs.
- **Built for Rare, Classic & Broad Coverage**: JSON/XML APIs & clean `HTMLParser` scrapers covering mainstream movies/TV, rare archive cinema (`archive.org`, `rarbgdump`, `knaben`), Stremio endpoints, anime, and Spanish/Russian trackers.
- **Clean & Privacy-Safe**: zero personal cookies, zero third-party passkey trackers, bounded pagination to avoid timeouts.

> 💡 **Want Cloudflare-gated sites (`1337x`, `bt4g`, `extratorrent`, `uindex`, etc.) too?**  
> Keep pure-stdlib installs clean, or opt into the separate self-hosted [`optional_byparr_bridge/`](./optional_byparr_bridge/) companion bundle powered by **Byparr**.

---

## ⚡ Quick Install

### Option A — 1-Click Direct URL in qBittorrent GUI (Recommended)
1. Open **qBittorrent** -> **Search** tab -> **Search plugins...** (bottom right).
2. Click **Install a new one** -> **Web link**.
3. Copy any **[📥 Install Link]** from the tables below and paste it directly!

### Option B — Install All 25 Pure-Stdlib Engines via Terminal
<details>
<summary><b>Click to expand Windows PowerShell / Linux / macOS one-liners</b></summary>

**Windows (PowerShell):**
```powershell
$dst = "$env:LOCALAPPDATA\qBittorrent\nova3\engines"; New-Item -ItemType Directory -Force $dst | Out-Null
$tmp = Join-Path $env:TEMP "qbt-pack.zip"
Invoke-WebRequest "https://github.com/0ozrx/qbittorrent-search-plugins-pack/archive/refs/heads/main.zip" -OutFile $tmp
Expand-Archive $tmp "$env:TEMP\qbt-pack" -Force
Copy-Item "$env:TEMP\qbt-pack\qbittorrent-search-plugins-pack-main\engines\*.py" $dst -Force
```

**Linux / macOS:**
```bash
ENG_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/qBittorrent/nova3/engines"
mkdir -p "$ENG_DIR" && curl -fsSL https://github.com/0ozrx/qbittorrent-search-plugins-pack/archive/refs/heads/main.tar.gz | \
tar -xz --strip-components=2 -C "$ENG_DIR" "qbittorrent-search-plugins-pack-main/engines"
```

</details>

---

## 📦 25 Pure-Stdlib Plugins (`engines/`)

> Zero dependencies outside Python 3 stdlib + stock `helpers.py` / `novaprinter.py`. Safe to mix directly into any qBittorrent setup.

### 🎬 Movies, TV, Rare Archive & Multi-Source (`17`)

| Engine | Target Site | Version | Categories | Install Link | Compatibility & Notes |
| --- | --- | :---: | --- | :---: | --- |
| 🌐 **BitSearch** | `bitsearch.eu` | `2.0` | `all` `movies` `tv` `anime` `music` `games` `books` `software` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/bitsearch.py) | ✔️ qbt 4.6+ / 5.x • Official JSON API (`page 1..3`) |
| 🌐 **FileMood** | `filemood.com` | `1.2` | `all` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/filemood.py) | ✔️ qbt 4.6+ / 5.x • Clean public trackers (passkey removed); 1 page/search |
| 🌐 **Internet Archive** | `archive.org` | `2.1` | `all` `movies` `tv` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/internetarchive.py) | ✔️ qbt 4.6+ / 5.x • Archive.org JSON API; great for rare & classic films |
| 🌐 **KickassTorrents** | `katcr.to` | `1.3` | `all` `movies` `tv` `anime` `music` `games` `software` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/kickasstorrents.py) | ✔️ qbt 4.6+ / 5.x • Parallel magnet resolver + bounded pagination |
| 🌐 **Knaben** | `knaben.org` | `2.1` | `all` `movies` `tv` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/knaben.py) | ✔️ qbt 4.6+ / 5.x • Official multi-tracker JSON POST API |
| 🌐 **LimeTorrents** | `limetorrents.lol` | `1.3` | `all` `movies` `tv` `anime` `music` `games` `software` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/limetorrents.py) | ✔️ qbt 4.6+ / 5.x • Stdlib `HTMLParser` + detail magnet fallback |
| 🌐 **Peerflix** | `addon.peerflix.mov` | `1.0` | `all` `movies` `tv` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/peerflix.py) | ✔️ qbt 5.1.x / Python 3.9+ • Cinemeta + Peerflix JSON (EN/ES) |
| 🌐 **RARBG Dump** | `rarbgdump.com` | `1.00` | `all` `movies` `tv` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/rarbgdump.py) | ✔️ qbt 4.6+ / 5.x • Public RARBG archive mirror API |
| 🌐 **showRSS** | `showrss.info` | `2.0` | `all` `tv` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/showrss.py) | ✔️ qbt 4.6+ / 5.x • Stdlib XML RSS feed parser (recent TV releases) |
| 🌐 **SolidTorrents** | `solidtorrents.eu` | `3.0` | `all` `movies` `tv` `anime` `music` `games` `books` `software` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/solidtorrents.py) | ✔️ qbt 4.6+ / 5.x • Note: shares backend index with `bitsearch.eu` |
| 🌐 **StremThru Torz** | `stremthru.13377001.xyz` | `1.0` | `all` `movies` `tv` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/stremthru.py) | ✔️ qbt 5.1.x / Python 3.9+ • Cinemeta + StremThru JSON endpoint |
| 🌐 **The Black Hole Bay** | `theblackholebay.lol` | `1.0` | `all` `movies` `tv` `music` `games` `books` `software` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/theblackholebay.py) | ✔️ qbt 5.1.x / Python 3.9+ • Pure stdlib (BSD-3-Clause) |
| 🌐 **TorrentGalaxy** | `torrentgalaxy.one` | `1.1` | `all` `movies` `tv` `anime` `music` `games` `books` `software` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/torrentgalaxy.py) | ✔️ qbt 4.6+ / 5.x • Updated domain + bounded HTML parser |
| 🌐 **Torrentio** | `torrentio.strem.fun` | `1.0` | `all` `movies` `tv` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/torrentio.py) | ✔️ qbt 5.1.x / Python 3.9+ • Cinemeta + public Stremio JSON API |
| 🌐 **TorrentKitty** | `torrentkitty.tv` | `2.2` | `all` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/torrentkitty.py) | ✔️ qbt 4.6+ / 5.x • Stdlib `HTMLParser` DHT/magnet index |
| 🌐 **TorrentsDB** | `torrentsdb.com` | `1.0` | `all` `movies` `tv` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/torrentsdb.py) | ✔️ qbt 5.1.x / Python 3.9+ • Public TorrentsDB JSON endpoint |
| 🌐 **Trove Search** | `trovesearch.org` | `1.0` | `all` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/trovesearch.py) | ✔️ qbt 5.1.x / Python 3.9+ • Pure stdlib (BSD-3-Clause) |

---

### 🌍 Regional Trackers — Spanish & Russian (`4`)

| Engine | Target Site | Version | Categories | Install Link | Compatibility & Notes |
| --- | --- | :---: | --- | :---: | --- |
| 🇪🇸 **DivxTotal** | `divxtotal.foo` | `2.0` | `all` `movies` `tv` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/divxtotal.py) | ✔️ MIT License • Spanish catalog; resolves base64 `.torrent` links |
| 🇷🇺 **BigFANGroup** | `bigfangroup.org` | `2.0` | `all` `movies` `tv` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/bigfangroup.py) | ✔️ `windows-1251` AJAX search + mirror failover + `.torrent` |
| 🇷🇺 **MegaPeer** | `megapeer.vip` | `2.0` | `all` `movies` `tv` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/megapeer.py) | ✔️ `windows-1251` parser + mirror failover + `.torrent` |
| 🇷🇺 **NoNaMe Club** | `nnmclub.to` | `2.0` | `all` `movies` `tv` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/nonameclub.py) | ✔️ `POST cp1251` tracker search + mirror failover + `.torrent` |

---

### ⛩️ Anime Specialists (`4`)

| Engine | Target Site | Version | Categories | Install Link | Compatibility & Notes |
| --- | --- | :---: | --- | :---: | --- |
| 🌐 **Anibt** | `anibt.net` | `1.0` | `all` `anime` `books` `music` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/anibt.py) | ✔️ Pure stdlib XML feed; avoids Win10 TLS 1.3 gap |
| 🌐 **Anime Tosho** | `animetosho.net` | `1.0` | `all` `anime` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/animetosho.py) | ✔️ Direct HTML feed avoids API challenge loop |
| 🌐 **SeaDex** | `seadex.moe` | `1.00` | `all` `anime` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/seadex.py) | ✔️ Curated canonical anime releases (`seadex.moe` API) |
| 🌐 **Tsukihime** | `tsukihime.org` | `1.01` | `all` `anime` | [📥 Install](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/tsukihime.py) | ✔️ MIT License (`dominc8`) • Concurrent magnet resolution |

---

## 🧭 Architecture

```mermaid
flowchart LR
    QBT["qBittorrent (nova3)"] --> STD["25 Pure-Stdlib Plugins (engines/)"]
    QBT -. "Optional Opt-In" .-> BRG["Optional Byparr Bridge (12 Engines)"]
    STD -->|"Direct urllib / JSON / XML"| WEB["Public Trackers & APIs"]
    BRG -->|"Tier 1: TLS + cf_cookies.json (45m)"| CF["Cloudflare-Gated Sites"]
    BRG -->|"Tier 2 Fallback (http://127.0.0.1:8191/v1)"| BYP["Local Byparr Browser Solver"]
    BYP --> CF
```

---

## 🛡️ Optional Byparr Cloudflare Bridge (`12` Engines)

Sites behind Cloudflare Turnstile (`1337x`, `bt4g`, `btdirectory`, `damagnet`, `extratorrent`, `therarbg`, `torrent9`, `torrentdownload`, `torrentdownloads`, `torrentquest`, `uindex`) cannot be solved by stock `urllib`.

They live cleanly separated in **[`optional_byparr_bridge/`](./optional_byparr_bridge/)**:
- Powered by `nova_core.py` + `cf_helper.py` (`45`-minute `cf_cookies.json` cache, mirror failover, BEP-15 UDP live tracker scraper) + optional `megasearch.py` InfoHash-merging aggregator.
- **Prerequisites:** Local **Byparr** (or FlareSolverr API on `127.0.0.1:8191/v1`) + `pip install -r optional_byparr_bridge/requirements.txt`.
- 👉 Read the full setup guide in **[`optional_byparr_bridge/README.md`](./optional_byparr_bridge/README.md)**.

---

## 🚀 Upstream Contributions

Fixes and optimizations from this pack have also been contributed upstream to the original projects:

| Target Project | Contribution | Link |
| --- | --- | --- |
| **qBittorrent Official Wiki** | Added `15` new verified pure-stdlib plugins (`Unofficial-search-plugins.mediawiki`) | [qbittorrent/search-plugins#554](https://github.com/qbittorrent/search-plugins/pull/554) |
| **Byparr** | `MAX_CONCURRENT_BROWSERS` cap & `NETWORKIDLE_TIMEOUT_MS` tail cap + tests | [ThePhaseless/Byparr#474](https://github.com/ThePhaseless/Byparr/pull/474) |
| **LightDestory** | 5 focused fix PRs (`bitsearch`, `torrentgalaxy`, `kickasstorrents`, `limetorrents`, `filemood`) | [#44](https://github.com/LightDestory/qBittorrent-Search-Plugins/pull/44) • [#45](https://github.com/LightDestory/qBittorrent-Search-Plugins/pull/45) • [#46](https://github.com/LightDestory/qBittorrent-Search-Plugins/pull/46) • [#47](https://github.com/LightDestory/qBittorrent-Search-Plugins/pull/47) • [#48](https://github.com/LightDestory/qBittorrent-Search-Plugins/pull/48) |
| **BurningMop** | Rewrote `bitsearch.py` (`bitsearch.eu` API) & `divxtotal.py` (`divxtotal.foo`) under MIT | [BurningMop/qBittorrent-Search-Plugins#44](https://github.com/BurningMop/qBittorrent-Search-Plugins/pull/44) |
| **DrPurp** | Cinemeta IMDb fallback + magnet `download_torrent()` safety for `eztvx.py` | [DrPurp/eztvx-qbittorrent-plugin#2](https://github.com/DrPurp/eztvx-qbittorrent-plugin/pull/2) |

---

## 🤝 Contributing & Reporting Broken Sites

Found a site that changed its domain or HTML layout?
- Open an issue using [`.github/ISSUE_TEMPLATE/broken-plugin.yml`](./.github/ISSUE_TEMPLATE/broken-plugin.yml) or read [`CONTRIBUTING.md`](./CONTRIBUTING.md) before opening a Pull Request.
- If you find this pack helpful for rare films, classic archives, or daily searches, consider leaving a **⭐ Star** so more qBittorrent users can discover it!

---

## ⚖️ License & Attribution

Licensed under **GNU GPL v3** ([`LICENSE`](./LICENSE)).  
Individual MIT and BSD-3-Clause plugins preserve their original copyright holders and headers inside each file (`BurningMop`, `dominc8`, `tolotp`).  
*(Note: our `eztvx.py` fix for `DrPurp` is contributed strictly via [DrPurp/eztvx-qbittorrent-plugin#2](https://github.com/DrPurp/eztvx-qbittorrent-plugin/pull/2) rather than mirrored here.)*
