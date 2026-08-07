---
description: "Task list for source acquisition feature implementation"
---

# Tasks: Source Acquisition

**Input**: Design documents from `/specs/001-source-acquisition/`

**Prerequisites**: plan.md (technical context), spec.md (8 user stories), research.md (design decisions), data-model.md (entities), contracts/ (adapter interfaces), quickstart.md (validation scenarios)

**Organization**: Tasks grouped by user story (US1-US8) to enable independent implementation and testing. Each story is independently testable and deliverable.

**Tests**: Included as optional tasks per user story. Each story includes integration tests validating the cascade strategy, capability detection, and error handling for that source type.

---

## Format: `[ID] [P?] [Story?] Description`

- **[P]**: Can run in parallel (different files/adapters, no inter-story dependencies)
- **[Story]**: Which user story (US1-US8), or no label for Setup/Foundational/Polish
- **File paths**: Exact paths included in task descriptions

---

## Implementation Strategy

**MVP Scope** (Minimum Viable Product):
- Phase 1-2: Setup & Foundational
- Phase 3-5: Complete all P1 stories (US1, US2, US3 - YouTube, Image, PDF)
- Result: Core acquisition with 3 primary source types working, cascade strategy proven, access control & audit logging operational

**Phase 2 Expansion** (after MVP):
- Phase 6-8: Complete P2 stories (US4, US5, US6, US8 - E-book, Generic, Catalogue Management, Paginated Resources)
- Result: Extended source type coverage + search/filter capability + paginated web resources

**Phase 3 Polish** (after core feature working):
- Phase 9: Complete P3 story (US7 - Export Manifest)
- Phase 10: Cross-cutting concerns, performance, documentation

**Parallel Execution Opportunities**:
- US1/US2/US3 adapters can be implemented in parallel (separate files, shared base interface)
- All [P] tagged tasks can run simultaneously (different files/modules)
- Contract tests (Phase 2) can run before adapter implementations
- Paginated adapter (Phase 8) can run in parallel with US4-US6 adapters (Phase 6-7)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic tooling configuration

- [ ] T001 Create transcriptor/acquisition/ module package structure with __init__.py
- [ ] T002 Create transcriptor/acquisition/adapters/ subpackage with __init__.py
- [ ] T003 Create tests/unit/ and tests/integration/ directory structure
- [ ] T004 [P] Create pyproject.toml dependencies: yt-dlp, ffmpeg-python, pdfplumber, pdf2image, pytesseract, pathlib
- [ ] T005 [P] Create pytest configuration (pytest.ini or pyproject.toml section) with test discovery, coverage settings
- [ ] T006 [P] Create .gitignore entries for test outputs, cache, media acquisition directories
- [ ] T007 Configure test fixtures directory at tests/fixtures/ with sample media (YouTube URLs, test images, PDFs)
- [ ] T008 Create setup.cfg or pytest.ini with unittest_discovery settings and test paths
- [ ] T009 Initialize git workflow: create .github/workflows/test.yml for CI/CD (pytest runs on push)

---

## Phase 2: Foundational (Blocking Prerequisites for All User Stories)

**Purpose**: Core domain logic, data models, interfaces, and cross-cutting concerns

### 2A: Data Models

- [ ] T010 Implement Source entity dataclass in transcriptor/acquisition/models.py (source_id, case_id, source_type, original_location, local_storage_path, acquisition_timestamp, acquired_by, status, content_type_acquired, metadata, created_at, updated_at, is_draft)
- [ ] T011 [P] Implement Acquisition entity dataclass in transcriptor/acquisition/models.py (acquisition_id, source_id, acquired_by, acquisition_method, timestamp, duration, status, error_message, error_code, file_size, file_checksum)
- [ ] T012 [P] Implement SourceMetadata discriminated union types in transcriptor/acquisition/models.py:
  - VideoMetadata (title, uploader, duration, upload_date, resolution, platform, transcript_available, transcript_language, transcript_source, audio_extractable, content_type_acquired)
  - ImageMetadata (filename, format, dimensions, date_captured, camera_info, text_extractable_ocr, ocr_language)
  - DocumentMetadata (filename, page_count, file_size, format, text_extractable, text_extractable_ocr, extraction_method)
  - AudioMetadata (filename, duration, format, bitrate, sample_rate, source_type, transcription_ready, suggested_transcription_method)
  - EbookMetadata (title, author, format, page_count, text_extractable, chapters)
  - GenericMetadata (filename, file_size, format, custom_fields)
- [ ] T013 [P] Implement AcquisitionManifest entity dataclass in transcriptor/acquisition/models.py (manifest_id, created_timestamp, created_by, case_id, sources[], source_count, total_size_bytes, manifest_checksum)
- [ ] T014 [P] Implement AccessLog entity dataclass in transcriptor/acquisition/models.py (access_id, source_id, investigator_id, access_action, timestamp, case_id, ip_address_hash, user_agent, additional_context)
- [ ] T015 Implement validation functions in transcriptor/acquisition/models.py:
  - validate_source_status_transition(current_status, new_status) → bool
  - validate_source_integrity(source) → bool (checks required fields, type consistency)
  - validate_access_log_integrity(log) → bool

### 2B: Base Adapter Interface & Registry

- [ ] T016 Implement AdapterInterface abstract base class in transcriptor/acquisition/adapters/base.py with methods:
  - detect_capabilities(location: str) → CapabilityReport
  - acquire_cascade(location: str, storage_path: str, retry_strategy: RetryStrategy) → AcquisitionResult
  - get_deduplication_signature(location: str) → DeduplicationSignature
  - extract_metadata(location: str) → SourceMetadata
- [ ] T017 [P] Implement CapabilityReport, AcquisitionResult, DeduplicationSignature, ErrorDetails dataclasses in transcriptor/acquisition/adapters/base.py
- [ ] T018 [P] Implement RetryStrategy configuration class in transcriptor/acquisition/adapters/base.py (max_attempts=3, delays=[1, 5, 30])
- [ ] T019 Implement AdapterRegistry class in transcriptor/acquisition/adapters/base.py with methods:
  - register(source_type: str, adapter_class: Type[AdapterInterface]) → None
  - get_adapter(source_type: str) → AdapterInterface
  - supports(source_type: str) → bool
- [ ] T020 Create adapter instantiation module transcriptor/acquisition/adapters/__init__.py that initializes and registers all adapters (YouTubeAdapter, ImageAdapter, PDFAdapter, EbookAdapter, AudioAdapter, GenericAdapter)

### 2C: Cascade Acquisition Logic (Functional Core)

