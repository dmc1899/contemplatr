"""
Unit tests for pagination infrastructure.
"""

import pytest
from uuid import uuid4

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'src'))

from acquirer.pagination import (
    PaginationConfig,
    PageResult,
    PaginationSequenceResult,
    PaginationManager,
    PaginationRuleValidator,
    PaginationStorageManager,
)


class TestPaginationConfig:
    """Test pagination configuration."""
    
    def test_create_config(self):
        """Test creating pagination config."""
        config = PaginationConfig(
            url_pattern="https://example.com?page={page}",
            start_page=1,
            end_page=10
        )
        
        assert config.url_pattern == "https://example.com?page={page}"
        assert config.start_page == 1
        assert config.end_page == 10
        assert config.delay_between_pages_seconds == 1.0
    
    def test_config_with_stop_condition(self):
        """Test config with stop condition."""
        config = PaginationConfig(
            url_pattern="https://example.com?page={page}",
            stop_condition="page_not_found",
            stop_condition_value="404"
        )
        
        assert config.stop_condition == "page_not_found"
        assert config.stop_condition_value == "404"


class TestPageResult:
    """Test page acquisition result."""
    
    def test_create_page_result(self):
        """Test creating page result."""
        result = PageResult(
            page_number=1,
            url="https://example.com?page=1",
            status="acquired",
            file_path="/tmp/page_1.html",
            file_size=5000
        )
        
        assert result.page_number == 1
        assert result.status == "acquired"
        assert result.file_size == 5000
    
    def test_page_result_with_resources(self):
        """Test page result with embedded resources."""
        result = PageResult(
            page_number=1,
            url="https://example.com?page=1",
            status="acquired"
        )
        
        result.embedded_resources = [
            {"type": "image", "url": "https://example.com/img1.jpg"},
            {"type": "link", "url": "https://example.com/page/2"},
        ]
        
        assert len(result.embedded_resources) == 2


class TestPaginationManager:
    """Test pagination sequence manager."""
    
    def test_build_page_url(self):
        """Test building page URLs."""
        manager = PaginationManager()
        
        url = manager.build_page_url("https://example.com?p={page}", 5)
        assert url == "https://example.com?p=5"
        
        # Alternative format
        url2 = manager.build_page_url("https://example.com?page={page}", 10)
        assert url2 == "https://example.com?page=10"
    
    def test_create_sequence(self):
        """Test creating pagination sequence."""
        manager = PaginationManager()
        
        config = PaginationConfig(url_pattern="https://example.com?page={page}")
        source_id = uuid4()
        
        sequence = manager.create_sequence(source_id, config)
        
        assert sequence.source_id == source_id
        assert sequence.total_pages_attempted == 0
        assert sequence.started_at is not None
    
    def test_record_page_result(self):
        """Test recording page results."""
        manager = PaginationManager()
        
        config = PaginationConfig(url_pattern="https://example.com?page={page}")
        source_id = uuid4()
        sequence = manager.create_sequence(source_id, config)
        
        page_result = PageResult(
            page_number=1,
            url="https://example.com?page=1",
            status="acquired",
            file_size=5000
        )
        
        manager.record_page_result(sequence.sequence_id, page_result)
        
        assert sequence.total_pages_attempted == 1
        assert sequence.total_pages_acquired == 1
        assert sequence.total_bytes == 5000
    
    def test_finalize_sequence(self):
        """Test finalizing sequence."""
        manager = PaginationManager()
        
        config = PaginationConfig(url_pattern="https://example.com?page={page}")
        source_id = uuid4()
        sequence = manager.create_sequence(source_id, config)
        
        # Add some results
        for i in range(3):
            result = PageResult(
                page_number=i + 1,
                url=f"https://example.com?page={i + 1}",
                status="acquired"
            )
            manager.record_page_result(sequence.sequence_id, result)
        
        # Finalize
        finalized = manager.finalize_sequence(
            sequence.sequence_id,
            stop_reason="max_pages_reached"
        )
        
        assert finalized is not None
        assert finalized.completed_at is not None
        assert finalized.stop_reason == "max_pages_reached"
        assert finalized.sequence_status == "completed"


class TestPaginationRuleValidator:
    """Test pagination configuration validation."""
    
    def test_validate_url_pattern(self):
        """Test URL pattern validation."""
        # Valid
        valid, error = PaginationRuleValidator.validate_url_pattern(
            "https://example.com?page={page}"
        )
        assert valid is True
        assert error == ""
        
        # Invalid - no placeholder
        valid, error = PaginationRuleValidator.validate_url_pattern(
            "https://example.com"
        )
        assert valid is False
        assert "placeholder" in error.lower()
        
        # Invalid - empty
        valid, error = PaginationRuleValidator.validate_url_pattern("")
        assert valid is False
    
    def test_validate_pagination_config(self):
        """Test full config validation."""
        # Valid config
        config = PaginationConfig(
            url_pattern="https://example.com?page={page}",
            start_page=1,
            max_pages=10
        )
        valid, errors = PaginationRuleValidator.validate_pagination_config(config)
        assert valid is True
        assert len(errors) == 0
        
        # Invalid - bad page range
        config2 = PaginationConfig(
            url_pattern="https://example.com?page={page}",
            start_page=10,
            end_page=5
        )
        valid, errors = PaginationRuleValidator.validate_pagination_config(config2)
        assert valid is False
        assert len(errors) > 0
        
        # Invalid - bad stop condition
        config3 = PaginationConfig(
            url_pattern="https://example.com?page={page}",
            stop_condition="invalid_condition"
        )
        valid, errors = PaginationRuleValidator.validate_pagination_config(config3)
        assert valid is False


class TestPaginationStorageManager:
    """Test storage path management."""
    
    def test_build_page_storage_path(self):
        """Test building page storage paths."""
        seq_id = uuid4()
        path = PaginationStorageManager.build_page_storage_path(
            "/data/sequences",
            seq_id,
            5
        )
        
        assert str(seq_id) in path
        assert "page_0005" in path
        assert "content.html" in path
    
    def test_build_manifest_path(self):
        """Test building manifest paths."""
        seq_id = uuid4()
        path = PaginationStorageManager.build_sequence_manifest_path(
            "/data/sequences",
            seq_id
        )
        
        assert str(seq_id) in path
        assert "manifest.json" in path


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
