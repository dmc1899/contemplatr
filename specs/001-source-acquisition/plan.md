# Implementation Plan: Source Acquisition

**Branch**: `001-source-acquisition` | **Date**: 2026-08-07 | **Spec**: [specs/001-source-acquisition/spec.md](spec.md)

**Input**: Feature specification from `/specs/001-source-acquisition/spec.md`

## Summary

**Primary Requirement**: Investigators need to acquire diverse multimedia sources with priority on extracting textual and transcript content to enable 100% accurate "who said what" attribution for evidence catalogues and crime-solving timelines.

**Technical Approach**: 
- **Cascade Acquisition Strategy**: For each source type, attempt content acquisition in order of priority: (1) transcripts/captions, (2) audio tracks, (3) full media files.
- **Ports & Adapters Architecture**: Domain-independent acquisition logic with source-type-specific adapters (YouTube, images, PDFs, e-books, audio, generic).
- **Access Control**: Case-scoped source linking with draft mode support for flexible evidence collection before formal case creation.
- **Observability**: Comprehensive metadata tracking and audit logging for chain-of-custody compliance.

## Technical Context

**Language/Version**: Python 3.11+

**Primary Dependencies**: 
- YouTube transcript extraction: `yt-dlp` with YouTube Data API fallback
- Audio extraction: `ffmpeg-python`
- OCR capability detection: `pdf2image`, `pytesseract` (for capability detection, not execution)
- PDF text extraction: `PyPDF2` or `pdfplumber`
- Data serialization: JSON for manifests
- Storage management: `pathlib` for filesystem operations

**Storage**: Multi-terabyte filesystem or cloud storage for multimedia sources. Local OR cloud storage abstraction (decision deferred to Phase 1 design).

**Testing**: `pytest` with integration tests for each adapter; unit tests for cascade logic and deduplication

**Target Platform**: Python 3.11+ runtime (Lambda, CLI, ECS, or other execution environment)

**Project Type**: Library (domain-independent acquisition service with pluggable adapters for each source type)

**Performance Goals**:
- YouTube transcript acquisition: <30 seconds
- Audio extraction (if no transcript): <2 minutes
- Video download (fallback): <3 minutes
- Catalogue queries: <1 second for 1,000 sources
- Batch acquisition of 10 sources: 95%+ success rate

**Constraints**: 
- Exponential backoff retry (1s, 5s, 30s) for network failures
- 2GB per-file size limit
- Case-scoped access enforcement with 100% accuracy
- 100% audit logging accuracy for chain-of-custody

**Scale/Scope**: 
- Support 50+ sources without degradation
- 4+ source types (video, image, PDF, e-book) + generic fallback
- Batch operations on 10+ sources
- 1,000+ sources in catalogue with sub-second queries
- Multi-case isolation with investigator-to-case assignment

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

✅ **I. Functional Core, Imperative Shell**: Cascade acquisition logic (transcript → audio → video) isolated as pure functions; orchestration and I/O in adapters and shell.

✅ **II. Composability Over Complexity**: Acquisition system designed as composable adapters per source type, each handling cascade logic independently but using shared deduplication and access control interfaces.

✅ **III. Immutability by Default**: Source and acquisition metadata stored as immutable records; status transitions documented without mutation.

✅ **IV. Isolated Side Effects**: YouTube API calls, audio extraction, file downloads, database access, and logging all explicit and separated from cascade acquisition logic.

✅ **V. Progressive Abstraction**: Cascade strategy (attempt levels), adapter pattern (per-source), orchestration layer (case/access control), each operating at appropriate abstraction level.

✅ **VI. Ports and Adapters Architecture**: Domain acquisition logic independent of YouTube API choice (yt-dlp vs Data API), storage layer (filesystem vs cloud), or access control implementation.

✅ **VII. Domain Logic Independence**: Cascade acquisition logic reusable from CLI, Lambda, web API, batch jobs, or other runtimes; no framework assumptions.

✅ **VIII. Separation of Logic and Infrastructure**: Domain cascade logic independent of storage choice, API library choice, or database implementation.

✅ **IX. Technology-Agnostic Domain Design**: Acquisition requirements independent of YouTube Data API version, ffmpeg version, or OCR library; contracts specify what, not how.

✅ **X. Testability as First-Class Concern**: Each cascade level testable independently; each adapter testable with mocks; deduplication interface testable with fixtures.