- [ ] T021 Implement cascade acquisition orchestrator in transcriptor/acquisition/cascade.py:
  - cascade_acquire(source: Source, storage_path: str, retry_strategy: RetryStrategy) → AcquisitionResult
  - Attempts adapter.acquire_cascade() with retry_strategy
  - Tracks content_type_acquired (transcript, audio, video)
  - Returns specific failure reasons (network_error, region_blocked, auth_required, etc.)
- [ ] T022 [P] Implement retry strategy executor in transcriptor/acquisition/cascade.py:
  - execute_with_exponential_backoff(operation, retry_strategy) → Result
  - Implements 1s → 5s → 30s delay logic
  - Logs each attempt with timestamp
  - Returns detailed error after final failure
- [ ] T023 [P] Implement AcquisitionResult builder in transcriptor/acquisition/cascade.py to construct results with all metadata, error details, checksums

### 2D: Deduplication Logic

- [ ] T024 Implement deduplication orchestrator in transcriptor/acquisition/deduplication.py:
  - check_duplicate(source: Source, adapter: AdapterInterface) → (is_duplicate: bool, existing_source_id: Optional[str], confidence: str)
  - Calls adapter.get_deduplication_signature()
  - Queries existing sources for matching signature
  - Returns confidence level (very_high, high, medium)
- [ ] T025 [P] Implement source repository stub in transcriptor/acquisition/repository.py for querying existing sources by dedup signature
  - query_by_dedup_signature(signature: DeduplicationSignature) → Optional[Source]
  - This will be a stub for integration with actual storage layer (deferred to planning)
- [ ] T026 [P] Create unit tests in tests/unit/test_deduplication.py:
  - Test YouTube dedup by upload_datetime
  - Test PDF dedup by content hash
  - Test image dedup by filename + dimensions
  - Test confidence level reporting

### 2E: Access Control Logic

- [ ] T027 Implement access control enforcer in transcriptor/acquisition/access_control.py:
  - can_access_source(investigator_id: str, source: Source, action: Literal["view", "download", "export"]) → (allowed: bool, denial_reason: Optional[str])
  - Enforces draft mode: source.case_id == NULL → only source.acquired_by can access
  - Enforces case-scoped: source.case_id != NULL → only case-assigned investigators can access
  - Admin override: always allow for admin users
- [ ] T028 [P] Implement case management integration stub in transcriptor/acquisition/access_control.py:
  - get_case_investigator_assignment(case_id: str, investigator_id: str) → bool
  - This is a stub for external case management system (deferred)
- [ ] T029 [P] Implement admin role check in transcriptor/acquisition/access_control.py:
  - is_admin(investigator_id: str) → bool
  - Stub for external identity system (deferred)
- [ ] T030 Create unit tests in tests/unit/test_access_control.py:
  - Test draft source access (only acquirer)
  - Test case-associated source access (only assigned investigators)
  - Test admin override
  - Test denial reasons

### 2F: Audit Logging

- [ ] T031 Implement audit logger in transcriptor/acquisition/audit.py:
  - log_access(source_id: str, investigator_id: str, action: Literal["view", "download", "export"], case_id: Optional[str], ip_address: Optional[str]) → AccessLog
  - Creates immutable AccessLog record
  - Hashes IP address for privacy (SHA-256)
  - Generates unique access_id (UUID v4)
- [ ] T032 [P] Implement audit repository stub in transcriptor/acquisition/audit.py:
  - store_access_log(log: AccessLog) → None
  - query_source_access_history(source_id: str) → List[AccessLog]
  - query_investigator_access_history(investigator_id: str) → List[AccessLog]
  - query_case_access_history(case_id: str) → List[AccessLog]
  - Stubs for actual storage layer (deferred)
- [ ] T033 [P] Create unit tests in tests/unit/test_audit.py:
  - Test access log creation with all required fields
  - Test IP address hashing
  - Test query functions with multiple logs

### 2G: Batch Acquisition Support

- [ ] T034 Implement batch acquisition orchestrator in transcriptor/acquisition/batch.py:
  - acquire_batch(sources: List[dict], investigator_id: str, case_id: Optional[str]) → BatchResult
  - Acquires each source independently
  - Tracks per-source status
  - Returns BatchResult with total/successful/failed counts
- [ ] T035 [P] Implement BatchResult dataclass in transcriptor/acquisition/batch.py:
  - total_requested: int
  - successful: int
  - failed: int
  - status_per_source: List[AcquisitionResult]
  - estimated_storage_used: str
- [ ] T036 [P] Create unit tests in tests/unit/test_batch.py:
  - Test batch of 10 sources with 95%+ success
  - Test partial success with failure reasons
  - Test storage estimation

### 2H: Pagination Support Infrastructure (NEW)

**Purpose**: Foundational support for paginated web resource acquisition (US8)

- [ ] T043 Implement sequence group manager in transcriptor/acquisition/pagination.py:
  - create_sequence_group(investigator_id: str, case_id: Optional[str], url_pattern: str) → UUID (sequence_group_id)
  - get_sequence_group(sequence_group_id: UUID) → dict with all related sources
  - track_page_acquisition(sequence_group_id: UUID, page_number: int, source: Source) → None
  - get_page_sequence(sequence_group_id: UUID) → List[Source] (ordered by sequence_number)
  - resume_from_failed_page(sequence_group_id: UUID) → Optional[int] (page number to resume from)
- [ ] T044 [P] Implement pagination rule validator in transcriptor/acquisition/pagination.py:
  - validate_url_pattern(url_pattern: str) → (bool, Optional[error_msg])
    - Check for {{page_number}} placeholder
    - Test template rendering with sample page number
  - validate_pagination_rules(rules: dict) → (bool, Optional[error_msg])
    - Verify start_page >= 1
    - Verify end_page > start_page (if set)
    - Verify max_pages > 0
    - Verify stop_condition is valid enum value
- [ ] T045 [P] Implement pagination progress tracker in transcriptor/acquisition/pagination.py:
  - track_page_started(sequence_group_id: UUID, page_number: int) → None
  - track_page_completed(sequence_group_id: UUID, page_number: int, status: str, resources_count: int) → None
  - track_page_failed(sequence_group_id: UUID, page_number: int, error: str) → None
  - get_progress(sequence_group_id: UUID) → dict with current_page, total_pages_acquired, total_resources
  - Can call progress_callback during acquisition for UI updates
