from dataclasses import asdict

from acquirer.domain.models import SourceRecord, SourceType
from acquirer.domain.services.acquisition_priority import (
    determine_acquisition_plan,
    get_next_acquisition_step,
)


def test_source_record_keeps_remote_and_local_distinct() -> None:
    source = SourceRecord(
        source_id="src-001",
        source_type=SourceType.YOUTUBE_VIDEO,
        remote_uri="https://example.com/watch?v=123",
        local_uri="/tmp/example.mp4",
    )

    payload = asdict(source)

    assert payload["remote_uri"] == "https://example.com/watch?v=123"
    assert payload["local_uri"] == "/tmp/example.mp4"
    assert payload["remote_uri"] != payload["local_uri"]


def test_determine_acquisition_plan_prefers_transcript_then_audio_then_video() -> None:
    plan = determine_acquisition_plan(
        available_content=["transcript", "audio", "video"],
        preferred_order=("transcript", "audio", "video"),
    )

    assert plan == ["transcript", "audio", "video"]


def test_get_next_acquisition_step_uses_first_missing_step() -> None:
    step = get_next_acquisition_step("transcript", ["transcript", "video"])

    assert step == "audio"
