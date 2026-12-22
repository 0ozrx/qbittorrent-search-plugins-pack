# Standalone Pure-Stdlib qBittorrent Search Plugins Pack (`25` Engines)

This package contains **25 pure Python 3 standard-library** qBittorrent search plugins inside [`engines/`](./engines/).

- **Zero external packages**: uses Python 3 standard library + qBittorrent's built-in `helpers.py` and `novaprinter.py` only.
- **Zero external servers**: does **not** require Jackett, Prowlarr, FlareSolverr, or Byparr.
- **Clean & Verified**:
  - Passed `ast.parse`, zero `SyntaxWarning`s (`python -W error::SyntaxWarning`), zero private passkeys or user data.
  - Passed stock `nova2.py --capabilities` (`RC: 0`, empty `stderr`, all capabilities enumerated).
  - Properly licensed under GNU GPL v3 ([`LICENSE`](./LICENSE)), preserving upstream MIT / BSD-3-Clause notices per file.

*(If you also run Byparr locally and want Cloudflare-gated engines like `1337x`, `bt4g`, `extratorrent`, `uindex`, etc., see the separate opt-in [`optional_byparr_bridge/`](./optional_byparr_bridge/) folder — keep that separate if publishing strictly stdlib plugins for the qBittorrent wiki!)*

---

## Included Pure-Stdlib Plugins (`engines/`)

### General / Films / TV / Multilingual
| Plugin | Target Site | Categories | Notes |
|---|---|---|---|
| `bitsearch.py` | `https://bitsearch.eu` | anime, books, games, movies, music, software, tv | Official JSON search API (`page 1..3`) |
| `solidtorrents.py` | `https://solidtorrents.eu` | anime, books, games, movies, music, software, tv | Note: `solidtorrents.eu/api/v1/search` currently mirrors `bitsearch.eu/api/v1/search` |
| `torrentgalaxy.py` | `https://torrentgalaxy.one` | anime, books, games, movies, music, software, tv | Updated domain & HTML parser |
| `kickasstorrents.py` | `https://katcr.to/` | anime, games, movies, music, software, tv | Bounded pagination + concurrent magnet lookup |
| `limetorrents.py` | `https://www.limetorrents.lol/` | anime, games, movies, music, software, tv | `HTMLParser` + magnet resolution |
| `filemood.py` | `https://filemood.com/` | all | Clean public trackers (passkey removed), single-page query to avoid 429 |
| `knaben.py` | `https://knaben.org` | movies, tv | Multi-source JSON POST API (`api.knaben.org`) |
| `rarbgdump.py` | `https://rarbgdump.com` | movies, tv | Public RARBG dump API |
| `internetarchive.py` | `https://archive.org` | movies, tv | `advancedsearch.php` JSON API (great for classic/public-domain films) |
| `theblackholebay.py` | `https://theblackholebay.lol` | books, games, movies, music, software, tv | Standalone plugin (BSD 3-Clause header) |
| `trovesearch.py` | `https://trovesearch.org` | all | Standalone plugin (BSD 3-Clause header) |
| `torrentkitty.py` | `https://www.torrentkitty.tv` | all | Stdlib `HTMLParser` magnet index |
| `showrss.py` | `https://showrss.info` | tv | Stdlib XML RSS feed parser |
| `torrentio.py` | `https://torrentio.strem.fun` | movies, tv | Public Stremio-style catalog aggregator |
| `stremthru.py` | `https://stremthru.13377001.xyz` | movies, tv | Public StremThru Torz endpoint |
| `torrentsdb.py` | `https://torrentsdb.com` | movies, tv | Public TorrentsDB addon endpoint |
| `peerflix.py` | `https://addon.peerflix.mov` | movies, tv | Public Peerflix endpoint (strong EN/ES coverage) |

### Regional (Russian & Spanish)
| Plugin | Target Site | Categories | Notes |
|---|---|---|---|
| `divxtotal.py` | `https://www.divxtotal.foo` | movies, tv | Spanish films/series (`divxtotal.foo`, MIT license) |
| `nonameclub.py` | `https://nnmclub.to` | movies, tv | POST `windows-1251` tracker search + `.torrent` download with mirrors |
| `bigfangroup.py` | `https://bigfangroup.org` | movies, tv | `windows-1251` AJAX browse + `.torrent` download with mirrors |
| `megapeer.py` | `https://megapeer.vip` | movies, tv | `windows-1251` search + `.torrent` download with mirrors |

### Anime
| Plugin | Target Site | Categories | Notes |
|---|---|---|---|
| `anibt.py` | `https://anibt.net` | anime, books, music | Clean standalone anime engine |
| `animetosho.py` | `https://animetosho.net` | anime | Clean standalone Anime Tosho engine |
| `seadex.py` | `https://seadex.moe` | anime | Curated anime releases (note: matches canonical anime entries) |
| `tsukihime.py` | `https://tsukihime.org` | anime | Standalone Tsukihime index |

---

## License & Upstream Attribution

This repository is licensed under **GNU GPL v3** (see [`LICENSE`](./LICENSE)). Individual MIT and BSD-3-Clause plugins preserve their original copyright holders and license headers inside each file (`BurningMop`, `dominc8`, `tolotp`).
*(Note: our `eztvx.py` Cinemeta & magnet-URI fix is submitted directly via upstream PR [DrPurp/eztvx-qbittorrent-plugin#2](https://github.com/DrPurp/eztvx-qbittorrent-plugin/pull/2) rather than mirrored here.)*

### Direct qBittorrent Install (`Search` -> `Search plugins...` -> `Install a new one` -> `Web link`)

Every plugin inside [`engines/`](./engines/) can be installed individually via:
`https://raw.githubusercontent.com/0ozrx/qbittorrent-search-plugins-pack/main/engines/<plugin>.py`