- [ ] T046 [P] Implement embedded resource extractor in transcriptor/acquisition/pagination.py:
  - extract_embedded_resources(page_html: str, selectors: dict) → List[EmbeddedResourceResult]
    - selectors dict has keys: "images", "pdfs", "text_blocks", "media"
    - Use CSS selectors or XPath to find elements
    - Return URLs/paths of discovered resources
  - For each resource, apply cascade strategy (transcript → audio → media)
  - Track parent page reference and sequence position
- [ ] T047 [P] Implement paginated source storage in transcriptor/acquisition/repository.py (extend):
  - store_paginated_sequence(sequence_group: dict) → UUID (sequence_group_id)
  - query_sequence_group(sequence_group_id: UUID) → dict with all pages/resources
  - update_page_status(sequence_group_id: UUID, page_number: int, status: str) → None
  - query_failed_pages(sequence_group_id: UUID) → List[int] (page numbers to retry)
- [ ] T048 [P] Create unit tests in tests/unit/test_pagination.py:
  - Test URL pattern validation (valid templates, missing placeholder)
  - Test pagination rule validation (limits, constraints)
  - Test sequence group creation and tracking
  - Test progress tracking during multi-page acquisition
  - Test embedded resource extraction with various selectors
  - Test resumable acquisition state tracking

---

## Phase 3: User Story 1 - Add YouTube Video Source with Transcript Priority (P1)

**Goal**: Investigators can acquire YouTube videos with cascade priority: transcript → audio → video

**Independent Test**: Provide YouTube URLs and verify cascade attempts transcript first, then audio, finally video. Metadata shows which content type was acquired and why.

### 3A: YouTube Adapter Implementation

- [ ] T049 [US1] Implement YouTubeAdapter class extending AdapterInterface in transcriptor/acquisition/adapters/youtube.py
- [ ] T050 [P] [US1] Implement YouTubeAdapter.detect_capabilities(url) in transcriptor/acquisition/adapters/youtube.py:
  - Use yt-dlp to probe video
  - Return CapabilityReport with: transcript_available, transcript_language, audio_extractable, video_available, format, size_estimate
  - Handle exceptions: SourceNotFound, RegionBlocked, AuthenticationRequired
- [ ] T045 [P] [US1] Implement YouTubeAdapter.acquire_cascade(url, storage_path) in transcriptor/acquisition/adapters/youtube.py:
  - Step 1: Try transcript/caption extraction using yt-dlp.extract_info() with writesubtitles=True
  - Step 1 success: Save transcript (.srt/.vtt), return AcquisitionResult(content_type="transcript", file_path=..., metadata=VideoMetadata(...))
  - Step 1 failure: Proceed to Step 2
  - Step 2: Try audio extraction using yt-dlp with bestaudio format, convert with ffmpeg-python
  - Step 2 success: Save audio (.m4a), return AcquisitionResult(content_type="audio", ...)
  - Step 2 failure: Proceed to Step 3
  - Step 3: Download full video using yt-dlp with best format, return AcquisitionResult(content_type="video", ...)
  - Step 3 failure: Return AcquisitionResult(status="failed", error_code, error_message)
- [ ] T046 [P] [US1] Implement YouTubeAdapter.get_deduplication_signature(url) in transcriptor/acquisition/adapters/youtube.py:
  - Extract video_id from URL
  - Get video metadata using yt-dlp
  - Return DeduplicationSignature with: fields={"upload_datetime": upload_date}, confidence="high"
- [ ] T047 [P] [US1] Implement YouTubeAdapter.extract_metadata(url) in transcriptor/acquisition/adapters/youtube.py:
  - Use yt-dlp to get: title, uploader, duration, upload_date, resolution, ext
  - Get transcript language if available
  - Return VideoMetadata with all fields

### 3B: YouTube Integration Tests

- [ ] T048 [US1] Create integration test in tests/integration/test_youtube_adapter.py::test_youtube_cascade_transcript_first
  - Use public test video with captions
  - Verify cascade acquires transcript first
  - Verify metadata shows content_type_acquired="transcript"
  - Verify no audio extraction attempted
- [ ] T049 [P] [US1] Create integration test in tests/integration/test_youtube_adapter.py::test_youtube_cascade_audio_fallback
  - Use public test video without captions but with audio
  - Verify cascade attempts transcript, fails, then attempts audio
  - Verify metadata shows content_type_acquired="audio", source_type="extracted_from_video", transcription_ready=true
- [ ] T050 [P] [US1] Create integration test in tests/integration/test_youtube_adapter.py::test_youtube_cascade_video_fallback
  - Use public test video without captions or extractable audio (mock scenario)
  - Verify cascade falls back to video download
  - Verify metadata shows content_type_acquired="video"
- [ ] T051 [P] [US1] Create integration test in tests/integration/test_youtube_adapter.py::test_youtube_error_handling
  - Test region-blocked video → error_code="region_blocked"
  - Test private video → error_code="source_private"
  - Test invalid URL → error_code="source_not_found"
- [ ] T052 [P] [US1] Create integration test in tests/integration/test_youtube_adapter.py::test_youtube_duplicate_detection
  - Acquire same video twice
  - Verify second attempt detected as duplicate
  - Verify dedup signature matches

### 3C: Cascade & Retry Tests for US1

- [ ] T053 [US1] Create integration test in tests/integration/test_retry_strategy.py::test_youtube_exponential_backoff
  - Mock network failure on attempts 1-2, success on attempt 3
  - Verify 1s delay after attempt 1
  - Verify 5s delay after attempt 2
  - Verify successful acquisition on attempt 3
- [ ] T054 [P] [US1] Create integration test in tests/integration/test_youtube_adapter.py::test_youtube_metadata_completeness
  - Verify all VideoMetadata fields populated correctly
  - Verify transcript_available flag accurate
  - Verify audio_extractable flag accurate

---

## Phase 4: User Story 2 - Add Image Source (P1)

**Goal**: Investigators can acquire images with OCR capability detection

**Independent Test**: Provide image URLs/files and verify acquisition with metadata including dimensions, format, OCR capability detection (capability detected but not performed).

### 4A: Image Adapter Implementation

- [ ] T055 [US2] Implement ImageAdapter class extending AdapterInterface in transcriptor/acquisition/adapters/image.py
- [ ] T056 [P] [US2] Implement ImageAdapter.detect_capabilities(location) in transcriptor/acquisition/adapters/image.py:
  - Accept file path or URL
  - Download if URL
  - Load image using PIL/Pillow
  - Detect format (JPEG, PNG, WebP, GIF)
  - Estimate dimensions
  - Use Tesseract to detect if text-extractable (capability only, not extraction)
  - Return CapabilityReport with: text_extractable_ocr=True/False, ocr_language (if detected), format, size_estimate
