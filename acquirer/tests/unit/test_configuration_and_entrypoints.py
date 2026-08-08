from acquirer.configuration import AppSettings, create_application
from acquirer.entrypoints import acquire_source_entrypoint


def test_app_settings_reads_environment(monkeypatch) -> None:
    monkeypatch.setenv("ACQUIRER_SOURCE_ID", "src-env-42")
    monkeypatch.setenv("ACQUIRER_SOURCE_TYPE", "youtube_video")
    monkeypatch.setenv("ACQUIRER_REMOTE_URI", "https://example.com/video")
    monkeypatch.setenv("ACQUIRER_LOCAL_URI", "/tmp/video.mp4")

    settings = AppSettings.from_env()

    assert settings.source_id == "src-env-42"
    assert settings.source_type.value == "youtube_video"
    assert settings.remote_uri == "https://example.com/video"
    assert settings.local_uri == "/tmp/video.mp4"


def test_entrypoint_uses_composition_root(monkeypatch) -> None:
    captured = {}

    class StubUseCase:
        def execute(self, **kwargs):
            captured["kwargs"] = kwargs
            return {"status": "ok"}

    class StubSettings:
        source_id = "src-123"
        source_type = type("Type", (), {"value": "youtube_video"})()
        remote_uri = "https://example.com/watch"
        local_uri = "/tmp/watch.mp4"

    class StubCompositionRoot:
        def build_app(self):
            return StubUseCase()

    monkeypatch.setattr("acquirer.entrypoints.acquire_source.CompositionRoot", StubCompositionRoot)

    result = acquire_source_entrypoint(settings=StubSettings())

    assert captured["kwargs"]["source_id"] == "src-123"
    assert captured["kwargs"]["source_type"].value == "youtube_video"
    assert result == {"status": "ok"}
