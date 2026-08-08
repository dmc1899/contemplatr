from __future__ import annotations

from typing import Protocol


class Storage(Protocol):
    """Port for persisting downloaded content and metadata."""

    def save_bytes(self, path: str, content: bytes) -> str:
        ...

    def save_text(self, path: str, text: str) -> str:
        ...
