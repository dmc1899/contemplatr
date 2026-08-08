# contemplatr

Audio transcription and diarization service for processing video/audio content with speaker identification.

## Prerequisites

- **macOS** (uses Homebrew for dependencies)
- **Python 3.10 or 3.11** (most robust for ML libraries)
- **uv** (Python package manager)

## System Setup

Install system dependencies:

```bash
brew install pkg-config ffmpeg
export DYLD_FALLBACK_LIBRARY_PATH="$(brew --prefix)/lib:$DYLD_FALLBACK_LIBRARY_PATH"
```

## Environment Configuration

### Hugging Face API

```bash
export HF_TOKEN=your_token_here
```

### Corporate Environment (with SSL Proxy)

If using a corporate proxy, configure SSL certificates:

**For uv:**
```bash
export SSL_CERT_FILE=~/root-ca-intermediate-ca/new-merged-cabundle.pem
```

**For Python:**
```bash
cat /path/to/cacert.pem >> /workingdir/.venv/lib/python3.*/site-packages/certifi/cacert.pem
export SSL_CERT_FILE=/path/to/cacert.pem
```

**For Node.js:**
```bash
export NODE_EXTRA_CA_CERTS=~/root-ca-intermediate-ca/new-merged-cabundle.pem
```

## Installation

Install dependencies:

```bash
uv sync
```

For spec-kit CLI:

```bash
uv tool install specify-cli --from git+https://github.com/github/spec-kit.git@v0.16.0
```

or
```bash
uv tool install specify-cli
```

## Project Structure

```
contemplatr/
├── acquirer/                         # Source acquisition service (new)
│   ├── src/acquirer/                # Python library (src/ layout)
│   ├── tests/                       # Test suite
│   ├── pyproject.toml               # Build config
│   └── README.md                    # Service documentation
├── transcriptor/                     # Transcription & diarization service
│   └── README.md                    # Service documentation
├── specs/                           # Feature specifications
│   └── 001-source-acquisition/      # Acquirer service spec
└── LICENSE, README.md               # Project root
```

## Services

### Acquirer Service

Source acquisition library with cascade priority (text → audio → media).

**Location**: [acquirer/](acquirer/)

**Features**:
- YouTube transcript extraction (<30s)
- Audio extraction & fallback
- Image OCR capability detection
- PDF text extraction (native + OCR)
- E-book, generic, and paginated web resource support
- Deduplication with confidence scoring
- Draft/case-scoped access control
- Immutable audit logging

**Quick Start**:
```bash
cd acquirer/
uv sync
uv run pytest tests/ -v
```

See [acquirer/README.md](acquirer/README.md) for detailed documentation.

### Transcriptor Service

Audio transcription and speaker diarization service.

**Location**: [transcriptor/](transcriptor/)

See [transcriptor/README.md](transcriptor/README.md) for detailed usage instructions.

## Running

### Acquirer Service

```bash
cd acquirer/
uv sync
uv run pytest tests/  # Run tests
# See service README for usage examples
```

### Transcriptor Service

See [transcriptor/README.md](transcriptor/README.md) for detailed usage instructions.


## Changing VIRTUAL_ENV in VS Code
