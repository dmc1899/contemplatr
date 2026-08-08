# Feature Specification: Source Acquisition

**Feature Branch**: `001-source-acquisition`

**Created**: 2026-08-07

**Status**: Draft

**Input**: Investigator needs to acquire diverse multimedia sources **with priority on extracting textual and transcript content** to enable 100% accurate attribution of who said what, for constructing crime-solving evidence catalogues and timelines. For sources lacking direct transcripts, the system acquires audio for transcription. Video/media file download is a fallback option when transcripts and audio are unavailable.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add YouTube Video Source with Transcript Priority (Priority: P1)

An investigator discovers a YouTube video containing eyewitness testimony or relevant context to a case. They need to acquire textual content (transcript, caption, or audio) from the video to enable accurate attribution of statements. Full video download is a fallback option.

**Why this priority**: YouTube videos are a primary source of witness testimony. Accurate transcripts/captions enable precise attribution; audio extraction enables transcription; full video download is a last resort for sources without available transcripts or audio.

**Cascade Acquisition Strategy**:
1. Try to acquire YouTube auto-generated or manual transcripts/captions (fastest, most accurate)
2. If no transcript available, extract and acquire audio track from video (enables transcription)
3. If neither transcript nor audio accessible, download full video (last resort)

**Independent Test**: Can be fully tested by providing a YouTube URL and verifying the system attempts transcript acquisition first, then audio extraction, finally video download if needed. Metadata indicates which content type was acquired and why.

**Acceptance Scenarios**:

1. **Given** an investigator has a YouTube URL with available captions/transcript, **When** they provide the URL, **Then** the system acquires the transcript/caption and stores it with metadata (language, source: auto/manual, title, uploader, URL)
2. **Given** a YouTube video without transcript but with audio, **When** acquisition is attempted, **Then** the system extracts and stores the audio file with metadata (duration, format, bitrate, indication that audio extraction was performed)
3. **Given** a YouTube video without transcript or extractable audio, **When** acquisition is attempted, **Then** the system downloads the full video and logs that video download occurred as fallback to transcript/audio
4. **Given** acquisition has completed, **When** the investigator views acquisition details, **Then** metadata clearly indicates which content type was acquired (transcript/audio/video) and why, with acquisition timestamp and source URL
5. **Given** acquisition fails (e.g., video is private, deleted, or region-blocked), **When** the investigator attempts acquisition, **Then** system returns a clear error message indicating the specific reason (region-blocked, private, transcript unavailable, audio extraction failed, video download failed)

---

### User Story 2 - Add Image Source (Priority: P1)

An investigator collects photographs, screenshots, or other still images as evidence. They need to acquire these images and make them available for claim extraction and timeline construction.

**Why this priority**: Images are fundamental evidence sources in crime investigation (crime scene photos, suspect photos, documentary evidence). Equal priority to video as a core acquisition type.

**Independent Test**: Can be fully tested by uploading/acquiring a single image and verifying it appears in the acquisition catalogue with metadata. Delivers ability to source image evidence.

**Acceptance Scenarios**:

1. **Given** an investigator has an image file or image URL, **When** they provide it to the acquisition system, **Then** the system acquires the image and stores metadata (filename, format, dimensions, date captured if available, source URL)
2. **Given** an image has been acquired, **When** the investigator views the acquisition history, **Then** the image appears with full metadata and a thumbnail preview
3. **Given** multiple images are provided, **When** the investigator performs batch acquisition, **Then** all images are acquired with individual metadata tracking

---

### User Story 3 - Add PDF Document Source (Priority: P1)

An investigator collects PDFs (reports, statements, documents) as evidence. They need to acquire these documents and make text extractable for claim extraction.

**Why this priority**: PDFs are critical for documentary evidence (police reports, statements, official documents). Core acquisition type for evidence-based investigation.

**Independent Test**: Can be fully tested by acquiring a PDF document and verifying it appears in the catalogue with extractable text metadata. Delivers ability to source documentary evidence.

**Acceptance Scenarios**:

1. **Given** an investigator has a PDF file, **When** they provide it to the acquisition system, **Then** the system acquires the PDF and stores metadata (filename, page count, extractable text indicator, upload timestamp)
2. **Given** a PDF has been acquired, **When** the investigator views acquisition details, **Then** the system indicates whether text is extractable and provides a preview
3. **Given** a PDF with scanned images (non-OCR), **When** the investigator views it, **Then** the system clearly indicates that text extraction is not available

