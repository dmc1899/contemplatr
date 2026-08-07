# Contemplatr Constitution

## Functional and Deterministic Design

### I. Functional Core, Imperative Shell

Encapsulate business rules, transformations, and decision-making in a pure, deterministic functional core, while keeping orchestration, I/O, infrastructure calls, and other side effects in a thin imperative shell.

### II. Composability Over Complexity

Build systems from small, focused, composable units that can be combined into higher-level behaviours. Prefer simple functions, clear interfaces, and higher-order composition over tightly coupled or monolithic implementations.

### III. Immutability by Default

Treat data and state as immutable wherever practical. Prefer creating new values through transformations rather than mutating existing state, improving predictability, reasoning, testing, and auditability.

### IV. Isolated Side Effects

Keep side effects such as database access, network calls, file I/O, messaging, logging, and external service interactions explicit and separated from core logic, so the system remains easier to test, reason about, and change.

### V. Progressive Abstraction

Write code as small, obvious functions composed into increasingly higher-level behaviours. Keep each function operating at a consistent level of abstraction, making intent clear and implementation details appropriately hidden.

## Domain-Centric Architecture

### VI. Ports and Adapters Architecture

Structure systems around domain-owned ports and infrastructure-specific adapters, ensuring that core business logic is independent of frameworks, databases, cloud services, user interfaces, and external systems.

### VII. Domain Logic Independence

Implement core domain capabilities as reusable libraries that are independent of any single runtime. The same domain functionality should be usable from Lambda functions, CLI tools, ECS services, web APIs, batch jobs, or other execution environments.

### VIII. Separation of Logic and Infrastructure

Maintain a clear boundary between business logic and infrastructure concerns. Infrastructure should support, host, and connect the domain model, but should not dictate the shape of the domain logic.

### IX. Technology-Agnostic Domain Design

Model business capabilities, rules, and workflows independently of implementation technology, allowing the architecture to remain stable even as platforms, frameworks, services, and deployment models evolve.

## Quality Engineering

### X. Testability as a First-Class Concern

Design interfaces, modules, and boundaries so that meaningful tests are easy to write and maintain. Tests should be essential, critical, and confidence-building, avoiding unnecessary duplication, brittleness, or maintenance burden.

### XI. Architectural Fitness Functions

Define measurable checks that quantify important non-functional characteristics such as performance, scalability, resilience, security, maintainability, operability, and cost. Use these measurements to continuously assess whether the architecture remains fit for purpose.

### XII. Explicit Architectural Boundaries

Establish clear boundaries between domains, components, services, adapters, data stores, deployment units, and responsibilities. Use these boundaries to reduce coupling, increase replaceability, and make system behaviour easier to understand.

## Governance and Traceability

### XIII. Version Everything

Manage and record versions of all important system artefacts, including code, configuration, schemas, data, APIs, contracts, prompts, models, infrastructure definitions, and documentation, so that changes can be understood, reproduced, audited, and rolled back where necessary.

### XIV. Additive Data Management

Manage and persist data in an additive, non-destructive way wherever practical. Preserve historical state and change history to support lineage, auditability, replay, recovery, temporal analysis, and regulatory transparency.

### XV. Observability and Traceability

Design systems so that decisions, transformations, events, state changes, errors, and operational behaviour can be observed, traced, explained, and correlated across the full lifecycle of a request, process, or data flow.

## AI-Aware Systems Design

### XVI. Deterministic and Probabilistic Separation

Clearly separate deterministic system components from probabilistic AI-driven components. Treat AI outputs as uncertain, measurable, and governable, with explicit boundaries, validation, monitoring, and fallback behaviour.

## Operational Excellence

### XVII. Cost Awareness by Design

Treat service cost, infrastructure consumption, and operational run-rate as first-class architectural concerns. Design applications to capture, attribute, store, and analyse cost-related data from the outset, enabling informed engineering and business decisions.

### XVIII. FinOps-Driven Architecture

Design systems with explicit visibility of resource consumption, usage patterns, and cost drivers. Enable continuous optimisation by linking technical design decisions to measurable operational and financial impact.

### XIX. Clear and Purpose-Driven Documentation

Produce documentation that is precise, accurate, meaningful, and maintainable. Structure documentation according to user needs, using approaches such as Diátaxis to distinguish tutorials, how-to guides, explanations, and reference material. Strive where possible for living documentation and self-documentation techniques.

## Technology Stack

**Language & Runtime**: Python 3.11+  
**Package Management**: uv  
**Library Distribution**: Wheel files  
**Application Deployment**: Docker containers  
**Frontend**: React (where applicable)

These technology choices enable consistency, reproducibility, and maintainability across services and libraries.

## Governance

This constitution supersedes all other technical practices and guides. Adherence to these principles is non-negotiable and must be verified in all architectural decisions and code reviews.

**Amendment Process**:
- All architectural changes require an Architecture Decision Record (ADR).
- Constitution amendments require documented rationale and stakeholder review.
- Constitution is reviewed and reconsidered after every new major version of Contemplatr.

**Compliance Verification**:
- PR reviews MUST verify compliance with core principles across all thematic areas.
- Deviations require explicit documentation and approval.
- Technology stack decisions must align with the documented choices.

**Version**: 2.0.0 | **Ratified**: 2026-08-07 | **Last Amended**: 2026-08-07
