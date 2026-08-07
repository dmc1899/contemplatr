# Test Fixtures

This directory contains test fixtures and sample data for integration tests.

## Organization

- `sample_media/` - Sample multimedia files (images, PDFs, audio)
- `youtube_urls.txt` - Test YouTube URLs with known transcripts/captions
- `html/` - Sample HTML pages for pagination tests

## Sample Data

### YouTube URLs
- Video with transcript/captions
- Video with audio only
- Video requiring fallback download

### Images
- Image with text (OCR-capable)
- Image without text
- Various formats (JPEG, PNG, WebP)

### PDFs
- PDF with native text
- PDF with scanned images (OCR-required)
- Mixed native + scanned PDF

### HTML Pages
- Multi-page sequences for pagination tests
- Pages with embedded images/resources
- Pages with various stop conditions