---

### User Story 4 - Add E-book Source (Priority: P2)

An investigator acquires e-books (Kindle format, EPUB, etc.) containing relevant information. They need to acquire these and make content available for analysis.

**Why this priority**: E-books provide contextual information and are less common than video/image/PDF but still important for comprehensive evidence gathering.

**Independent Test**: Can be fully tested by acquiring an e-book and verifying metadata and text extraction capability. Delivers ability to source literary/contextual evidence.

**Acceptance Scenarios**:

1. **Given** an investigator has an e-book file (Kindle, EPUB, etc.), **When** they provide it to the acquisition system, **Then** the system acquires it and stores metadata (title, author, format, page count)
2. **Given** an e-book has been acquired, **When** the investigator views acquisition details, **Then** the system indicates text extraction capability and provides a preview of extractable chapters/sections

---

### User Story 5 - Add Generic Multimedia Source (Priority: P2)

An investigator discovers other multimedia resources (audio files, podcasts, websites, archived social media, etc.). They need a flexible acquisition mechanism for sources that don't fit predefined categories.

**Why this priority**: Coverage of emerging or uncommon sources is important for comprehensive investigation but can use generic handling mechanism.

**Independent Test**: Can be fully tested by acquiring a generic multimedia resource and verifying it appears in the catalogue with source information. Delivers extensibility for unexpected evidence types.

**Acceptance Scenarios**:

1. **Given** an investigator has a multimedia source (audio file, website snapshot, etc.), **When** they provide metadata (source type, URL or file), **Then** the system acquires it and stores metadata with the specified source type
2. **Given** an unknown source type, **When** the system encounters it, **Then** it gracefully handles it with generic metadata (filename, format, acquisition timestamp)

---

### User Story 6 - Manage Acquisition Metadata (Priority: P2)

An investigator needs to organize, filter, and search acquired sources by type, date, source, or other attributes. They need to view acquisition history and understand what has been collected.

**Why this priority**: Essential for investigation workflow - investigators must understand what evidence is available and locate specific acquisitions from large collections.

**Independent Test**: Can be fully tested by acquiring multiple sources and filtering/searching by metadata attributes. Delivers evidence organization capability.

**Acceptance Scenarios**:

1. **Given** multiple sources have been acquired, **When** the investigator filters by source type (e.g., "videos"), **Then** only sources of that type are displayed
2. **Given** a large acquisition catalogue, **When** the investigator searches by date range, **Then** only sources acquired in that period are displayed
3. **Given** sources have been acquired from different sources, **When** the investigator groups by source, **Then** sources are organized and counts are displayed

---

### User Story 7 - Export Acquisition Manifest (Priority: P3)

An investigator needs to export a manifest of all acquired sources for evidence chain-of-custody documentation, sharing with other investigators, or downstream processing systems.

**Why this priority**: Important for audit trail and formal evidence handling but not blocking core acquisition capability. Can be added after basic acquisition is working.

**Independent Test**: Can be fully tested by exporting a manifest in a standard format and verifying completeness. Delivers evidence documentation capability.

**Acceptance Scenarios**:

1. **Given** sources have been acquired, **When** the investigator requests an export, **Then** a manifest file is generated containing all source metadata in a standard format (JSON, CSV)
2. **Given** an export manifest, **When** it is reviewed, **Then** it includes chain-of-custody information (acquisition timestamp, who acquired, source URL/location)

---

### User Story 8 - Acquire Paginated Web Resources with Sequence Preservation (Priority: P2)

An investigator discovers archival documents or evidence repositories organized as paginated websites where each page contains embedded images or resources that must be acquired in strict sequence to preserve documentary integrity. For example, historical archive pages like `https://www.history-matters.com/archive/jfk/arrb/master_med_set/md87/html/md87_0001a.htm` followed by `md87_0002a.htm` with embedded images.

**Why this priority**: Paginated resources are critical for archival documents, historical records, and evidence repositories where sequence and order establish chain-of-custody and documentary authenticity. P2 priority as this is a specialized use case but important for comprehensive evidence gathering.