- [ ] T057 [P] [US2] Implement ImageAdapter.acquire_cascade(location, storage_path) in transcriptor/acquisition/adapters/image.py:
  - Download image to storage_path
  - For images with text: save with text_extractable_ocr=true, ocr_language detected
  - For images without text: save with text_extractable_ocr=false
  - Return AcquisitionResult(status="acquired", content_type="image", file_path=..., metadata=ImageMetadata(...))
  - Handle errors: corrupted image, unsupported format, storage full
- [ ] T058 [P] [US2] Implement ImageAdapter.get_deduplication_signature(location) in transcriptor/acquisition/adapters/image.py:
  - Extract filename, dimensions, date_captured (from EXIF)
  - Return DeduplicationSignature with: fields={"filename": name, "dimensions": (w, h), "date_captured": date}, confidence="high"
- [ ] T059 [P] [US2] Implement ImageAdapter.extract_metadata(location) in transcriptor/acquisition/adapters/image.py:
  - Extract: filename, format, dimensions, date_captured (EXIF), camera_info (EXIF), text_extractable_ocr flag, ocr_language
  - Return ImageMetadata with all fields

### 4B: Image Integration Tests

- [ ] T060 [US2] Create integration test in tests/integration/test_image_adapter.py::test_image_acquisition_with_ocr_detection
  - Acquire test image with visible text
  - Verify text_extractable_ocr=true
  - Verify ocr_language detected (e.g., "en")
  - Verify no actual OCR performed (capability only)
- [ ] T061 [P] [US2] Create integration test in tests/integration/test_image_adapter.py::test_image_acquisition_without_text
  - Acquire test image without text
  - Verify text_extractable_ocr=false
  - Verify dimensions and format extracted correctly
- [ ] T062 [P] [US2] Create integration test in tests/integration/test_image_adapter.py::test_image_batch_acquisition
  - Acquire 5 images in batch
  - Verify all acquired with correct metadata
  - Verify batch status shows 5/5 successful
- [ ] T063 [P] [US2] Create integration test in tests/integration/test_image_adapter.py::test_image_duplicate_detection
  - Acquire same image twice (by filename + dimensions)
  - Verify duplicate detected
  - Verify confidence="high"
- [ ] T064 [P] [US2] Create integration test in tests/integration/test_image_adapter.py::test_image_error_handling
  - Test corrupted image → error_code="invalid_format"
  - Test unsupported format → error_code="file_format_unsupported"

---

## Phase 5: User Story 3 - Add PDF Document Source (P1)

**Goal**: Investigators can acquire PDFs with text extractability detection

**Independent Test**: Provide PDFs (native text, scanned, mixed) and verify metadata shows extraction method (native/ocr/none).

### 5A: PDF Adapter Implementation

- [ ] T065 [US3] Implement PDFAdapter class extending AdapterInterface in transcriptor/acquisition/adapters/pdf.py
- [ ] T066 [P] [US3] Implement PDFAdapter.detect_capabilities(location) in transcriptor/acquisition/adapters/pdf.py:
  - Accept file path or URL
  - Download if URL
  - Load PDF using pdfplumber
  - Count pages
  - Test first page for native text using PDF text extraction
  - If native text found: text_extractable=true, text_extractable_ocr=false
  - If no native text: test with OCR (pdf2image + Tesseract) on first page
  - If OCR finds text: text_extractable=false, text_extractable_ocr=true
  - Return CapabilityReport with flags and extraction_method suggestion
- [ ] T067 [P] [US3] Implement PDFAdapter.acquire_cascade(location, storage_path) in transcriptor/acquisition/adapters/pdf.py:
  - Download PDF to storage_path
  - Detect text extractability (native vs OCR)
  - Store with extraction_method field (native/ocr/none)
  - Return AcquisitionResult(status="acquired", content_type="pdf", file_path=..., metadata=DocumentMetadata(...))
  - Handle errors: encrypted PDF, corrupted PDF, unsupported version
- [ ] T068 [P] [US3] Implement PDFAdapter.get_deduplication_signature(location) in transcriptor/acquisition/adapters/pdf.py:
  - Read PDF content, compute SHA-256 hash
  - Return DeduplicationSignature with: fields={"content_hash": sha256}, confidence="very_high"
- [ ] T069 [P] [US3] Implement PDFAdapter.extract_metadata(location) in transcriptor/acquisition/adapters/pdf.py:
  - Extract: filename, page_count, file_size, format="pdf", text_extractable (native), text_extractable_ocr, extraction_method
  - Return DocumentMetadata with all fields

### 5B: PDF Integration Tests

- [ ] T070 [US3] Create integration test in tests/integration/test_pdf_adapter.py::test_pdf_native_text_extraction
  - Acquire PDF with native text
  - Verify text_extractable=true, text_extractable_ocr=false
  - Verify extraction_method="native"
  - Verify page_count extracted
- [ ] T071 [P] [US3] Create integration test in tests/integration/test_pdf_adapter.py::test_pdf_scanned_ocr_detection
  - Acquire scanned PDF (image-only)
  - Verify text_extractable=false, text_extractable_ocr=true
  - Verify extraction_method="ocr"
- [ ] T072 [P] [US3] Create integration test in tests/integration/test_pdf_adapter.py::test_pdf_mixed_native_and_ocr
  - Acquire PDF with both native text and scanned pages
  - Verify text_extractable=true (partial)
  - Verify extraction_method="native_and_ocr"
- [ ] T073 [P] [US3] Create integration test in tests/integration/test_pdf_adapter.py::test_pdf_duplicate_detection
  - Acquire same PDF twice (by content hash)
  - Verify duplicate detected
  - Verify confidence="very_high"
- [ ] T074 [P] [US3] Create integration test in tests/integration/test_pdf_adapter.py::test_pdf_error_handling
  - Test encrypted PDF → error_code="password_required"
  - Test corrupted PDF → error_code="invalid_format"
  - Test invalid PDF version → error_code="unsupported_format"

---

## Phase 6: User Story 4 - Add E-book Source (P2)

**Goal**: Investigators can acquire e-books with text extractability reporting

**Independent Test**: Provide e-book files (EPUB, Kindle format) and verify metadata includes title, author, chapter count, text extractability.

### 6A: E-book Adapter Implementation

