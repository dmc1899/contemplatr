# Quickstart & Validation Scenarios

**Phase**: 1 (Design & Contracts)  
**Purpose**: Document runnable validation scenarios proving source acquisition works end-to-end

---

## Overview

This quickstart provides validation scenarios that exercise all critical paths of the source acquisition system. Each scenario is independently runnable and validates key architectural components.

**Not Included**: Complete implementation code, service/adapter bodies, migrations, or full test suites (see `tasks.md` for implementation details).

---

## Prerequisites

```bash
# Environment
- Python 3.11+
- uv package manager
- ~500MB free disk space (for test media)

# External Dependencies (pre-configured)
- YouTube API key OR yt-dlp installed
- ffmpeg (for audio extraction)
- pytest (for running tests)

# Setup
$ uv sync
$ export CONTEMPLATR_STORAGE_PATH=/tmp/contemplatr-test-acquisition
$ mkdir -p $CONTEMPLATR_STORAGE_PATH
```

---

## Validation Scenario 1: YouTube Transcript Cascade

**Objective**: Verify YouTube cascade acquisition prioritizes transcript → audio → video

**Test Setup**:
```python
# See contracts/adapter-interface.md for YouTubeAdapter interface
# Using public domain sample video (fictional example)
test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
```

**Execution**:
```bash
$ pytest tests/integration/test_youtube_adapter.py::test_youtube_cascade_transcript_first
```

**Validated Behaviors**:
- ✅ `detect_capabilities()` reports `transcript_available=true`
- ✅ `acquire_cascade()` attempts transcript first (status="acquired", content_type="transcript")
- ✅ Metadata includes `transcript_language`, `transcript_source` (auto/manual)
- ✅ No audio extraction attempted if transcript available
- ✅ No video download occurred
- ✅ `file_path` points to transcript file (.srt or .vtt format)
- ✅ `file_size` < 200KB (typical transcript size)

**Expected Outcome**: Source record with:
```python
Source(
    source_id="xxx",
    source_type="youtube_video",
    status="acquired",
    content_type_acquired="transcript",
    metadata=VideoMetadata(
        transcript_available=True,
        audio_extractable=True,
        content_type_acquired="transcript"
    )
)
```

---

## Validation Scenario 2: YouTube Audio Fallback

**Objective**: Verify cascade falls back to audio extraction when transcript unavailable

**Test Setup**:
```python
# Video without captions (fictional example)
test_url = "https://www.youtube.com/watch?v=no_captions"
```

**Execution**:
```bash
$ pytest tests/integration/test_youtube_adapter.py::test_youtube_cascade_audio_fallback
```

**Validated Behaviors**:
- ✅ `detect_capabilities()` reports `transcript_available=false`, `audio_extractable=true`
- ✅ Transcript acquisition attempted and fails
- ✅ Audio extraction attempted and succeeds
- ✅ `acquire_cascade()` returns content_type="audio"
- ✅ `file_path` points to audio file (.m4a or .mp3)
- ✅ Metadata indicates `source_type="extracted_from_video"`, `transcription_ready=true`

**Expected Outcome**: Source record with:
```python
Source(
    status="acquired",
    content_type_acquired="audio",
    metadata=AudioMetadata(
        source_type="extracted_from_video",
        transcription_ready=True,
        suggested_transcription_method="automatic"
    )
)
```

---

## Validation Scenario 3: YouTube Video Fallback

**Objective**: Verify cascade downloads full video only when transcript and audio unavailable

**Test Setup**:
```python
# Video with audio extraction disabled (fictional constraint)
test_url = "https://www.youtube.com/watch?v=video_only"
```

**Execution**:
```bash
$ pytest tests/integration/test_youtube_adapter.py::test_youtube_cascade_video_fallback
```

**Validated Behaviors**:
- ✅ Transcript acquisition attempted and fails
- ✅ Audio extraction attempted and fails
- ✅ Video download attempted and succeeds
- ✅ `acquire_cascade()` returns content_type="video"
- ✅ `file_size` >= 100MB (typical video)
- ✅ Metadata includes resolution, duration

**Expected Outcome**: Source record with:
```python
Source(
    status="acquired",
    content_type_acquired="video",
    metadata=VideoMetadata(
        resolution="1920x1080",
        duration=600  # seconds
    )
)
```

