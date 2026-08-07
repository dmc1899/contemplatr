# Research Findings: Source Acquisition

**Phase**: 0 (Outline & Research)  
**Completed**: 2026-08-07  
**Status**: All clarifications resolved through previous `/speckit-clarify` session

---

## Research Summary

All critical technical decisions have been solidified through the clarification phase. This research document records the rationale and alternatives for key architecture decisions.

---

## 1. Cascade Acquisition Strategy

**Decision**: Implement three-tier cascade for source acquisition: **Transcripts → Audio → Video/Media**

**Rationale**:
- Investigator objective is 100% accurate "who said what" attribution
- Transcripts provide highest accuracy and fastest acquisition (<30 seconds)
- Audio extraction enables fallback transcription when transcripts unavailable (<2 minutes)
- Full media download is last resort when neither transcript nor audio accessible
- This prioritization minimizes storage costs while maximizing attribution accuracy

**Alternatives Considered**:
1. **Always download full media** → Rejected: Expensive storage, unnecessary for transcript-focused workflow
2. **Only support transcripts** → Rejected: Doesn't handle sources without transcripts; limits evidence coverage
3. **Parallel acquisition** → Rejected: Wastes resources attempting all tiers simultaneously; sequential cascade is more efficient

**Technology Choices**:
- **Transcript extraction**: `yt-dlp` (primary, supports multiple platforms) with YouTube Data API fallback
- **Audio extraction**: `ffmpeg-python` (mature, widely supported, production-grade)
- **Fallback download**: `yt-dlp` or platform-specific downloaders

**Implementation Pattern**: Each adapter implements cascade logic independently; shared cascade orchestrator coordinates retry logic and status reporting.

---

## 2. Source-Type-Specific Adapters (Ports & Adapters)

**Decision**: Implement adapter per source type (YouTube, Image, PDF, E-book, Audio, Generic) with common interface

**Rationale**:
- Each source type has unique capabilities and failure modes
- Cascade logic differs per type (YouTube has transcripts; images have OCR; PDFs have native text)
- Pluggable design allows adding new source types without modifying core logic
- Aligns with Constitution principle VI (Ports & Adapters)

**Adapters in Scope**:
1. **YouTube Adapter**: Transcript detection → audio extraction → video download
2. **Image Adapter**: OCR capability detection (defers OCR to downstream), stores image with extractability flags
3. **PDF Adapter**: Native text extractability detection (defers OCR to downstream for scanned PDFs), stores with extraction method
4. **E-book Adapter**: Text extraction capability reporting, chapter/section metadata
5. **Audio Adapter**: Stores audio with transcription-ready flag and suggested method
6. **Generic Adapter**: Fallback for unknown types; accepts user-provided metadata

**Adapter Interface** (contracts/base-adapter.yaml):
```yaml
interface Adapter:
  methods:
    - detect_capabilities() → CapabilityReport
    - acquire_cascade() → AcquisitionResult  # Returns what was acquired (transcript/audio/video)
    - validate_deduplication() → DeduplicationSignature
    - extract_metadata() → SourceMetadata
```

---

## 3. Deduplication Strategies

**Decision**: Source-type-specific deduplication strategies behind common interface

**Rationale** (from clarification Q1):
- YouTube videos can be identified by upload datetime (same video re-uploaded at different times = different evidence)
- Documents deduped by cryptographic content hash (SHA-256; identical content = same source)
- Images deduped by filename + dimensions + date_captured (multiple instances of same photo are duplicates)
- Each adapter implements its own deduplication logic; system reports confidence level and allows override

**Deduplication Rules**:
| Source Type | Primary Key | Confidence | Override? |
|-------------|-------------|-----------|----------|
| YouTube | upload_datetime | Medium-High | Yes (investigator decides) |
| PDF | SHA256(content) | Very High | Yes (for corrupted versions) |
| Image | filename + dimensions + date | High | Yes (for edited versions) |
| E-book | SHA256(content) | Very High | Yes |
| Audio | SHA256(content) + duration | Very High | Yes |
| Generic | Investigator-provided ID | N/A | Yes (required) |

**Implementation Pattern**: Abstract deduplication interface; each adapter provides `get_dedup_signature()` returning hashable tuple for comparison.

---

## 4. Storage Strategy: Always Download + Track Origin

**Decision** (from clarification Q2): Always download all content to local storage; maintain origin reference for provenance

**Rationale**:
- Full custody chain required for evidence integrity (chain-of-custody compliance)
- Original source URL recorded in acquisition metadata for provenance verification
- Download enables offline analysis and prevents broken link issues
- Cost optimization: prioritize transcripts (smallest) over video (largest)

**Storage Tiers**:
1. **Transcripts** (~100KB per source) → Always download
2. **Audio** (~50MB per 1-hour source) → Always download when no transcript
3. **Video** (~500MB-2GB per source) → Download only as fallback

**Origin Tracking** (metadata):
```python
original_location: str  # URL or file path
acquisition_timestamp: datetime
content_type_acquired: Literal["transcript", "audio", "video"]
transcript_url: Optional[str]  # Where transcript came from
audio_extracted_from: Optional[str]  # "youtube_video" or "native_audio_file"
```

---

## 5. Network Resilience: Exponential Backoff Retry

**Decision** (from clarification Q3): Exponential backoff with 3 attempts, delays 1s → 5s → 30s

**Rationale**:
- Handles transient network failures (common in investigative environments)
- Clear failure reporting after final attempt
- Manual retry option allows investigator intervention
- Exponential delays reduce system load during outages

