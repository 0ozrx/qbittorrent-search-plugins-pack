# Contributing Guidelines

Thanks for helping expand and maintain clean, reliable qBittorrent search plugins!

## Rules for `engines/` (Pure-Stdlib Plugins)

1. **Zero third-party dependencies:** Use **only** Python 3 standard library (`>= 3.9`) plus qBittorrent's `helpers` and `novaprinter` modules.
2. **One concern per Pull Request:** Submit one fix or one new plugin per PR so changes are easy to review.
3. **Preserve upstream licenses & headers:** Keep `# VERSION:`, `# AUTHORS:`, `# CONTRIBUTORS:`, and original MIT/BSD/GPL copyright blocks intact.
4. **No secrets or personal passkeys:** Never include private tracker cookies, API keys, or hardcoded passkey trackers in magnet fallbacks.
5. **Bound your pagination:** Never leave an unbounded `while True:` loop that hangs qBittorrent's search UI.

## Verification Checklist Before Submitting

Run with stock qBittorrent `nova3` (`helpers.py` + `novaprinter.py` on `PYTHONPATH`, without `nova_core`):

```bash
python -W error::SyntaxWarning -m py_compile engines/<your_plugin>.py
python -W error::SyntaxWarning /path/to/nova3/nova2.py --capabilities
```
