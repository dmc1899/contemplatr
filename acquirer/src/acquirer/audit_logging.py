"""
Audit logging for chain-of-custody tracking.

Immutable audit trail of all source access for investigative transparency
and legal compliance.
"""

from typing import Dict, List, Optional
from datetime import datetime
from uuid import UUID
import logging
import json

from .models import AccessLog

logger = logging.getLogger(__name__)


# ============================================================================
# Audit Logger
# ============================================================================

class AuditLogger:
    """Immutable audit logging for source access."""
    
    def __init__(self, repository: "IAuditLogRepository"):
        """Initialize with audit log repository."""
        self.repository = repository
    
    def log_access(
        self,
        source_id: UUID,
        investigator_id: str,
        action: str,
        case_id: Optional[str] = None,
        ip_address_hash: Optional[str] = None,
        user_agent: Optional[str] = None,
        additional_context: Optional[Dict] = None
    ) -> AccessLog:
        """
        Log a source access (immutable).
        
        Args:
            source_id: Source that was accessed
            investigator_id: Investigator performing access
            action: Type of access (view, download, export)
            case_id: Associated case (if any)
            ip_address_hash: SHA-256 hashed IP address
            user_agent: User agent string
            additional_context: Custom context data
        
        Returns:
            AccessLog: Created log entry
        """
        log_entry = AccessLog(
            source_id=source_id,
            investigator_id=investigator_id,
            access_action=action,
            case_id=case_id,
            ip_address_hash=ip_address_hash,
            user_agent=user_agent,
            additional_context=additional_context or {}
        )
        
        self.repository.create(log_entry)
        
        logger.info(
            f"Access logged: investigator={investigator_id}, action='{action}', "
            f"source={source_id}, case={case_id}"
        )
        
        return log_entry
    
    def query_source_access_history(
        self,
        source_id: UUID,
        limit: Optional[int] = None
    ) -> List[AccessLog]:
        """
        Get access history for a source.
        
        Args:
            source_id: Source to query
            limit: Maximum results
        
        Returns:
            List of AccessLog entries
        """
        logger.info(f"Querying access history for source {source_id} (limit={limit})")
        results = self.repository.find_by_source(source_id, limit)
        logger.debug(f"Found {len(results)} access log entries for source {source_id}")
        return results
    
    def query_investigator_access_history(
        self,
        investigator_id: str,
        limit: Optional[int] = None
    ) -> List[AccessLog]:
        """
        Get access history for an investigator.
        
        Args:
            investigator_id: Investigator to query
            limit: Maximum results
        
        Returns:
            List of AccessLog entries
        """
        logger.info(f"Querying access history for investigator {investigator_id} (limit={limit})")
        results = self.repository.find_by_investigator(investigator_id, limit)
        logger.debug(f"Found {len(results)} access log entries for investigator {investigator_id}")
        return results
    
    def query_case_access_history(
        self,
        case_id: str,
        limit: Optional[int] = None
    ) -> List[AccessLog]:
        """
        Get access history for a case.
        
        Args:
            case_id: Case to query
            limit: Maximum results
        
        Returns:
            List of AccessLog entries
        """
        logger.info(f"Querying access history for case {case_id} (limit={limit})")
        results = self.repository.find_by_case(case_id, limit)
        logger.debug(f"Found {len(results)} access log entries for case {case_id}")
        return results


# ============================================================================
# IAuditLogRepository Interface (stub)
# ============================================================================

class IAuditLogRepository:
    """Interface for audit log storage."""
    
    def create(self, log_entry: AccessLog) -> AccessLog:
        """Create and persist log entry."""
        raise NotImplementedError
    
    def find_by_source(
        self,
        source_id: UUID,
        limit: Optional[int] = None
    ) -> List[AccessLog]:
        """Find logs by source."""
        raise NotImplementedError
    
    def find_by_investigator(
        self,
        investigator_id: str,
        limit: Optional[int] = None
    ) -> List[AccessLog]:
        """Find logs by investigator."""
        raise NotImplementedError
    
    def find_by_case(
        self,
        case_id: str,
        limit: Optional[int] = None
    ) -> List[AccessLog]:
        """Find logs by case."""
        raise NotImplementedError


# ============================================================================
# Audit Log Formatter (for human-readable output)
# ============================================================================

class AuditLogFormatter:
    """Formats audit logs for display."""
    
    @staticmethod
    def format_log_entry(log: AccessLog) -> str:
        """Format single log entry."""
        return (
            f"[{log.timestamp.isoformat()}] "
            f"{log.investigator_id} performed '{log.access_action}' "
            f"on source {log.source_id}"
        )
    
    @staticmethod
    def format_log_entries_csv(logs: List[AccessLog]) -> str:
        """Format multiple log entries as CSV."""
        lines = ["timestamp,investigator_id,action,source_id,case_id,ip_hash"]
        for log in logs:
            lines.append(
                f"{log.timestamp.isoformat()},{log.investigator_id},"
                f"{log.access_action},{log.source_id},{log.case_id},"
                f"{log.ip_address_hash or ''}"
            )
        return "\n".join(lines)
    
    @staticmethod
    def format_log_entries_json(logs: List[AccessLog]) -> str:
        """Format multiple log entries as JSON."""
        data = [
            {
                "access_id": str(log.access_id),
                "timestamp": log.timestamp.isoformat(),
                "investigator_id": log.investigator_id,
                "action": log.access_action,
                "source_id": str(log.source_id),
                "case_id": log.case_id,
                "ip_hash": log.ip_address_hash,
            }
            for log in logs
        ]
        return json.dumps(data, indent=2)
