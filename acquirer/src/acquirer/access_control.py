"""
Access control and authorization logic for source management.

Implements case-scoped access control with draft mode support.
- Draft sources: only acquiring investigator can access
- Case-associated: only assigned investigators can access
- Admin override: system admins access all
"""

from typing import Literal, Optional, Set
from dataclasses import dataclass
import logging

from .models import Source, AccessLog

logger = logging.getLogger(__name__)


# ============================================================================
# Access Control Enforcer
# ============================================================================

class AccessControlEnforcer:
    """Enforces access control rules for sources."""
    
    def __init__(self, audit_logger: "IAuditLogger"):
        """Initialize with audit logger."""
        self.audit_logger = audit_logger
    
    def can_access(
        self,
        source: Source,
        investigator_id: str,
        action: Literal["view", "download", "export"] = "view",
        is_admin: bool = False
    ) -> bool:
        """
        Check if investigator can access source.
        
        Rules:
        - Admins can access all
        - Draft sources: only acquiring investigator
        - Case-associated: only assigned investigators
        
        Args:
            source: Source to access
            investigator_id: Investigator ID
            action: Type of access
            is_admin: Whether investigator is admin
        
        Returns:
            bool: True if access allowed
        """
        if is_admin:
            logger.info(f"Admin {investigator_id} granted access to {source.source_id}")
            return True
        
        # Draft mode: only acquiring investigator can access
        if source.is_draft and source.acquired_by != investigator_id:
            logger.warning(
                f"Access denied: {investigator_id} cannot access draft source "
                f"(acquired by {source.acquired_by})"
            )
            return False
        
        # Case-associated: only assigned investigators
        if not source.is_draft and source.case_id:
            # TODO: Check if investigator is assigned to case
            # For now, grant access (stub implementation)
            logger.info(
                f"Access granted: {investigator_id} accessing source in case {source.case_id}"
            )
            return True
        
        logger.info(f"Access granted: {investigator_id} accessing {source.source_id}")
        return True
    
    def enforce_access(
        self,
        source: Source,
        investigator_id: str,
        action: Literal["view", "download", "export"] = "view",
        is_admin: bool = False,
        ip_address_hash: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> None:
        """
        Enforce access control (raise exception if denied).
        
        Args:
            source: Source to access
            investigator_id: Investigator ID
            action: Type of access
            is_admin: Whether investigator is admin
            ip_address_hash: Optional IP address hash for audit
            user_agent: Optional user agent for audit
        
        Raises:
            AccessDeniedError: Access denied
        """
        if not self.can_access(source, investigator_id, action, is_admin):
            logger.error(
                f"Access enforcement failed for investigator {investigator_id} "
                f"performing '{action}' on {source.source_id}"
            )
            raise AccessDeniedError(
                f"Access denied for {investigator_id} to {source.source_id}"
            )
        
        # Log successful access
        logger.info(
            f"Access enforcement succeeded: {investigator_id} performing '{action}' "
            f"on {source.source_id} (admin={is_admin}, case={source.case_id})"
        )
        self.audit_logger.log_access(
            source_id=source.source_id,
            investigator_id=investigator_id,
            action=action,
            case_id=source.case_id,
            ip_address_hash=ip_address_hash,
            user_agent=user_agent
        )


# ============================================================================
# IAuditLogger Interface (stub)
# ============================================================================

class IAuditLogger:
    """Interface for audit logging."""
    
    def log_access(
        self,
        source_id: str,
        investigator_id: str,
        action: Literal["view", "download", "export"],
        case_id: Optional[str] = None,
        ip_address_hash: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> AccessLog:
        """Log a source access."""
        raise NotImplementedError


# ============================================================================
# Exceptions
# ============================================================================

class AccessDeniedError(Exception):
    """Raised when access is denied."""
    pass


class CaseScopeViolationError(Exception):
    """Raised when source access violates case scoping."""
    pass