**Cascade Acquisition Strategy for Paginated Resources**:
1. Accept pagination rule (URL pattern, stop condition, max pages)
2. For each page in sequence: extract and acquire embedded images/resources in order
3. Store each acquisition with explicit sequence_number to preserve order
4. Link all acquisitions in sequence together with sequence_group_id for navigation and review
5. Generate manifest showing complete sequence with page-by-page breakdown

**Independent Test**: Can be fully tested by providing a paginated URL pattern and verifying the system acquires all pages in sequence, preserves order, extracts embedded resources, and maintains sequence metadata. Delivers capability to acquire documentary evidence with integrity.

**Acceptance Scenarios**:

1. **Given** an investigator has a paginated website URL pattern with rules (next page template, stop condition), **When** they provide the pattern and rules, **Then** the system acquires all pages and embedded resources in sequence, storing each with sequence_number
2. **Given** a paginated acquisition is in progress, **When** pages are being acquired, **Then** the system displays progress (current page X of Y, embedded resources extracted per page)
3. **Given** a paginated sequence has been completed, **When** the investigator views the sequence, **Then** all pages are displayable in order with embedded resources and metadata showing original page sequence
4. **Given** a user views resources from a paginated sequence, **When** they navigate between pages, **Then** the sequence order is preserved (page 1, 2, 3, etc.) and previous/next page navigation is available
5. **Given** a paginated acquisition fails mid-sequence (e.g., network error on page 5 of 10), **When** the investigator retries, **Then** the system resumes from the failed page, preserves already-acquired pages with their sequence numbers, and completes the remaining pages
6. **Given** acquisition of a paginated sequence is complete, **When** exporting the manifest, **Then** the manifest includes the complete sequence with all pages and embedded resources grouped and ordered

---

### Edge Cases

- What happens when a YouTube video has no transcript/captions AND no extractable audio?
- What happens when a transcript is available but in an unsupported language?
- What happens when a PDF or image is encrypted or password-protected?
- What happens when an image is corrupted or an invalid file format is provided?
- What happens when OCR detection fails (unable to determine if image contains extractable text)?
- What happens when network connectivity is lost during audio extraction or transcript acquisition?
- What happens when the same source is added multiple times (deduplication)?
- What happens when source storage quota is reached?
- What happens when a YouTube video is regional-blocked (transcript/audio extraction unavailable)?
- What happens when a transcript exists but is auto-generated with poor quality?

## Clarifications

### Session 2026-08-07

- Q: How should the system identify when the same source has already been acquired to prevent duplicates (FR-010)? → A: Source-type-specific deduplication strategies (YouTube: upload datetime comparison, documents: content hash, images: filename + dimensions) behind a common technical interface with confidence levels and investigator override capability
- Q: For remote sources (YouTube, images from URLs, PDFs from web), should the system download the content locally or maintain a reference? → A: Always download all content to ensure full custody and evidence availability, but always maintain reference to original source location for provenance and chain-of-custody
- Q: When a download fails due to network issues, how should the system handle retries? → A: Exponential backoff with 3 retry attempts (1s, 5s, 30s delays), clear failure reporting after final attempt, and ability to manually retry
- Q: What access control requirements must the acquisition system enforce? → A: Case-scoped access control where sources are linked to cases and only assigned investigators can access case sources, with complete audit logging of all access and admin override capability
- Q: Must a case exist before acquiring sources, or should draft mode be supported? → A: Support draft mode where sources can be acquired unassociated and assigned to cases later, enabling flexible evidence collection workflow before formal case creation

### Session 2026-08-07 (Update)