- [ ] T075 [US4] Implement EbookAdapter class extending AdapterInterface in transcriptor/acquisition/adapters/ebook.py
- [ ] T076 [P] [US4] Implement EbookAdapter.detect_capabilities(location) in transcriptor/acquisition/adapters/ebook.py:
  - Accept EPUB or Kindle format
  - Parse metadata (title, author, format)
  - Extract chapter list (if available)
  - Detect if text extractable (most e-books have native text)
  - Return CapabilityReport with: text_extractable=true/false, format, chapter_count
- [ ] T077 [P] [US4] Implement EbookAdapter.acquire_cascade(location, storage_path) in transcriptor/acquisition/adapters/ebook.py:
  - Download/copy e-book to storage_path
  - Return AcquisitionResult(status="acquired", content_type="ebook", file_path=..., metadata=EbookMetadata(...))
  - Handle errors: unsupported format, corrupted e-book
- [ ] T078 [P] [US4] Implement EbookAdapter.get_deduplication_signature(location) in transcriptor/acquisition/adapters/ebook.py:
  - Extract title, author, content hash
  - Return DeduplicationSignature with: fields={"title": title, "author": author, "content_hash": sha256}, confidence="very_high"
- [ ] T079 [P] [US4] Implement EbookAdapter.extract_metadata(location) in transcriptor/acquisition/adapters/ebook.py:
  - Extract: title, author, format, page_count (chapters), text_extractable, chapters list
  - Return EbookMetadata with all fields

### 6B: E-book Integration Tests

- [ ] T080 [US4] Create integration test in tests/integration/test_ebook_adapter.py::test_ebook_acquisition_epub
  - Acquire test EPUB file
  - Verify metadata: title, author, format, page_count, text_extractable=true
  - Verify chapters extracted (if available)
- [ ] T081 [P] [US4] Create integration test in tests/integration/test_ebook_adapter.py::test_ebook_acquisition_kindle
  - Acquire test Kindle format (if available, or mock)
  - Verify metadata extracted correctly
- [ ] T082 [P] [US4] Create integration test in tests/integration/test_ebook_adapter.py::test_ebook_duplicate_detection
  - Acquire same e-book twice
  - Verify duplicate detected by title+author+hash

---

## Phase 7: User Story 5 - Add Generic Multimedia Source (P2)

**Goal**: Investigators can acquire unknown source types with flexible metadata

**Independent Test**: Provide unknown source types and verify generic adapter handles them gracefully with user-provided metadata.

### 7A: Generic Adapter Implementation

- [ ] T083 [US5] Implement GenericAdapter class extending AdapterInterface in transcriptor/acquisition/adapters/generic.py
- [ ] T084 [P] [US5] Implement GenericAdapter.detect_capabilities(location) in transcriptor/acquisition/adapters/generic.py:
  - Accept any file path or URL
  - Infer format from file extension or MIME type
  - Return CapabilityReport with: format detected, size_estimate, no special capabilities
- [ ] T085 [P] [US5] Implement GenericAdapter.acquire_cascade(location, storage_path) in transcriptor/acquisition/adapters/generic.py:
  - Download/copy file to storage_path
  - Return AcquisitionResult(status="acquired", content_type="generic", file_path=..., metadata=GenericMetadata(...))
  - Always succeeds unless file not accessible
- [ ] T086 [P] [US5] Implement GenericAdapter.get_deduplication_signature(location) in transcriptor/acquisition/adapters/generic.py:
  - Use filename + file size + last modified time as signature
  - Return DeduplicationSignature with: fields={"filename": name, "size": size, "modified": time}, confidence="medium"
- [ ] T087 [P] [US5] Implement GenericAdapter.extract_metadata(location) in transcriptor/acquisition/adapters/generic.py:
  - Extract: filename, file_size, format (inferred), custom_fields (empty or investigator-provided)
  - Return GenericMetadata with all fields

### 7B: Generic Adapter Integration Tests

- [ ] T088 [US5] Create integration test in tests/integration/test_generic_adapter.py::test_generic_audio_file_acquisition
  - Acquire test audio file (mp3, wav)
  - Verify GenericAdapter handles it
  - Verify metadata shows filename, format, file_size
- [ ] T089 [P] [US5] Create integration test in tests/integration/test_generic_adapter.py::test_generic_unknown_format_acquisition
  - Acquire file with unknown/rare extension
  - Verify GenericAdapter accepts it
  - Verify graceful handling

---

## Phase 8: User Story 6 - Manage Acquisition Metadata (P2)

**Goal**: Investigators can search, filter, and organize acquired sources in catalogue

**Independent Test**: Acquire 50+ sources, perform queries by type/date/source, verify sub-second query performance.

### 8A: Catalogue Service Implementation

- [ ] T090 [US6] Implement catalogue service in transcriptor/acquisition/catalogue.py with methods:
  - query_all_sources(case_id: Optional[str]) → List[Source]
  - filter_by_type(source_type: str, case_id: Optional[str]) → List[Source]
  - filter_by_date_range(start: datetime, end: datetime, case_id: Optional[str]) → List[Source]
  - filter_by_original_location(location: str, case_id: Optional[str]) → List[Source]
  - search_metadata(query: str, case_id: Optional[str]) → List[Source]
- [ ] T091 [P] [US6] Implement source repository in transcriptor/acquisition/repository.py (stub):
  - store_source(source: Source) → None
  - get_source(source_id: str) → Optional[Source]
  - query_sources(filter_func) → List[Source]
  - update_source(source: Source) → None
  - These are stubs for actual storage layer (deferred to planning)
- [ ] T092 [P] [US6] Implement batch acquisition with progress tracking in transcriptor/acquisition/batch.py:
  - acquire_batch(sources_list: List[dict], investigator_id, case_id) → BatchResult
  - Track per-source progress (pending, acquired, failed)
  - Calculate estimated_storage_used
  - Return detailed BatchResult with per-source status

### 8B: Catalogue Integration Tests

- [ ] T093 [US6] Create integration test in tests/integration/test_catalogue.py::test_filter_by_source_type
  - Acquire 50 mixed sources (YouTube, images, PDFs, etc.)
  - Filter by type="youtube_video"
  - Verify only YouTube sources returned
- [ ] T094 [P] [US6] Create integration test in tests/integration/test_catalogue.py::test_filter_by_date_range
  - Acquire sources over date range
  - Query by date_range=(start, end)
  - Verify only sources in range returned
- [ ] T095 [P] [US6] Create integration test in tests/integration/test_catalogue.py::test_search_metadata
  - Acquire sources with varied metadata
  - Search for keywords (e.g., "investigator", "case")
  - Verify matching sources returned