---

## Validation Scenario 4: Image Text Extractability Detection

**Objective**: Verify image adapter detects OCR capability without performing OCR

**Test Setup**:
```python
# Create test images with and without text
test_image_with_text = "/tmp/screenshot_with_ui_text.png"
test_image_without_text = "/tmp/photo_no_text.jpg"
```

**Execution**:
```bash
$ pytest tests/integration/test_image_adapter.py::test_image_ocr_capability_detection
```

**Validated Behaviors**:
- ✅ `detect_capabilities()` reports `text_extractable_ocr=true/false` per image
- ✅ No actual OCR performed (capability detected, not extracted)
- ✅ Image downloaded and stored locally
- ✅ Metadata includes `ocr_language` if applicable

**Expected Outcome**: Source record with:
```python
Source(
    source_type="image",
    metadata=ImageMetadata(
        filename="screenshot_with_ui_text.png",
        text_extractable_ocr=True,
        ocr_language="en"
    )
)
```

---

## Validation Scenario 5: PDF Text Extraction Detection

**Objective**: Verify PDF adapter detects native vs. OCR-required text extraction

**Test Setup**:
```python
# Create test PDFs: native text, scanned (image-only), mixed
test_pdf_native = "/tmp/report_native_text.pdf"
test_pdf_scanned = "/tmp/scanned_document.pdf"
test_pdf_mixed = "/tmp/mixed_document.pdf"
```

**Execution**:
```bash
$ pytest tests/integration/test_pdf_adapter.py::test_pdf_text_extractability
```

**Validated Behaviors**:
- ✅ Native text PDF: `text_extractable=true`, `extraction_method="native"`
- ✅ Scanned PDF: `text_extractable=false`, `text_extractable_ocr=true`, `extraction_method="ocr"`
- ✅ Mixed PDF: `text_extractable=true` (partial native), `extraction_method="native_and_ocr"`
- ✅ Page count detected correctly
- ✅ PDF downloaded and stored

**Expected Outcome**: Source records with:
```python
# Native text
DocumentMetadata(
    text_extractable=True,
    text_extractable_ocr=False,
    extraction_method="native"
)

# Scanned
DocumentMetadata(
    text_extractable=False,
    text_extractable_ocr=True,
    extraction_method="ocr"
)
```

---

## Validation Scenario 6: Deduplication Detection

**Objective**: Verify source-type-specific deduplication strategies work correctly

**Test Setup**:
```python
# Attempt to acquire same YouTube video twice (by upload_datetime)
# Attempt to acquire same PDF twice (by content hash)
# Attempt to acquire same image twice (by filename + dimensions)
```

**Execution**:
```bash
$ pytest tests/integration/test_deduplication.py::test_dedup_youtube
$ pytest tests/integration/test_deduplication.py::test_dedup_pdf
$ pytest tests/integration/test_deduplication.py::test_dedup_image
```

**Validated Behaviors**:
- ✅ Duplicate detected before acquisition
- ✅ `get_deduplication_signature()` returns matching signature
- ✅ System reports existing source_id with confidence level
- ✅ Investigator can override (force re-acquisition if needed)

**Expected Outcome**:
```python
DeduplicationSignature(
    fields={"upload_datetime": "2026-08-01T12:00:00Z"},
    confidence="high"
)
# Reports: "Duplicate of source_id=xyz (confidence=high)"
```

---

## Validation Scenario 7: Batch Acquisition with Progress Tracking

**Objective**: Verify batch operations acquire 10+ sources with per-source status

**Test Setup**:
```python
# Batch of 10 mixed sources (YouTubes, images, PDFs)
sources = [
    {"url": "youtube_1", "type": "youtube_video"},
    {"url": "youtube_2", "type": "youtube_video"},
    {"path": "/file1.jpg", "type": "image"},
    {"path": "/file2.jpg", "type": "image"},
    {"path": "/report.pdf", "type": "pdf"},
    {"path": "/book.epub", "type": "ebook"},
    {"url": "audio_url", "type": "audio_file"},
    # ... more sources
]
```