**Retry Logic**:
```python
attempts = [
    (delay=1s, label="Immediate retry"),
    (delay=5s, label="Short backoff"),
    (delay=30s, label="Long backoff"),
]
# After 3 attempts fail: report error with specific reason
# Options: network error, authentication required, file format unsupported, storage full, region-blocked, private
# Investigator can retry manually or try alternative acquisition method
```

---

## 6. Access Control: Case-Scoped + Draft Mode

**Decision** (from clarifications Q4 & Q5): 
- Case-scoped access: sources linked to cases, only assigned investigators access
- Draft mode: sources acquired without case, assigned to cases later
- Audit logging: all access tracked with investigator identity, timestamp, action, case status

**Rationale**:
- Evidence must be associated with proper case for chain-of-custody
- Draft mode allows preliminary evidence collection before formal case creation
- Full audit trail ensures compliance and security

**Access Rules**:
- **Draft sources** (case_id = NULL): Accessible only to acquiring investigator
- **Case-associated sources** (case_id = CASE_X): Accessible to investigators assigned to CASE_X
- **Admin override**: System administrators access all sources for maintenance

**Audit Logging**:
```python
AccessLog:
  - access_id: UUID
  - source_id: UUID
  - investigator_id: str
  - access_action: Literal["view", "download", "export"]
  - timestamp: datetime
  - case_id: Optional[str]  # case association status
  - ip_address_hash: str  # for forensic audit
```

---

## 7. Metadata Enrichment: Text Extractability Flags

**Decision**: Track text extraction capability for all sources; defer actual extraction to downstream systems

**Rationale**:
- Acquisition system detects capabilities; extraction is separate concern
- Allows investigators to prioritize high-value sources (extractable text > non-extractable)
- Reduces acquisition system complexity; OCR/text extraction handled by specialized systems

**Metadata Flags**:
- `transcript_available: bool` (YouTube)
- `audio_extractable: bool` (video sources)
- `text_extractable: bool` (PDF native text)
- `text_extractable_ocr: bool` (PDF/image OCR capability detected)
- `extraction_method: Literal["native", "ocr", "none"]`

---

## 8. Error Reporting: Specific Failure Reasons

**Decision**: Report specific acquisition failure reasons to enable targeted retry strategies

**Rationale**:
- Generic "download failed" unhelpful; specific reasons guide investigator action
- Region-blocked → different retry strategy than authentication required
- Storage full → cleanup required before retry
- Video private → no retry possible

**Failure Reason Taxonomy**:
- `network_error` → Retry with exponential backoff
- `authentication_required` → Re-authenticate and retry
- `file_format_unsupported` → Cannot acquire; try alternative source
- `storage_full` → Free space and retry
- `region_blocked` → VPN/proxy needed or skip
- `source_private` → Access denied; cannot retry
- `transcript_unavailable` → Proceed to audio extraction
- `audio_extraction_failed` → Proceed to video download
- `video_download_failed` → Cannot proceed; report

---

## 9. Batch Acquisition: Progress Tracking

**Decision**: Support batch operations on 10+ sources with per-source progress tracking

**Rationale** (from SC-003: 95%+ success rate on 10-source batch):
- Investigators often collect evidence in batches
- Per-source status enables clear failure reporting
- Partial success acceptable with clear indication of what failed

**Progress Reporting**:
```python
BatchResult:
  - total_requested: int
  - successful: int  # Transcript, audio, or video acquired
  - failed: int
  - status_per_source: List[AcquisitionResult]  # Detailed status per source
  - estimated_storage_used: str  # e.g., "2.3 GB"
  - estimated_time: str  # e.g., "5 minutes"
```

---

## Technology Stack Decisions

| Component | Choice | Rationale |
|-----------|--------|-----------|
| YouTube transcript | yt-dlp | Open-source, supports multiple platforms, no API key required initially |
| YouTube fallback | YouTube Data API | Official API; supports captions, transcript metadata |
| Audio extraction | ffmpeg-python | Production-grade, widely supported, handles all audio formats |
| PDF text extraction | pdfplumber | Mature, reliable, detects scanned vs. native text |
| Image OCR detection | pytesseract (Tesseract wrapper) | Capability detection only; actual OCR deferred |
| E-book extraction | ebooklib + chardet | Standard e-book support with encoding detection |
| Serialization | JSON | Standard format for manifests; human-readable |
| Storage abstraction | pathlib (local) or cloud SDK TBD | Decision deferred to Phase 1; interface abstracted |
| Testing | pytest | Existing Contemplatr standard |

---

## Design Decisions to Revisit in Phase 1

1. **Storage Layer Abstraction**: Local filesystem vs. cloud storage (S3, GCS, etc.) — interface design TBD
2. **Case Management Integration**: Assume existing system; contract TBD in Phase 1
3. **Concurrent Acquisition**: Single-threaded vs. async/concurrent cascade logic — performance implications TBD
4. **OCR Implementation**: Deferred; Phase 1 design documents interface for downstream OCR system
5. **Streaming Sources**: Live streams explicitly out of scope; post-recorded only — confirm in Phase 1

---

## Compliance & Governance

✅ All decisions align with Contemplatr Constitution v2.0.0:
- **Ports & Adapters**: Per-source adapters with common interface
- **Domain Independence**: Cascade logic independent of specific APIs/tools
- **Testability**: Each adapter testable independently with mocks
- **Observability**: Comprehensive metadata and audit logging
- **Immutability**: Source records and access logs append-only

All 9 user stories in spec are addressable with this architecture.

---

## Resolution Status

✅ **COMPLETE**: All NEEDS CLARIFICATION items resolved.  
✅ **READY FOR PHASE 1**: Design artifact generation (data-model.md, contracts/, quickstart.md)
