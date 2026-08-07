"""
Example: Using the new transcript multi-format storage system.

Demonstrates how to use the transcript formatter and YouTube adapter
to acquire, store, and access transcripts in multiple formats.
"""

import json
import tempfile
from pathlib import Path

from acquirer.adapters.youtube import YouTubeAdapter
from acquirer.transcript_formatter import (
    TranscriptFormatter,
    TranscriptMetadata,
    generate_srt,
)


def example_acquire_transcript():
    """Example 1: Acquire transcript (automatic multi-format storage)."""
    print("=" * 70)
    print("EXAMPLE 1: Acquire YouTube Transcript (Auto Multi-Format)")
    print("=" * 70)
    
    adapter = YouTubeAdapter()
    
    # This would normally fetch a real YouTube video
    # For demo purposes, we show the call signature
    result = adapter.acquire_cascade(
        location="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        storage_path="/path/to/storage"
    )
    
    if result.status == "acquired":
        print(f"\n✅ Transcript acquired successfully!")
        print(f"Primary file (JSON): {result.file_path}")
        print(f"Export file (TXT): {result.metadata.get('plain_text_path')}")
        print(f"Available formats: {result.metadata.get('formats_available')}")
        print(f"SRT generation available: {result.metadata.get('srt_generation_available')}")
        print(f"Language: {result.metadata.get('language')}")
        print(f"Is generated: {result.metadata.get('is_generated')}")
        print(f"Snippet count: {result.metadata.get('snippet_count')}")


