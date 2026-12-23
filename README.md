<div align="center">

<img src="assets/banner.png" alt="qbittorrent-search-plugins-pack" width="100%" />

<p>
  <a href="https://ko-fi.com/0ozrx"><img src="https://img.shields.io/badge/Ko--fi-Support-FF5E5B?style=flat-square&logo=ko-fi&logoColor=white" alt="Support on Ko-fi" /></a>
  <a href="https://github.com/0ozrx/qbittorrent-search-plugins-pack/stargazers"><img src="https://img.shields.io/github/stars/0ozrx/qbittorrent-search-plugins-pack?style=flat-square&logo=github&color=eab308" alt="GitHub Stars" /></a>
  <img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.9+" />
  <img src="https://img.shields.io/badge/qBittorrent-4.6%2B%20%7C%205.x-2F67BA?style=flat-square&logo=qbittorrent&logoColor=white" alt="qBittorrent 4.6+ / 5.x" />
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-GPL--3.0-blue?style=flat-square" alt="GPL-3.0" /></a>
</p>

**25 pure-stdlib qBittorrent search plugins (`engines/`)** + optional **12-engine Byparr bridge (`optional_byparr_bridge/`)**.  
No Jackett, no Prowlarr, no pip installs, no passkeys.

[Install](#install) • [Plugins (25)](#pure-stdlib-plugins-25) • [Byparr Bridge (12)](#optional-byparr-bridge-12) • [Upstream PRs](#upstream-prs) • [Support](#support)

</div>

---

## Install

1. In **qBittorrent** -> **Search** -> **Search plugins...** -> **Install a new one** -> **Web link**.
2. Paste any **[Download]** link from the tables below.

<details>
<summary><b>Terminal batch install (Windows / Linux / macOS)</b></summary>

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

## Pure-Stdlib Plugins (`25`)

Python 3 stdlib + qBittorrent `helpers.py` / `novaprinter.py` only. Tested with `nova2.py --capabilities` and `-W error::SyntaxWarning`.

### General, Movies, TV & Archives (`17`)

| Engine | Site | Link | Notes |
| --- | --- | :---: | --- |
| **BitSearch** | `bitsearch.eu` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/bitsearch.py) | `v2.0` • JSON API (`page 1..3`) |
| **FileMood** | `filemood.com` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/filemood.py) | `v1.2` • Passkey tracker removed; 1 page/search |
| **Internet Archive** | `archive.org` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/internetarchive.py) | `v2.1` • Rare & public-domain films JSON API |
| **KickassTorrents** | `katcr.to` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/kickasstorrents.py) | `v1.3` • Parallel magnet resolver |
| **Knaben** | `knaben.org` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/knaben.py) | `v2.1` • Multi-tracker JSON POST API |
| **LimeTorrents** | `limetorrents.lol` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/limetorrents.py) | `v1.3` • `HTMLParser` + magnet fallback |
| **Peerflix** | `addon.peerflix.mov` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/peerflix.py) | `v1.0` • EN/ES Stremio JSON endpoint |
| **RARBG Dump** | `rarbgdump.com` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/rarbgdump.py) | `v1.00` • Public RARBG mirror API |
| **showRSS** | `showrss.info` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/showrss.py) | `v2.0` • TV XML RSS feed |
| **SolidTorrents** | `solidtorrents.eu` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/solidtorrents.py) | `v3.0` • Shares backend with `bitsearch.eu` |
| **StremThru Torz** | `stremthru.13377001.xyz` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/stremthru.py) | `v1.0` • Cinemeta + StremThru JSON |
| **The Black Hole Bay** | `theblackholebay.lol` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/theblackholebay.py) | `v1.0` • BSD-3-Clause standalone |
| **TorrentGalaxy** | `torrentgalaxy.one` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/torrentgalaxy.py) | `v1.1` • Updated domain & parser |
| **Torrentio** | `torrentio.strem.fun` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/torrentio.py) | `v1.0` • Cinemeta + Stremio JSON |
| **TorrentKitty** | `torrentkitty.tv` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/torrentkitty.py) | `v2.2` • `HTMLParser` magnet index |
| **TorrentsDB** | `torrentsdb.com` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/torrentsdb.py) | `v1.0` • TorrentsDB JSON endpoint |
| **Trove Search** | `trovesearch.org` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/trovesearch.py) | `v1.0` • BSD-3-Clause standalone |