✅ **XI. Architectural Fitness Functions**: SC-001 (performance), SC-003 (batch success rate), SC-004 (logging accuracy), SC-006 (query performance), SC-009 (access control accuracy) are measurable fitness checks.

✅ **XII. Explicit Architectural Boundaries**: Adapter interface boundary (per-source), cascade logic boundary (acquisition service), access control boundary (case-scoped), audit logging boundary (all access).

✅ **XIII. Version Everything**: All source metadata, acquisition methods, content types acquired, and access logs versioned and immutable per Additive Data principle.

✅ **XIV. Additive Data Management**: Source records, acquisition events, and access logs are append-only; no deletions; status transitions tracked additively.

✅ **XV. Observability and Traceability**: content_type_acquired metadata, acquisition timestamps, access_id audit logs, error reporting with specific reasons (region-blocked, private, unsupported), cascade-level attempts traced.

✅ **XVI. Deterministic and Probabilistic Separation**: Cascade acquisition strategy is deterministic; external API reliability is handled via retry strategy; no probabilistic AI components.

✅ **XVII. Cost Awareness by Design**: Multi-source batch acquisition allows cost amortization; design tracks which content type acquired (cheaper transcript > audio > video storage).

✅ **XVIII. FinOps-Driven Architecture**: Storage tier decisions (transcript vs video) directly impact cost; design makes these trade-offs observable and tunable.

✅ **XIX. Clear Documentation**: Cascade strategy documented in User Story 1; metadata schema documents content_type_acquired meaning; edge cases in spec document failure modes.

**Status**: ✅ **PASS** — All 19 principles satisfied. No violations identified.

## Project Structure

### Documentation (this feature)

```text
specs/001-source-acquisition/
├── spec.md                     # Feature specification
├── plan.md                     # This file (implementation plan)
├── research.md                 # Phase 0 output: research findings & decisions
├── data-model.md               # Phase 1 output: entities, relationships, state
├── quickstart.md               # Phase 1 output: validation & runnable scenarios
├── contracts/                  # Phase 1 output: adapter interfaces, manifest schemas
│   ├── acquisition_cascade.yaml     # Cascade acquisition protocol
│   ├── youtube_adapter.yaml         # YouTube adapter contract
│   ├── image_adapter.yaml           # Image adapter contract
│   ├── pdf_adapter.yaml             # PDF adapter contract
│   └── manifest_schema.json         # Manifest export schema
├── checklists/
│   └── requirements.md         # Quality checklist (completed Phase 0)
└── tasks.md                    # Phase 2 output (/speckit-tasks command)
```

### Source Code (repository root)

```text
transcriptor/
├── acquisition/                # Source acquisition package
│   ├── __init__.py
│   ├── cascade.py              # Cascade acquisition logic (functional core)
│   ├── deduplication.py        # Deduplication strategies per source type
│   ├── access_control.py       # Case-scoped access enforcement
│   ├── audit.py                # Audit logging
│   ├── adapters/               # Source-type-specific adapters
│   │   ├── __init__.py
│   │   ├── base.py             # Base adapter interface
│   │   ├── youtube.py          # YouTube transcript/audio/video adapter
│   │   ├── image.py            # Image adapter (with OCR detection)
│   │   ├── pdf.py              # PDF adapter (with text extractability)
│   │   ├── ebook.py            # E-book adapter
│   │   ├── audio.py            # Audio file adapter
│   │   └── generic.py          # Generic multimedia fallback
│   ├── models.py               # Data models: Source, Acquisition, Metadata, etc.
│   ├── manifest.py             # Acquisition manifest generation & export
│   └── errors.py               # Custom exceptions for acquisition errors
├── tests/
│   ├── unit/
│   │   ├── test_cascade.py     # Cascade strategy tests
│   │   ├── test_dedup.py       # Deduplication unit tests
│   │   ├── test_access_control.py
│   │   └── test_models.py
│   ├── integration/
│   │   ├── test_youtube_adapter.py
│   │   ├── test_image_adapter.py
│   │   ├── test_pdf_adapter.py
│   │   ├── test_batch_acquisition.py
│   │   └── test_access_control_e2e.py
│   └── fixtures/
│       └── sample_sources.py   # Test fixtures
```
```

**Structure Decision**: [Document the selected structure and reference the real
directories captured above]

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |
