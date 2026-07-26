from diarization_service import diarize_transcript


def test_diarize_transcript_uses_prefix_to_switch_speakers() -> None:
    transcript_segments = [
        {"text": "Hello there", "start": 0.0, "duration": 1.0},
        {"text": ">> Good morning", "start": 1.0, "duration": 1.0},
        {"text": "How are you?", "start": 2.0, "duration": 1.0},
        {"text": ">> I'm fine", "start": 3.0, "duration": 1.0},
    ]

    diarized = diarize_transcript(transcript_segments)

    assert diarized[0]["speaker"] == "SPEAKER_00"
    assert diarized[1]["speaker"] == "SPEAKER_01"
    assert diarized[2]["speaker"] == "SPEAKER_01"
    assert diarized[3]["speaker"] == "SPEAKER_02"
    assert diarized[1]["text"] == "Good morning"
    assert diarized[3]["text"] == "I'm fine"


def test_diarize_transcript_defaults_to_a_single_speaker_when_no_prefixes_are_present() -> None:
    transcript_segments = [
        {"text": "A single speaker line", "start": 0.0, "duration": 1.0},
        {"text": "Another line", "start": 1.0, "duration": 1.0},
    ]

    diarized = diarize_transcript(transcript_segments)

    assert [segment["speaker"] for segment in diarized] == ["SPEAKER_00", "SPEAKER_00"]
    assert [segment["text"] for segment in diarized] == ["A single speaker line", "Another line"]
