from __future__ import annotations

import os
from dataclasses import dataclass

from acquirer.domain.models import SourceType


@dataclass(frozen=True)
class AppSettings:
    source_id: str
    source_type: SourceType
    remote_uri: str
    local_uri: str

    @classmethod
    def from_env(cls) -> "AppSettings":
        return cls(
            source_id=os.getenv("ACQUIRER_SOURCE_ID", "demo-source"),
            source_type=SourceType(os.getenv("ACQUIRER_SOURCE_TYPE", "generic")),
            remote_uri=os.getenv("ACQUIRER_REMOTE_URI", ""),
            local_uri=os.getenv("ACQUIRER_LOCAL_URI", ""),
        )