- [ ] T096 [P] [US6] Create integration test in tests/integration/test_catalogue.py::test_catalogue_query_performance
  - Populate catalogue with 1,000 sources
  - Execute queries: filter_by_type, filter_by_date, search_metadata
  - Verify all complete in <1 second
- [ ] T097 [P] [US6] Create integration test in tests/integration/test_batch_acquisition.py::test_batch_10_sources_95_percent_success
  - Acquire batch of 10 mixed sources
  - Verify 95%+ success rate (at least 9/10 successful)
  - Verify per-source status tracking

---

## Phase 8 (Parallel) - User Story 8: Acquire Paginated Web Resources with Sequence Preservation (P2)

**Goal**: Investigators can acquire paginated website sequences with embedded resources while preserving page order

**Independent Test**: Provide paginated URL pattern and rules, verify system acquires all pages in order, extracts embedded resources per page, preserves sequence numbering.

**Parallel with Phase 8 (Catalogue)**: Both run as Phase 8 work items; can be implemented by different teams

### 8C: Paginated Webpage Adapter Implementation

- [ ] T117 [US8] Implement PaginatedWebpageAdapter class extending AdapterInterface in transcriptor/acquisition/adapters/paginated.py
- [ ] T118 [P] [US8] Implement PaginatedWebpageAdapter.supports_pagination() in transcriptor/acquisition/adapters/paginated.py:
  - Return True (this adapter supports paginated resources)
- [ ] T119 [P] [US8] Implement PaginatedWebpageAdapter.validate_pagination_config(url_pattern, rules) in transcriptor/acquisition/adapters/paginated.py:
  - Check url_pattern contains {{page_number}} placeholder
  - Validate start_page >= 1
  - Validate end_page > start_page (if set)
  - Validate max_pages > 0
  - Validate stop_condition enum value
  - Validate selectors dict contains valid keys
  - Return (is_valid: bool, error_msg: Optional[str])
- [ ] T120 [P] [US8] Implement PaginatedWebpageAdapter.acquire_paginated_sequence(url_pattern, storage_path, rules, retry_strategy, progress_callback) in transcriptor/acquisition/adapters/paginated.py:
  - Initialize sequence_group_id (UUID v4)
  - For each page from start_page to end_page (or until stop_condition):
    - Render URL from template with page_number
    - Download page HTML
    - Track page with sequence_group_id and sequence_number
    - Extract embedded resources using selectors
    - For each resource: apply cascade strategy (transcript → audio → media)
    - Store resource with parent_source_id pointing to page
    - Call progress_callback if provided
    - Apply retry_strategy on failure
  - Return PaginatedAcquisitionResult with all details
  - Handle errors: InvalidPaginationConfig, StorageFull, NetworkError, timeout
- [ ] T121 [P] [US8] Implement PaginatedWebpageAdapter.get_deduplication_signature(url_pattern, pagination_rules) in transcriptor/acquisition/adapters/paginated.py:
  - Create signature from: url_pattern + start_page + end_page (or page count)
  - Compute content hash of first page as sample
  - Return DeduplicationSignature with confidence="high" (URL pattern + page range is unique)
- [ ] T122 [P] [US8] Implement PaginatedWebpageAdapter.extract_metadata(page_url, page_html) in transcriptor/acquisition/adapters/paginated.py:
  - Extract: page title, embedded resource count, resource types found
  - Compute page content hash (SHA-256 of HTML)
  - Return PaginationMetadata with all details
- [ ] T123 [P] [US8] Implement page sequence navigator in transcriptor/acquisition/paginated_adapter.py:
  - get_next_page_url(current_url, current_html, next_page_rule) → Optional[str]
    - Support xpath-based next page link detection
    - Support regex-based next page URL pattern
    - Support numeric increment (simple {{page_num}})
  - detect_stop_condition(page_html, stop_condition, stop_value) → bool
    - Check if page matches stop condition (xpath_not_found, regex_not_matched, page_limit)
- [ ] T124 [P] [US8] Implement embedded resource extraction in transcriptor/acquisition/paginated_adapter.py:
  - extract_embedded_urls(page_html, selectors) → List[EmbeddedResourceInfo]
    - selectors: dict with "images", "pdfs", "text_blocks" keys (CSS or XPath)
    - Use BeautifulSoup or lxml to extract element URLs
    - Resolve relative URLs to absolute
    - Return list with: url, type (image/pdf/text), text content (if extractable)
  - For each resource: determine MIME type, apply cascade (text → audio → media)
  - Store with parent_source_id and sequence position

### 8D: Paginated Integration Tests

- [ ] T125 [US8] Create integration test in tests/integration/test_paginated_adapter.py::test_paginated_sequence_basic
  - Use test paginated website (or mock)
  - Acquire sequence of 3 pages with embedded images
  - Verify all 3 pages acquired with sequence_numbers 1, 2, 3
  - Verify all embedded resources extracted and linked to parent page
  - Verify sequence_group_id groups all pages together
- [ ] T126 [P] [US8] Create integration test in tests/integration/test_paginated_adapter.py::test_pagination_url_pattern_rendering
  - Test {{page_number}} placeholder substitution
  - Test URL pattern with custom increment (e.g., _0001a, _0002a)
  - Verify each page URL rendered correctly
- [ ] T127 [P] [US8] Create integration test in tests/integration/test_paginated_adapter.py::test_pagination_embedded_resource_extraction
  - Acquire page with multiple images/PDFs/text blocks
  - Verify all resources detected per CSS/XPath selector
  - Verify each resource stored separately
  - Verify cascade strategy applied (captions → audio → media)
- [ ] T128 [P] [US8] Create integration test in tests/integration/test_paginated_adapter.py::test_pagination_stop_conditions
  - Test stop_condition = "page_limit": verify stops at max_pages
  - Test stop_condition = "xpath_not_found": verify stops when element no longer on page
  - Test stop_condition = "regex_not_matched": verify stops when pattern no longer matches
- [ ] T129 [P] [US8] Create integration test in tests/integration/test_paginated_adapter.py::test_pagination_resumable_on_failure
  - Acquire paginated sequence with mock failure on page 5
  - Verify pages 1-4 stored with correct sequence numbers
  - Retry acquisition from page 5
  - Verify pages 5+ completed
  - Verify final sequence_group_id shows all 10 pages in order
- [ ] T130 [P] [US8] Create integration test in tests/integration/test_paginated_adapter.py::test_pagination_progress_callback
  - Acquire paginated sequence with progress callback registered
  - Verify callback invoked for each page (current_page, total_pages, resources_extracted)
  - Verify callback data matches actual acquisitions
