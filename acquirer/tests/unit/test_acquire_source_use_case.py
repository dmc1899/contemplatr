from acquirer.application.use_cases.acquire_source import AcquireSourceUseCase
from acquirer.domain.models import SourceType


class StubRepository:
    def __init__(self) -> None:
        self.saved = None

    def save(self, record):
        self.saved = record
        return record


class StubDownloader:
    def download(self, remote_uri: str, destination: str) -> str:
        return f"{destination}/downloaded.txt"


class StubStorage:
    def save_bytes(self, path: str, content: bytes) -> str:
        return path

    def save_text(self, path: str, text: str) -> str:
        return path


def test_acquire_source_use_case_saves_record_with_plan() -> None:
    repository = StubRepository()
    downloader = StubDownloader()
    storage = StubStorage()
    use_case = AcquireSourceUseCase(
        repository=repository,
        downloader=downloader,
        storage=storage,
    )

    source = use_case.execute(
        source_id="src-777",
        source_type=SourceType.YOUTUBE_VIDEO,
        remote_uri="https://example.com/video",
        local_uri="/tmp/video.mp4",
    )

    assert source.source_id == "src-777"
    assert source.status == "pending"
    assert source.metadata["acquisition_plan"] == ["transcript", "audio", "video"]
    assert source.metadata["downloaded_path"] == "/tmp/video.mp4/downloaded.txt"
    assert source.metadata["stored_path"] == "/tmp/video.mp4"
    assert source.local_uri == "/tmp/video.mp4"
    assert repository.saved == source