### Spanish & Russian (`4`)

| Engine | Site | Link | Notes |
| --- | --- | :---: | --- |
| **DivxTotal** | `divxtotal.foo` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/divxtotal.py) | `v2.0` • MIT • Spanish `.torrent` links |
| **BigFANGroup** | `bigfangroup.org` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/bigfangroup.py) | `v2.0` • `cp1251` + mirror failover |
| **MegaPeer** | `megapeer.vip` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/megapeer.py) | `v2.0` • `cp1251` + mirror failover |
| **NoNaMe Club** | `nnmclub.to` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/nonameclub.py) | `v2.0` • `POST cp1251` + mirror failover |

### Anime (`4`)

| Engine | Site | Link | Notes |
| --- | --- | :---: | --- |
| **Anibt** | `anibt.net` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/anibt.py) | `v1.0` • XML feed |
| **Anime Tosho** | `animetosho.net` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/animetosho.py) | `v1.0` • Direct HTML parser |
| **SeaDex** | `seadex.moe` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/seadex.py) | `v1.00` • Canonical anime releases |
| **Tsukihime** | `tsukihime.org` | [📥 Download](https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/tsukihime.py) | `v1.01` • MIT (`dominc8`) • Parallel magnets |

---

## Optional Byparr Bridge (`12`)

For Cloudflare-gated sites (`1337x`, `bt4g`, `btdirectory`, `damagnet`, `extratorrent`, `therarbg`, `torrent9`, `torrentdownload`, `torrentdownloads`, `torrentquest`, `uindex`, plus `megasearch`), see **[`optional_byparr_bridge/`](./optional_byparr_bridge/README.md)**. Requires local **Byparr** (`127.0.0.1:8191/v1`) and `pip install -r optional_byparr_bridge/requirements.txt`.

---

## Upstream PRs

| Repo | Scope | Link |
| --- | --- | --- |
| `qbittorrent/search-plugins` | 15 new plugins on wiki | [#554](https://github.com/qbittorrent/search-plugins/pull/554) |
| `ThePhaseless/Byparr` | Browser concurrency & `networkidle` caps | [#474](https://github.com/ThePhaseless/Byparr/pull/474) |
| `LightDestory/qBittorrent-Search-Plugins` | 5 individual fix PRs | [#44](https://github.com/LightDestory/qBittorrent-Search-Plugins/pull/44) • [#45](https://github.com/LightDestory/qBittorrent-Search-Plugins/pull/45) • [#46](https://github.com/LightDestory/qBittorrent-Search-Plugins/pull/46) • [#47](https://github.com/LightDestory/qBittorrent-Search-Plugins/pull/47) • [#48](https://github.com/LightDestory/qBittorrent-Search-Plugins/pull/48) |
| `BurningMop/qBittorrent-Search-Plugins` | `bitsearch` API & `divxtotal.foo` (MIT) | [#44](https://github.com/BurningMop/qBittorrent-Search-Plugins/pull/44) |
| `DrPurp/eztvx-qbittorrent-plugin` | Cinemeta IMDb fallback + magnet fix | [#2](https://github.com/DrPurp/eztvx-qbittorrent-plugin/pull/2) |

---

## Support

If this saved you time fixing dead search plugins or hunting for rare releases:

<p>
  <a href="https://ko-fi.com/0ozrx"><img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="Support me on Ko-fi" /></a>
</p>

Broken plugin or mirror update? [Open an issue](https://github.com/0ozrx/qbittorrent-search-plugins-pack/issues/new/choose) or leave a ⭐ Star.

---

## License

**GNU GPL v3** ([`LICENSE`](./LICENSE)). Upstream MIT (`BurningMop`, `dominc8`, `tolotp`) and BSD-3-Clause headers are preserved inside each file.