**Execution**:
```bash
$ pytest tests/integration/test_batch_acquisition.py::test_batch_10_sources_95_percent_success
```

**Validated Behaviors** (from SC-003):
- ✅ At least 9/10 sources successfully acquired (95%+ success rate)
- ✅ Per-source status reported (success/failure + reason)
- ✅ Total storage estimated (`estimated_storage_used`)
- ✅ Progress trackable per source
- ✅ Failed sources have clear error messages
- ✅ Partial success acceptable with detailed reporting

**Expected Outcome**:
```python
BatchResult(
    total_requested=10,
    successful=10,
    failed=0,
    status_per_source=[
        AcquisitionResult(status="acquired", content_type="transcript"),
        AcquisitionResult(status="acquired", content_type="audio"),
        # ... per source
    ],
    estimated_storage_used="2.3 GB"
)
```

---

## Validation Scenario 8: Exponential Backoff Retry Logic

**Objective**: Verify network failures retried with exponential backoff (1s, 5s, 30s)

**Test Setup**:
```python
# Mock network failures to test retry behavior
# Simulate: success on 2nd attempt (5s retry)
```

**Execution**:
```bash
$ pytest tests/integration/test_retry_strategy.py::test_exponential_backoff_1s_5s_30s
```

**Validated Behaviors**:
- ✅ 1st attempt: Immediate, fails (network error)
- ✅ Wait 1 second, 2nd attempt: Fails again
- ✅ Wait 5 seconds, 3rd attempt: Succeeds
- ✅ Total attempts: 3, final status: "acquired"
- ✅ If all 3 fail: error_message includes specific reason, allows manual retry

**Expected Outcome**:
```python
Source(
    status="acquired",
    # OR if all fail:
    status="failed",
    error_code="network_error",
    error_message="Failed after 3 attempts (1s, 5s, 30s backoff). Last error: Connection timeout."
)
```

---

## Validation Scenario 9: Case-Scoped Access Control

**Objective**: Verify access enforcement: draft sources + case-associated sources

**Test Setup**:
```python
# Create sources:
# - draft_source (investigator_1 acquired, no case)
# - case_source_a (assigned to case_1)
# - case_source_b (assigned to case_2)

investigator_1 = "detective_alice"
investigator_2 = "detective_bob"
case_1 = "case_2026_murder"
case_2 = "case_2026_robbery"

# Assignments: investigator_1 in case_1, investigator_2 in case_2
```

**Execution**:
```bash
$ pytest tests/integration/test_access_control_e2e.py::test_case_scoped_access_enforcement
```

**Validated Behaviors** (from SC-009):
- ✅ investigator_1 CAN access draft_source (acquirer)
- ✅ investigator_2 CANNOT access draft_source (not acquirer)
- ✅ investigator_1 CAN access case_source_a (assigned to case_1)
- ✅ investigator_2 CANNOT access case_source_a (not assigned to case_1)
- ✅ investigator_2 CAN access case_source_b (assigned to case_2)
- ✅ Admin user CAN access all sources
- ✅ Each access attempt logged with investigator_id, timestamp, action

**Expected Outcome**:
```python
# investigator_1 accessing case_source_a
can_access = True
AccessLog(
    investigator_id="detective_alice",
    source_id="case_source_a",
    action="view",
    case_id="case_2026_murder"
)

# investigator_2 accessing case_source_a
can_access = False
denial_reason = "not_assigned_to_case"
```

---

## Validation Scenario 10: Draft Mode to Case Assignment

**Objective**: Verify sources can be acquired in draft mode and assigned to cases later

**Test Setup**:
```python
# Acquire sources without case association
draft_source_1 = acquire(url="youtube_1", case_id=None)  # status=draft
draft_source_2 = acquire(path="/image.jpg", case_id=None)  # status=draft

# Later: assign to case
assign_to_case(draft_source_1, case_id="case_2026_001")
```

**Execution**:
```bash
$ pytest tests/integration/test_draft_mode_workflow.py::test_draft_to_case_assignment
```

**Validated Behaviors** (from FR-013):
- ✅ Sources created with case_id=NULL (draft mode)
- ✅ Draft sources accessible only to acquirer initially
- ✅ Investigator can assign draft to case later
- ✅ After assignment: case_id set, access control enforced per new case
- ✅ case_id transition is atomic (no partial updates)