def example_read_saved_transcript():
    """Example 2: Read previously saved transcript from JSON."""
    print("\n" + "=" * 70)
    print("EXAMPLE 2: Read Saved Transcript (JSON Format)")
    print("=" * 70)
    
    # Load the structured JSON
    with open("/path/to/storage/transcript.json", 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Access metadata
    metadata = data["metadata"]
    snippets = data["snippets"]
    
    print(f"\n📋 Transcript Metadata:")
    print(f"  Video ID: {metadata['video_id']}")
    print(f"  Language: {metadata['language']}")
    print(f"  Is Generated: {metadata['is_generated']}")
    print(f"  Snippet Count: {metadata['snippet_count']}")
    print(f"  Extracted At: {metadata['extracted_at']}")
    
    print(f"\n📝 First 3 Snippets:")
    for i, snippet in enumerate(snippets[:3], 1):
        start_time = f"{snippet['start']:.2f}s"
        duration = f"{snippet['duration']:.2f}s"
        text = snippet['text'][:60] + "..." if len(snippet['text']) > 60 else snippet['text']
        print(f"  {i}. [{start_time}, duration {duration}] {text}")


def example_read_plain_text():
    """Example 3: Read human-readable plain text export."""
    print("\n" + "=" * 70)
    print("EXAMPLE 3: Read Plain Text Export (Human-Readable)")
    print("=" * 70)
    
    # Load the plain text version
    with open("/path/to/storage/transcript.txt", 'r', encoding='utf-8') as f:
        transcript_text = f.read()
    
    # Display first 400 characters
    print(f"\n{transcript_text[:400]}...")
    print(f"\n(Total length: {len(transcript_text)} characters)")


def example_generate_srt():
    """Example 4: Generate SRT subtitle file on-demand."""
    print("\n" + "=" * 70)
    print("EXAMPLE 4: Generate SRT Subtitle File (On-Demand)")
    print("=" * 70)
    
    # Generate SRT from saved JSON (no re-processing needed)
    srt_path = generate_srt(
        json_path="/path/to/storage/transcript.json",
        output_path="/path/to/storage/transcript.srt"
    )
    
    if srt_path:
        print(f"\n✅ SRT file generated: {srt_path}")
        
        # Display first few cues
        with open(srt_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Show first 500 characters
        print(f"\nFirst cues from SRT file:")
        print(content[:500])


def example_manual_format_conversion():
    """Example 5: Manual format conversion."""
    print("\n" + "=" * 70)
    print("EXAMPLE 5: Manual Format Conversion")
    print("=" * 70)
    
    # Sample transcript data (as returned by youtube-transcript-api)
    transcript_data = [
        {"text": "i had gotten to the funeral home with", "start": 0.08, "duration": 2.88},
        {"text": "his body", "start": 1.839, "duration": 2.96},
        {"text": "uh something in the neighborhood of 11 o'clock at night", "start": 4.799, "duration": 4.0},
    ]
    
    metadata = TranscriptMetadata(
        video_id="dQw4w9WgXcQ",
        language="en",
        is_generated=False,
        snippet_count=len(transcript_data),
        extracted_at="2026-08-07T12:34:56Z"
    )
    
    # Convert to different formats
    
    # 1. JSON format (structured)
    json_data = TranscriptFormatter.to_json(transcript_data, metadata)
    print(f"\n📄 JSON Format (snippet):")
    print(f"  Metadata: {list(json_data['metadata'].keys())}")
    print(f"  First snippet: {json_data['snippets'][0]}")
    
    # 2. Plain text format
    plain_text = TranscriptFormatter.to_plain_text(transcript_data)
    print(f"\n📝 Plain Text Format:")
    print(f"  {plain_text[:100]}...")
    
    # 3. SRT format
    srt_content = TranscriptFormatter.to_srt(transcript_data)
    print(f"\n🎬 SRT Format (snippet):")
    print(srt_content.split('\n\n')[0])  # First cue


def example_workflow():
    """Example 6: Complete workflow."""
    print("\n" + "=" * 70)
    print("EXAMPLE 6: Complete Workflow")
    print("=" * 70)
    
    from acquirer.transcript_formatter import save_transcript_formats
    
    # Sample transcript data
    transcript_data = [
        {"text": "Hello world", "start": 0.0, "duration": 1.5},
        {"text": "This is a test", "start": 1.5, "duration": 2.0},
        {"text": "Of the formatter", "start": 3.5, "duration": 1.5},
    ]
    
    metadata = TranscriptMetadata(
        video_id="test123",
        language="en",
        is_generated=False,
        snippet_count=len(transcript_data),
        extracted_at="2026-08-07T12:34:56Z"
    )
    
    # Save in temporary directory for demo
    with tempfile.TemporaryDirectory() as tmpdir:
        print(f"\n📁 Saving transcript to: {tmpdir}")
        
        # Step 1: Save both formats automatically
        saved_files = save_transcript_formats(
            transcript_data=transcript_data,
            metadata=metadata,
            output_dir=tmpdir,
            filename_base="transcript"
        )
        
        print(f"\n✅ Saved formats:")
        for format_name, file_path in saved_files.items():
            file_size = Path(file_path).stat().st_size
            print(f"  - {format_name.upper()}: {file_path} ({file_size} bytes)")
        
        # Step 2: Generate SRT on-demand
        json_path = saved_files["json"]
        srt_path = generate_srt(json_path)
        
        print(f"\n✅ Generated on-demand:")
        print(f"  - SRT: {srt_path}")
        
        # Step 3: Show all three files
        print(f"\n📂 Final storage structure:")
        for file_path in sorted(Path(tmpdir).glob("*")):
            print(f"  {file_path.name}")


if __name__ == "__main__":
    print("\n" + "🎯 TRANSCRIPT MULTI-FORMAT STORAGE EXAMPLES" + "\n")
    
    # Run examples (note: examples 1-4 show expected behavior, not runnable without real data)
    print("\n📌 Note: Examples 1-4 show typical usage patterns.")
    print("   Example 6 demonstrates actual runnable workflow.\n")
    
    example_acquire_transcript()
    example_read_saved_transcript()
    example_read_plain_text()
    example_generate_srt()
    example_manual_format_conversion()
    
    print("\n" + "=" * 70)
    print("RUNNABLE EXAMPLE")
    print("=" * 70)
    example_workflow()
    
    print("\n" + "=" * 70)
    print("✅ All examples completed!")
    print("=" * 70)
