"""Backward-compatible shim delegating to nova_core (single source of truth)."""

from nova_core import (  # noqa: F401
    download_file,
    get_download_headers,
    retrieve_url,
)
