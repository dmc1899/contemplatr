# Access Control Interface Contract

**Purpose**: Define case-scoped access control and audit logging contracts

---

## Access Control Interface

```python
class AccessControlInterface:
    """
    Enforces case-scoped access rules for source acquisition.
    
    Rules:
    - Draft sources (case_id = NULL): Accessible only to acquiring investigator
    - Case-associated sources: Accessible only to investigators assigned to the case
    - System administrators: Access all sources (maintenance and compliance)
    """
    
    def can_access_source(
        self,
        investigator_id: str,
        source_id: str,
        action: Literal["view", "download", "export"]
    ) -> tuple[bool, Optional[str]]:
        """
        Check if investigator can perform action on source.
        
        Args:
            investigator_id: Investigator requesting access
            source_id: Source being accessed
            action: What action is requested (view/download/export)
        
        Returns:
            (allowed: bool, denial_reason: Optional[str])
            - allowed=True: Action permitted
            - allowed=False + reason: Denial reason (e.g., "source_not_found", 
              "not_assigned_to_case", "draft_owner_only")
        
        Raises:
            SourceNotFound: Source ID does not exist
            InvestigatorNotFound: Investigator ID does not exist
        """
        pass
    
    def get_accessible_sources(
        self,
        investigator_id: str,
        case_id: Optional[str] = None
    ) -> List[str]:
        """
        Return list of source IDs accessible to investigator.
        
        Args:
            investigator_id: Investigator
            case_id: Optional filter to specific case
        
        Returns:
            List of source_ids accessible to this investigator
            (includes draft sources acquired by them, case-associated sources)
        """
        pass
    
    def assign_source_to_case(
        self,
        source_id: str,
        case_id: str,
        authorized_by: str
    ) -> bool:
        """
        Move source from draft mode to case-associated.
        
        Args:
            source_id: Draft source to assign
            case_id: Case to assign to
            authorized_by: Investigator performing assignment
        
        Returns:
            success: bool
        
        Raises:
            SourceNotFound: Source ID does not exist
            SourceAlreadyAssigned: Source already has case_id
            CaseNotFound: Case ID does not exist
            UnauthorizedAction: Investigator not authorized (must be admin or source owner)
        """
        pass
    
    def validate_case_scoped_batch_operation(
        self,
        investigator_id: str,
        source_ids: List[str]
    ) -> tuple[List[str], List[tuple[str, str]]]:
        """
        Validate which sources in batch are accessible.
        
        Useful for batch exports, deletions, or other multi-source operations.
        
        Args:
            investigator_id: Investigator
            source_ids: Sources to validate
        
        Returns:
            (accessible_ids: List[str], denied_ids: List[(source_id, reason)])
        """
        pass


# Example Usage

def export_sources_manifest(
    investigator_id: str,
    source_ids: List[str],
    case_id: Optional[str] = None
) -> AcquisitionManifest:
    """
    Export manifest of sources for investigator.
    
    Only includes sources accessible to investigator.
    Enforces case-scoped access control.
    """
    access_control = get_access_control_service()
    audit = get_audit_service()
    
    # Validate access
    accessible, denied = access_control.validate_case_scoped_batch_operation(
        investigator_id, source_ids
    )
    
    # Create manifest only with accessible sources
    manifest = create_manifest(accessible, case_id)
    
    # Log export action for each source
    for source_id in accessible:
        audit.log_access(
            source_id=source_id,
            investigator_id=investigator_id,
            action="export",
            case_id=case_id
        )
    
    return manifest
```

---

## Audit Logging Interface

```python
class AuditInterface:
    """
    Records all access to sources for chain-of-custody compliance.
    
    Logs are append-only; no deletion or modification allowed.
    """
    
    def log_access(
        self,
        source_id: str,
        investigator_id: str,
        action: Literal["view", "download", "export"],
        case_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        additional_context: Optional[dict] = None
    ) -> AccessLog:
        """
        Record an access event.
        
        Args:
            source_id: Source being accessed
            investigator_id: Investigator accessing
            action: What was done (view/download/export)
            case_id: Case context (if any)
            ip_address: Requester IP (will be hashed for privacy)
            user_agent: Request user agent
            additional_context: Extension fields
        
        Returns:
            AccessLog record created
        
        Raises:
            SourceNotFound: Source ID does not exist
        """
        pass
    
    def get_access_history(
        self,
        source_id: str,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[AccessLog]:
        """
        Retrieve all access records for a source.
        
        Useful for chain-of-custody verification and audits.
        """
        pass
    
    def get_investigator_access_history(
        self,
        investigator_id: str,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[AccessLog]:
        """
        Retrieve all access records by an investigator.
        
        Useful for user activity audits.
        """
        pass
    
    def get_case_access_history(
        self,
        case_id: str,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[AccessLog]:
        """
        Retrieve all access records for sources in a case.
        
        Useful for case-specific audits and discovery.
        """
        pass


# Audit Log Example Entry

audit_log_example = {
    "access_id": "550e8400-e29b-41d4-a716-446655440000",
    "source_id": "660e8400-e29b-41d4-a716-446655440000",
    "investigator_id": "detective_jane_doe",
    "access_action": "download",
    "timestamp": "2026-08-07T14:30:00Z",
    "case_id": "case_2026_001",
    "ip_address_hash": "sha256:abcd1234...",  # Anonymized
    "user_agent": "Mozilla/5.0...",
    "additional_context": {
        "export_manifest_id": "mft_2026_001",
        "batch_size": 10
    }
}
```

---

## Access Control Rules (Formal Specification)

### Rule 1: Draft Source Access

```
canAccess(investigator, source) :-
    source.case_id == NULL,
    source.acquired_by == investigator
    → ALLOW
```

### Rule 2: Case-Associated Source Access

```
canAccess(investigator, source) :-
    source.case_id != NULL,
    CASE.investigator_assignment(source.case_id, investigator),
    → ALLOW
```

### Rule 3: Admin Override

```
canAccess(investigator, source) :-
    isAdmin(investigator)
    → ALLOW
```

### Rule 4: Deny All Others

```
canAccess(investigator, source) :-
    NOT RULE_1 AND NOT RULE_2 AND NOT RULE_3
    → DENY ("not_assigned_to_case")
```

---

## Audit Trail Requirements

**All access must log**:
1. **view**: Metadata viewed (catalogue search, details)
2. **download**: Content downloaded (file transfer)
3. **export**: Included in manifest export (batch operation)

**Immutability**: Audit logs are append-only. No modification, deletion, or backfilling allowed.

**Query Requirements**: 
- By source_id: "Show all access to this source"
- By investigator_id: "Show all access by this investigator"
- By case_id: "Show all access within this case"
- By timestamp range: "Show all access during this period"
- By action: "Show all downloads of this source"

---

## External Dependencies

- **Case Management System**: Provides `CASE.investigator_assignment(case_id, investigator)`
- **Identity System**: Validates `investigator_id` exists and resolves admin status

These contracts assume integration with external systems per Constitution principle VI (Ports & Adapters).
