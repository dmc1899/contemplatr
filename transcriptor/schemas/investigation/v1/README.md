# Investigation Contracts v1

This folder defines a three-layer contract model with explicit boundaries.

## Contracts

- `core/`: Domain model entities.
- `core/index.schema.json`: Core context aggregator.
- `trace/`: Evidence trace entities.
- `trace/index.schema.json`: Trace context aggregator.
- `ops/`: Operations entities.
- `ops/index.schema.json`: Ops context aggregator.
- `bundle.schema.json`: Root aggregator composing core + trace + ops.
- `common.schema.json`: Shared primitive types and reusable definitions.

## Mental Model

- Core answers: what the investigation currently believes.
- Trace answers: where each claim came from in source evidence.
- Ops answers: how your system produced intermediate outputs.

## Core Contract

- `case` collection item: case metadata and lifecycle.
- `proceeding` collection item (`proceedings`): collaborative organizing event (commission, committee, conference, meeting, hearing, etc.).
- `person` collection item (`people`): witness, suspect, victim, expert, or investigator.
- `source` collection item (`sources`): external evidence object (video, audio, document, image, webpage, social post) with a remote URI and an optional local URI for any copied/downloaded artifact.
- `claim` collection item (`claims`): human-meaningful assertion tied to speaker identity and optional proceeding context (for example deposition or subpoena testimony).
- `fact` collection item (`facts`): curated finding derived from claims.

```plantuml
@startuml
hide empty members
skinparam classAttributeIconSize 0

class Case {
   +case_id: id
   +title: string
   +status: enum
}

class Proceeding {
   +proceeding_id: id
   +kind: enum
   +name: string
}

class Person {
   +person_id: id
   +display_name: string
   +person_type: enum
}

class Source {
   +source_id: id
   +kind: enum
   +remote_uri: uri
   +local_uri: uri?
   +proceeding_id: id?
   +proceeding_relation_type: enum?
}

class Claim {
   +claim_id: id
   +claim_text: string
   +claim_type: enum
   +verification_state: enum
}

class Fact {
   +fact_id: id
   +statement: string
   +status: enum
}

Case "1" *-- "0..*" Proceeding : contains
Case "1" *-- "0..*" Person : contains
Case "1" *-- "0..*" Source : contains
Case "1" *-- "0..*" Claim : contains
Case "1" *-- "0..*" Fact : contains

Proceeding "0..*" -- "0..*" Person : participant
Proceeding "0..1" -- "0..*" Claim : contextualizes
Proceeding "1" <-- "0..*" Source : source_of_record

Person "1" <-- "0..*" Claim : asserted_by
Source "1..*" <-- "0..*" Claim : grounded_in

Claim "1..*" --> "0..*" Fact : supports

note right of Claim
   A claim may include optional proceeding_context
   (proceeding_id, elicitation_mode, session_label, is_sworn).
end note

note right of Source
   A source has a remote_uri and may also include
   a local_uri for a locally copied/downloaded artifact.
   It may link to at most one proceeding via
   proceeding_id + proceeding_relation_type.
end note

note right of Fact
   Fact.derived_from_claim_ids MUST reference
   one or more Claim IDs.
end note
@enduml
```

### Core Relationship Semantics

- `Case contains Proceeding`: a case may include zero or more proceedings.
- `Case contains Person`: a case may include zero or more people.
- `Case contains Source`: a case may include zero or more external evidence sources.
- `Case contains Claim`: a case may include zero or more captured claims.
- `Case contains Fact`: a case may include zero or more curated findings.
- `Proceeding participant Person`: proceedings and people are many-to-many.
- `Proceeding source_of_record Source`: a proceeding may be linked to many sources; each source links to at most one proceeding.
- `Source remote/local`: each source has a remote URI and may optionally record a local URI for a copied/downloaded artifact.
- `Proceeding contextualizes Claim`: a claim may reference zero or one proceeding context; a proceeding may contextualize many claims.
- `Claim asserted_by Person`: each claim has exactly one speaker person; a person may assert many claims.
- `Claim grounded_in Source`: each claim is grounded in one or more sources (enforced by trace links at integration level).
- `Fact supports/derived_from Claim`: each fact is derived from one or more claims; each claim may support many facts.

## Trace Contract

- `source_segments`: concrete source regions (timestamp/page/char-range/bbox).
- `claim_evidence_links`: explicit links from claim -> source segment with relation type and support strength.

## Operations Contract

- `artifacts`: generated files/data products (transcript, OCR text, diarized transcript, claim export).
- `process_runs`: execution metadata for each stage (tool, model, inputs, outputs, status, timing).

## Validation

Use `bundle.schema.json` as the entry-point schema.

In YAML data files, add:

```yaml
# yaml-language-server: $schema=./schemas/investigation/v1/bundle.schema.json
```

## Scenario Mapping

1. YouTube video -> audio -> transcript -> diarization -> claims
   Core: one `source` (video), resulting `claims`, and derived `facts`.
   Trace: source segments and claim-evidence links.
   Ops: runs for download/asr/diarization/claim extraction and generated artifacts.

2. YouTube transcript download -> diarization -> claims
   Core: one `source` (webpage or social post containing transcript) plus claims/facts.
   Trace: transcript segments linked to claims.
   Ops: transcript download + diarization + claim extraction runs.

3. PDF series -> OCR -> diarization -> claims
   Core: one `source` per PDF document.
   Trace: page/char-range segments linked to claims.
   Ops: OCR/diarization/extraction runs and OCR-text artifacts.
