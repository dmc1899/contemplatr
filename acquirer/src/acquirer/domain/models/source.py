from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Literal


class SourceType(str, Enum):
    """Supported source categories."""

    YOUTUBE_VIDEO = "youtube_video"
    IMAGE = "image"
    PDF = "pdf"
    EBOOK = "ebook"
    AUDIO_FILE = "audio_file"
    GENERIC = "generic"
    PAGINATED_WEBPAGE = "paginated_webpage"


@dataclass(frozen=True)
class SourceRecord:
    """Immutable source record with remote provenance and optional local copy."""

    source_id: str
    source_type: SourceType = SourceType.GENERIC
    remote_uri: str = ""
    local_uri: str = ""
    title: str = ""
    status: Literal["draft", "pending", "acquired", "partial", "failed"] = "draft"
    metadata: dict[str, Any] = field(default_factory=dict)
    case_id: str | None = None
    acquired_by: str = ""
    content_type_acquired: Literal["transcript", "audio", "video", "other"] | None = None

    def has_local_copy(self) -> bool:
        return bool(self.local_uri)

    def has_remote_origin(self) -> bool:
        return bool(self.remote_uri)