- **Critical Reframing**: System objective is **100% accurate transcription of individual attribution** (who said what). Acquisition priority hierarchy:
  1. **Transcripts/Captions** (fastest, highest accuracy for speaker attribution)
  2. **Audio tracks** (for fallback transcription when captions unavailable)
  3. **Media files** (last resort when neither transcript nor audio accessible)
  - For all source types, prioritize text content over bulk media: PDF text > image OCR > video transcript/audio > downloaded media files
  - This reframes success metrics from video file size/speed to transcript/text acquisition speed
  - Metadata must track `content_type_acquired` (transcript|audio|video) and availability flags (transcript_available, audio_extractable, text_extractable_ocr)

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST implement cascade acquisition strategy for YouTube sources: (1) detect and acquire available transcripts/captions (auto-generated or manual), (2) if unavailable, extract and acquire audio track, (3) if audio unavailable, download full video. System MUST store original URL as provenance reference and track which content type was acquired (transcript, audio, or video)
- **FR-002**: System MUST detect and report text extractability for all acquired content: for PDFs (OCR-capable vs scanned-only), images (OCR capability), videos/audio (transcript/audio available), e-books (text extractable). System MUST acquire the highest-priority content type available per cascade strategy (text > audio > media file)
- **FR-003**: System MUST accept image files (JPG, PNG, GIF, WebP) and download them locally. System MUST detect and report whether images contain extractable text (OCR-capable). Store metadata including dimensions, format, capture date if available, original source URL if from web, and OCR extractability status
- **FR-004**: System MUST accept e-book files (EPUB, Kindle format, PDF-formatted e-books) and download them locally with chapter/section metadata and original source reference
- **FR-005**: System MUST accept generic multimedia sources (audio files, website archives, social media snapshots) and download them locally with user-provided or inferred source type
- **FR-006**: System MUST store acquisition metadata for every source including: original source location (URL or upload location), acquisition timestamp, source type, file metadata, downloaded file path, acquisition status, and uploader/author information where available
- **FR-007**: System MUST provide a queryable acquisition catalogue where investigators can filter and search by source type, date range, source location, or free-text metadata
- **FR-008**: System MUST handle acquisition errors gracefully with exponential backoff retry strategy: 3 attempts with 1-second, 5-second, and 30-second delays between retries. After final failure, MUST report specific failure reasons (network error, authentication required, file format unsupported, storage full, etc.) and allow manual retry
- **FR-009**: System MUST support batch acquisition of multiple sources with progress tracking
- **FR-010**: System MUST prevent duplicate acquisitions using source-type-specific deduplication strategies behind a common technical interface. Examples: YouTube uses upload datetime comparison, documents use cryptographic content hash, images use filename + dimensions matching. All strategies MUST report detected duplicates with confidence level and allow investigators to confirm or override
- **FR-011**: System MUST provide export capability to generate acquisition manifests in machine-readable format (JSON) for chain-of-custody and downstream processing
- **FR-012**: System MUST log all acquisition activities (who, what, when, from where) for audit and evidence integrity purposes
- **FR-013**: System MUST support two acquisition modes: draft mode (sources acquired without case association) and case-scoped mode (sources immediately associated with a case). Investigators can create draft sources independently, then assign them to cases later
- **FR-014**: System MUST enforce case-scoped access control where each case-associated source is linked to a specific case, and only investigators assigned to that case can access the source. Draft sources are accessible only to the acquiring investigator until assigned to a case. System administrators may access all sources for maintenance and compliance purposes
- **FR-015**: System MUST audit-log all access to sources (view, download, export) including investigator identity, timestamp, action taken, and case association status, to maintain evidence chain-of-custody
- **FR-016**: System MUST support paginated web resource acquisition where users specify a URL pattern (e.g., page template with {{page_number}} placeholder) and pagination rules (next page pattern, stop condition, max pages). System MUST acquire all pages in sequence, extracting and storing embedded images/resources with explicit sequence numbers to preserve page order
- **FR-017**: System MUST preserve page sequence for paginated acquisitions by storing sequence_number and sequence_group_id for each acquisition, enabling investigators to view pages in original order and navigate between pages (previous/next)
- **FR-018**: System MUST support resumable pagination where a failed page acquisition can be retried and resumed from the failure point, preserving already-acquired pages with their sequence numbers and completing remaining pages
- **FR-019**: System MUST extract and link all embedded resources (images, PDFs, files) from each page in a paginated sequence, storing each resource with its parent page reference and sequence position for chain-of-custody

### Key Entities *(include if feature involves data)*