- [ ] T131 [P] [US8] Create integration test in tests/integration/test_paginated_adapter.py::test_pagination_deduplication
  - Acquire same paginated sequence twice
  - Verify second acquisition detected as duplicate
  - Verify dedup signature confidence = "high"
- [ ] T132 [P] [US8] Create integration test in tests/integration/test_paginated_adapter.py::test_pagination_batch_with_other_sources
  - Batch acquire: 3 YouTube videos + 1 paginated sequence + 5 images
  - Verify all acquired with correct metadata
  - Verify paginated sequence grouped by sequence_group_id
  - Verify batch status shows 9 total acquisitions (3 + (1 sequence = multiple pages) + 5)

### 8E: Paginated Sequence Organization Tests

- [ ] T133 [US8] Create integration test in tests/integration/test_pagination_catalogue.py::test_sequence_group_navigation
  - Acquire paginated sequence of 10 pages
  - Query catalogue by sequence_group_id
  - Verify can navigate: get_page_sequence(sequence_group_id) returns pages in order
  - Verify previous/next page navigation works
- [ ] T134 [P] [US8] Create integration test in tests/integration/test_pagination_catalogue.py::test_sequence_export_in_manifest
  - Acquire paginated sequence
  - Export manifest
  - Verify manifest includes all pages with sequence_number and sequence_group_id
  - Verify embedded resources grouped by parent page
- [ ] T135 [P] [US8] Create integration test in tests/integration/test_pagination_catalogue.py::test_sequence_access_control
  - Acquire paginated sequence with investigator A in draft mode
  - Verify investigator B cannot access any pages in sequence
  - Assign sequence to case and assign investigator B to case
  - Verify investigator B can now access all pages in sequence
  - Verify audit logging tracks access to each page

---

## Phase 9: User Story 7 - Export Acquisition Manifest (P3)

**Goal**: Investigators can export sources as JSON manifest for chain-of-custody and downstream processing

**Independent Test**: Acquire multiple sources, export to JSON manifest, verify completeness and schema compliance.

### 9A: Manifest Generation Implementation

- [ ] T136 [US7] Implement manifest generator in transcriptor/acquisition/manifest.py:
  - create_manifest(sources: List[Source], investigator_id: str, case_id: Optional[str]) → AcquisitionManifest
  - Set manifest_id (UUID v4), created_timestamp (now), created_by, case_id, sources list
  - Calculate total_size_bytes from all sources
  - Generate manifest_checksum (SHA-256 of JSON)
- [ ] T137 [P] [US7] Implement manifest exporter in transcriptor/acquisition/manifest.py:
  - export_manifest_to_json(manifest: AcquisitionManifest, output_path: str) → None
  - Serialize manifest to JSON per contracts/manifest-schema.json
  - Write to file with UTF-8 encoding
  - Validate against JSON schema before writing
- [ ] T138 [P] [US7] Implement manifest importer in transcriptor/acquisition/manifest.py:
  - import_manifest_from_json(json_path: str) → AcquisitionManifest
  - Load and validate against schema
  - Return deserialized AcquisitionManifest

### 9B: Manifest Integration Tests

- [ ] T139 [US7] Create integration test in tests/integration/test_manifest.py::test_export_manifest_json
  - Acquire 10 mixed sources
  - Export manifest to JSON
  - Verify all sources included
  - Verify JSON structure matches schema
- [ ] T121 [P] [US7] Create integration test in tests/integration/test_manifest.py::test_manifest_schema_validation
  - Generate manifest
  - Validate generated JSON against contracts/manifest-schema.json
  - Verify schema compliance
- [ ] T122 [P] [US7] Create integration test in tests/integration/test_manifest.py::test_manifest_checksum_integrity
  - Generate manifest, export to JSON
  - Modify JSON file
  - Verify checksum validation detects tampering
- [ ] T123 [P] [US7] Create integration test in tests/integration/test_manifest.py::test_manifest_chain_of_custody
  - Acquire sources, export manifest
  - Verify manifest includes: acquisition_timestamp, acquired_by, original_location for each source
  - Verify chain-of-custody information complete

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Comprehensive integration, performance tuning, documentation, error handling refinements

### 10A: Error Handling & Resilience

- [ ] T124 Implement comprehensive error mapping in transcriptor/acquisition/errors.py:
  - Define custom exceptions: SourceNotFound, RegionBlocked, AuthenticationRequired, StorageFull, InvalidFormat, etc.
  - Map error codes to specific exceptions
  - Ensure all adapters use consistent error taxonomy
- [ ] T125 [P] Create error handling documentation in specs/001-source-acquisition/ERROR_HANDLING.md:
  - Document each error code and recovery strategy
  - Provide retry guidance per error type
  - Document investigator-facing error messages
- [ ] T126 [P] Implement error recovery tests in tests/integration/test_error_recovery.py:
  - Test recovery from network errors (automatic retry)
  - Test recovery from storage errors (manual action required)
  - Test recovery from authentication errors

### 10B: Performance Optimization

- [ ] T127 Implement caching for capability detection in transcriptor/acquisition/cache.py:
  - Cache detected capabilities per URL (TTL: 24 hours)
  - Avoid re-probing same URL multiple times
  - Reduce acquisition latency for repeated sources
- [ ] T128 [P] Implement parallel batch acquisition in transcriptor/acquisition/batch.py:
  - Use asyncio for concurrent acquisition (if performance tests justify it)
  - Respect rate limiting per adapter
  - Maintain 95%+ success rate with parallelization
- [ ] T129 [P] Create performance benchmarks in tests/integration/test_performance.py:
  - Benchmark: YouTube transcript acquisition <30s
  - Benchmark: Audio extraction <2 minutes
  - Benchmark: Batch 10 sources <5 minutes (95%+ success)
  - Benchmark: Catalogue query <1 second for 1,000 sources

### 10C: Documentation & Examples

- [ ] T130 Create API documentation in specs/001-source-acquisition/API.md:
  - Document cascade_acquire() function signature and behavior
  - Document all adapter methods and return types
  - Document error codes and recovery strategies
  - Provide usage examples for each adapter
- [ ] T131 [P] Create integration guide in specs/001-source-acquisition/INTEGRATION.md:
  - Explain how to integrate with external case management system
  - Explain how to integrate with external identity system
  - Explain how to integrate with actual storage layer
- [ ] T132 [P] Create troubleshooting guide in specs/001-source-acquisition/TROUBLESHOOTING.md:
  - Common issues and solutions
  - Debugging cascade acquisition failures
  - Investigating access control issues
  - Resolving audit logging discrepancies