**Expected Outcome**:
```python
# Before assignment
source.case_id = None
source.status = "acquired"
# Only acquirer has access

# After assignment
source.case_id = "case_2026_001"
source.status = "acquired"
# Case-assigned investigators now have access
```

---

## Validation Scenario 11: Audit Logging - Complete Audit Trail

**Objective**: Verify all access actions logged with 100% accuracy

**Test Setup**:
```python
# Acquire source, then perform multiple access actions
source = acquire(url="youtube_1", case_id="case_2026_001")

# Investigator views metadata
view_source(source.source_id, investigator="detective_alice")

# Investigator downloads content
download_source(source.source_id, investigator="detective_alice")

# Investigator exports in manifest
export_manifest([source.source_id], investigator="detective_bob")
```

**Execution**:
```bash
$ pytest tests/integration/test_audit_logging.py::test_complete_audit_trail
```

**Validated Behaviors** (from SC-004, FR-015):
- ✅ View action logged: access_action="view"
- ✅ Download action logged: access_action="download"
- ✅ Export action logged: access_action="export"
- ✅ Each log has: investigator_id, timestamp, source_id, case_id, action
- ✅ Logs are append-only (immutable)
- ✅ Query by source_id returns all access to that source
- ✅ Query by investigator_id returns all access by that investigator
- ✅ Query by timestamp range returns all access in period

**Expected Outcome**:
```python
AccessLog entries (in order):
1. access_action="view", investigator="alice", timestamp=T1
2. access_action="download", investigator="alice", timestamp=T2
3. access_action="export", investigator="bob", timestamp=T3

# Queries work correctly
get_access_history(source_id="xxx") → [log1, log2, log3]
get_investigator_history("alice") → [log1, log2]
```

---

## Validation Scenario 12: Catalogue Queries Performance

**Objective**: Verify catalogue queries execute in <1 second for 1,000 sources (from SC-006)

**Test Setup**:
```bash
# Create 1,000 sources in catalogue
$ pytest tests/integration/test_catalogue_performance.py::setup_1000_sources

# Then run query benchmarks
```

**Execution**:
```bash
$ pytest tests/integration/test_catalogue_performance.py::test_catalogue_queries_sub_second
```

**Validated Behaviors** (from SC-006):
- ✅ Filter by source_type: <1 second
- ✅ Filter by date range: <1 second
- ✅ Search by filename/metadata: <1 second
- ✅ Full catalogue scan: <2 seconds

**Expected Outcome**:
```
Query: filter(source_type="youtube_video")
Result: 250 sources returned in 0.23 seconds

Query: filter(date_range=("2026-08-01", "2026-08-07"))
Result: 500 sources returned in 0.18 seconds

Query: search(filename="report")
Result: 45 sources returned in 0.12 seconds
```

---

## Running All Validation Scenarios

```bash
# Run all integration tests
$ pytest tests/integration/ -v

# Run with coverage report
$ pytest tests/integration/ --cov=transcriptor.acquisition --cov-report=html

# Expected output: 12 scenarios, 100% pass rate
# Coverage: >85% for domain logic
```

---

## Success Criteria Summary

| Scenario | Validates | Success Metric |
|----------|-----------|---|
| 1-3 | Cascade strategy | YouTube transcript → audio → video |
| 4-5 | Capability detection | Text extractability detected, not extracted |
| 6 | Deduplication | Duplicates detected by type-specific logic |
| 7 | Batch operations | 10 sources with 95%+ success |
| 8 | Retry strategy | Exponential backoff (1s, 5s, 30s) |
| 9 | Access control | Case-scoped enforcement 100% accurate |
| 10 | Draft workflow | Draft→case assignment working |
| 11 | Audit logging | All access logged with 100% accuracy |
| 12 | Performance | Catalogue queries <1s for 1,000 sources |

---

## Known Limitations & Future Work

- Scenarios use test/mock data, not production sources
- OCR integration tested at capability detection level only
- Streaming sources explicitly not tested (out of scope per spec)
- Concurrent acquisition tested at basic level; advanced load testing deferred

See `tasks.md` for implementation details and full test suite design.