- **Source**: Represents an acquired piece of evidence stored locally. Attributes: source_id, case_id (optional; NULL for draft sources, assigned case_id when associated with an investigation), source_type (video, image, pdf, ebook, audio, generic), original_location (URL, file path, or upload location where source originated), local_storage_path (file path to downloaded content), acquisition_timestamp, acquired_by (investigator), status (acquired, pending, failed, draft), metadata (content-specific attributes including uploader/author where available)
- **Acquisition**: Represents the act of acquiring a source. Attributes: acquisition_id, source_id, acquired_by (investigator), acquisition_method (download, reference, upload), timestamp, duration, status, error_message (if failed)
- **SourceMetadata**: Represents content-specific metadata for different source types:
  - **VideoMetadata**: title, uploader, duration, upload_date, resolution, platform, transcript_available (bool), transcript_language (if available), audio_extractable (bool), content_type_acquired (transcript|audio|video indicating which was actually acquired)
  - **ImageMetadata**: filename, format, dimensions, date_captured, camera_info, text_extractable_ocr (bool), ocr_language (if applicable)
  - **DocumentMetadata**: filename, page_count, text_extractable (bool), text_extractable_ocr (bool for scanned), file_size, format, extraction_method (native|ocr)
  - **AudioMetadata**: filename, duration, format, bitrate, source_type (extracted_from_video|native_audio_file), transcription_ready (bool), suggested_transcription_method
- **AcquisitionManifest**: Represents an exported catalogue of acquired sources. Attributes: manifest_id, created_timestamp, created_by, sources (list of source metadata), source_count, total_size
- **AccessLog**: Represents audit trail of source access. Attributes: access_id, source_id, investigator_id, access_action (view, download, export), timestamp, ip_address_hash (for forensic audit)

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Investigators can acquire YouTube transcript/captions from URL to local storage and catalogue in under 30 seconds. If no transcript available, audio extraction completes in under 2 minutes. Video download (if fallback required) completes in under 3 minutes
- **SC-002**: Investigators can acquire and download 50+ sources with reliable metadata tracking and full local storage without system degradation
- **SC-003**: Batch acquisition and download of 10 sources completes with 95%+ success rate and provides clear reporting on any failures
- **SC-004**: All acquisition operations are logged with 100% accuracy for audit trail and evidence chain-of-custody including original source location
- **SC-005**: System supports acquisition and storage of sources up to 2GB per file without data loss or corruption
- **SC-006**: Acquisition catalogue queries (filter, search) return results in under 1 second for collections up to 1,000 sources
- **SC-007**: At least 4 different multimedia source types (video, image, PDF, e-book) are supported in initial release
- **SC-008**: Investigators can export a complete acquisition manifest containing all sources with full metadata
- **SC-009**: System correctly enforces case-scoped access: investigators assigned to one case cannot access sources from other cases, with 100% access denial accuracy and complete audit trail of access attempts
- **SC-010**: Investigators can acquire paginated sequences (10+ pages) with 95%+ success rate preserving strict page order, extracting embedded resources, and maintaining navigable sequences with complete metadata
- **SC-011**: Paginated acquisition sequences can be resumed after network failure or interruption, completing remaining pages while preserving already-acquired pages with correct sequence numbers

## Assumptions

- **Technical environment**: Python 3.11+ runtime with access to external APIs for YouTube transcript/caption extraction (YouTube Data API or yt-dlp), audio extraction tools (ffmpeg-python), and text extraction capability detection (PDF, image OCR libraries)
- **Storage**: Sufficient local filesystem or cloud storage capacity to download and store all acquired sources at full quality. Multiple terabyte capacity assumed for typical investigation workloads
- **Network**: Stable internet connectivity available for downloading remote sources during acquisition. Retry mechanisms will handle transient network failures
- **Authentication**: YouTube and other platform authentication (API keys, OAuth) will be configured outside of this feature; feature assumes valid credentials are available
- **Scope boundaries**: 
  - Transcription service (converting audio to text) is out of scope; system acquires transcripts when available and audio for downstream transcription
  - Diarization and claim extraction are out of scope for this feature (handled by downstream systems)
  - UI/frontend for acquisition is out of scope (feature provides acquisition APIs/services; UI is separate)
  - Real-time streaming/live video capture is out of scope (post-recorded sources only)
  - Decryption of password-protected sources is out of scope (system will report requiring password)
  - OCR implementation is out of scope; system reports OCR capability detection but defers OCR execution to downstream text extraction systems
- **Data governance**: All acquired sources will be stored subject to legal evidence handling requirements (implementation details deferred to planning)
- **Existing system**: Will leverage existing Contemplatr authentication and storage infrastructure (if any)
- **Case management**: Assumes existing case management system or context that identifies active cases and investigator-to-case assignments. Acquisition system will use this to enforce access control
- **Domain model**: System will apply Ports & Adapters architecture with domain-independent acquisition logic and technology-specific adapters per source type
