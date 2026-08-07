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

## Running

See [transcriptor/README.md](transcriptor/README.md) for detailed usage instructions.