from __future__ import annotations

from typing import Protocol


class Downloader(Protocol):
    """Port for retrieving content from a remote source."""

    def download(self, remote_uri: str, destination: str) -> str:
        ...