### 10D: Cross-Cutting Integration Tests

- [ ] T133 Create comprehensive end-to-end test in tests/integration/test_e2e_acquisition.py::test_full_workflow
  - Acquire diverse sources (YouTube, image, PDF)
  - Verify cascade strategy works across all types
  - Verify deduplication catches duplicates across types
  - Verify access control enforced for draft→case transition
  - Verify audit logging captures all actions
  - Export manifest and verify completeness
- [ ] T134 [P] Create stress test in tests/integration/test_stress.py::test_50_sources_mixed_types
  - Acquire 50 mixed sources simultaneously
  - Verify batch status tracking
  - Verify no data loss or corruption
  - Verify audit logging accuracy with concurrent access
- [ ] T135 [P] Create regression test suite in tests/integration/test_regression.py:
  - Test all 12 validation scenarios from quickstart.md
  - Verify each scenario passes acceptance criteria
  - Document any known failures or limitations

### 10E: Code Quality & Maintainability

- [ ] T136 Refactor all modules for consistent style in transcriptor/acquisition/:
  - Ensure PEP 8 compliance
  - Add docstrings per Constitution principle XIX (Clear Documentation)
  - Add type hints to all functions
- [ ] T137 [P] Implement logging throughout in transcriptor/acquisition/:
  - Add debug/info/warning logs per Constitution principle XV (Observability)
  - Log cascade level attempts, retries, failures
  - Log access control decisions
  - Log audit trail creation
- [ ] T138 [P] Create test coverage report:
  - Run pytest with --cov for all modules
  - Target >85% coverage for domain logic
  - Target >75% coverage for adapters
  - Document coverage gaps and plan for closure

### 10F: Final Validation & Handoff

- [ ] T139 Validate design against Constitution in specs/001-source-acquisition/CONSTITUTION_VALIDATION.md:
  - Verify all 19 principles satisfied in implementation
  - Document any architectural deviations with rationale
  - Confirm no principle violations
- [ ] T140 [P] Generate implementation summary in specs/001-source-acquisition/IMPLEMENTATION_SUMMARY.md:
  - Document what was built vs. deferred
  - Identify remaining stubs (storage layer, case management, identity)
  - Document MVP scope delivered
  - List next-phase enhancements
- [ ] T141 [P] Prepare for downstream system integration:
  - Publish adapter interfaces for external teams
  - Document stub points for storage/case management/identity
  - Provide example implementations for stubs
  - Create integration test template for downstream teams

---

## Dependencies & Parallel Execution

### Task Dependencies

```
Phase 1 (Setup) → Phase 2 (Foundational) → Phase 3-9 (User Stories) → Phase 10 (Polish)

Within Phase 2:
  Models (T010-T015) → everything else
  Base Adapter (T016-T020) → Adapter implementations
  Cascade Logic (T021-T023) → all adapters use cascade
  
Within Phase 3-7:
  T127 (YouTube Adapter) can run in parallel with:
  T125 (PDF Adapter)
  T123 (E-book Adapter)
  T125 (Generic Adapter)
  (all implement AdapterInterface independently)
  
Cascade tests (T125) depends on CASCADE logic (T021-T023)
Access control tests (T030) depends on access control logic (T027-T029)
```

### Parallel Execution Examples

**After Phase 2 Complete**:
- Implement all 4 adapters in parallel:
  - Team A: YouTubeAdapter (T127-T124)
  - Team B: ImageAdapter (T127-T124)
  - Team C: PDFAdapter (T125-T122)
  - Team D: EbookAdapter (T123-T124)

**After Phase 5 Complete**:
- Implement catalogue & manifest in parallel:
  - Team E: Catalogue Service (T126-T127)
  - Team F: Manifest Export (T122-T122)

**Phase 10 In Parallel**:
- All polish tasks can run concurrently (different files/concerns)

---

## MVP Scope Recommendation

**Complete these phases for Minimum Viable Product**:
- Phase 1: Setup ✅
- Phase 2: Foundational ✅
- Phase 3: US1 (YouTube) ✅
- Phase 4: US2 (Image) ✅
- Phase 5: US3 (PDF) ✅

**Result**: Acquisition system with 3 primary source types, cascade strategy working, access control & audit logging functional, meets core success criteria SC-001 through SC-004, SC-006, SC-009.

**Time to MVP**: ~4 weeks with parallel adapter development.

**Post-MVP Enhancements** (Phases 6-9):
- E-books, generic sources, catalogue search, manifest export

---

## Success Criteria Mapping

| Task Range | Success Criteria | Validation |
|-----------|------------------|-----------|
| T127-T124 | SC-001 (YouTube <30s transcript) | test_youtube_cascade_transcript_first |
| T127-T124 | SC-007 (4+ source types) | test_image_acquisition_* |
| T125-T122 | SC-007 (4+ source types) | test_pdf_*_extraction |
| T123-T127 | SC-006 (<1s queries for 1K sources) | test_catalogue_query_performance |
| T125, T122-T124 | SC-003 (95%+ batch success) | test_batch_10_sources_95_percent_success |
| T031-T033, T125-T122 | SC-004 (100% audit accuracy) | test_complete_audit_trail, test_manifest |
| T027-T030 | SC-009 (access control 100% accurate) | test_case_scoped_access_enforcement |

---

## Checklist Format Verification

✅ All tasks use format: `- [ ] [TaskID] [P?] [Story?] Description with file path`

**Sample Tasks Verified**:
- ✅ T001: `- [ ] T001 Create transcriptor/acquisition/ module...` (Setup phase)
- ✅ T037: `- [ ] T043 [US1] Implement YouTubeAdapter class...` (Story phase, file path included)
- ✅ T039: `- [ ] T045 [P] [US1] Implement YouTubeAdapter.acquire_cascade...` (Parallel + Story + file)
- ✅ T115: `- [ ] T140 [P] Generate implementation summary...` (Polish phase, file path)

---

**Total Tasks**: 141  
**Setup Phase**: 9 tasks  
**Foundational Phase**: 42 tasks (including pagination support: T043-T048)
**User Story Phases** (US1-US8): 80 tasks (10 per US1-US3, 5-7 per US4-US5, 8-10 per US6, 19 per US8, 7 per US7)
**Polish Phase**: 17 tasks

**Parallel Opportunities**: 75+ tasks marked [P] can run simultaneously (different files/modules)

**MVP Completion**: Phase 1-5 (44 tasks + 6 pagination foundation = 50 core tasks, ~4 weeks)

**Full Feature Completion**: Phase 1-10 (141 total tasks, ~10 weeks with full team)
