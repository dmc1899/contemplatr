Functional and Deterministic Design

Functional Core, Imperative Shell
Composability Over Complexity
Immutability by Default
Isolated Side Effects
Progressive Abstraction

Domain-Centric Architecture

Ports and Adapters Architecture
Domain Logic Independence
Separation of Logic and Infrastructure
Technology-Agnostic Domain Design

Quality Engineering

Testability as a First-Class Concern
Architectural Fitness Functions
Explicit Architectural Boundaries

Governance and Traceability

Version Everything
Additive Data Management
Observability and Traceability

AI-Aware Systems Design

Deterministic and Probabilistic Separation

Operational Excellence

Cost Awareness by Design
Clear and Purpose-Driven Documentation


Functional and Deterministic Design

Functional Core, Imperative Shell: Description: Encapsulate business rules, transformations, and decision-making in a pure, deterministic functional core, while keeping orchestration, I/O, infrastructure calls, and other side effects in a thin imperative shell.

Composability Over Complexity: Description: Build systems from small, focused, composable units that can be combined into higher-level behaviours. Prefer simple functions, clear interfaces, and higher-order composition over tightly coupled or monolithic implementations.

Immutability by Default: Description: Treat data and state as immutable wherever practical. Prefer creating new values through transformations rather than mutating existing state, improving predictability, reasoning, testing, and auditability.

Isolated Side Effects: Description: Keep side effects such as database access, network calls, file I/O, messaging, logging, and external service interactions explicit and separated from core logic, so the system remains easier to test, reason about, and change.

Progressive Abstraction: Description: Write code as small, obvious functions composed into increasingly higher-level behaviours. Keep each function operating at a consistent level of abstraction, making intent clear and implementation details appropriately hidden.

Domain-Centric Architecture

Ports and Adapters Architecture: Description: Structure systems around domain-owned ports and infrastructure-specific adapters, ensuring that core business logic is independent of frameworks, databases, cloud services, user interfaces, and external systems.

Domain Logic Independence: Description: Implement core domain capabilities as reusable libraries that are independent of any single runtime. The same domain functionality should be usable from Lambda functions, CLI tools, ECS services, web APIs, batch jobs, or other execution environments.

Separation of Logic and Infrastructure: Description: Maintain a clear boundary between business logic and infrastructure concerns. Infrastructure should support, host, and connect the domain model, but should not dictate the shape of the domain logic.

Technology-Agnostic Domain Design: Description: Model business capabilities, rules, and workflows independently of implementation technology, allowing the architecture to remain stable even as platforms, frameworks, services, and deployment models evolve.

Quality Engineering

Testability as a First-Class Concern: Description: Design interfaces, modules, and boundaries so that meaningful tests are easy to write and maintain. Tests should be essential, critical, and confidence-building, avoiding unnecessary duplication, brittleness, or maintenance burden.

Architectural Fitness Functions: Description: Define measurable checks that quantify important non-functional characteristics such as performance, scalability, resilience, security, maintainability, operability, and cost. Use these measurements to continuously assess whether the architecture remains fit for purpose.

Explicit Architectural Boundaries: Description: Establish clear boundaries between domains, components, services, adapters, data stores, deployment units, and responsibilities. Use these boundaries to reduce coupling, increase replaceability, and make system behaviour easier to understand.

Governance and Traceability

Version Everything: Description: Manage and record versions of all important system artefacts, including code, configuration, schemas, data, APIs, contracts, prompts, models, infrastructure definitions, and documentation, so that changes can be understood, reproduced, audited, and rolled back where necessary.

Additive Data Management: Description: Manage and persist data in an additive, non-destructive way wherever practical. Preserve historical state and change history to support lineage, auditability, replay, recovery, temporal analysis, and regulatory transparency.

Observability and Traceability: Description: Design systems so that decisions, transformations, events, state changes, errors, and operational behaviour can be observed, traced, explained, and correlated across the full lifecycle of a request, process, or data flow.

AI-Aware Systems Design

Deterministic and Probabilistic Separation: Description: Clearly separate deterministic system components from probabilistic AI-driven components. Treat AI outputs as uncertain, measurable, and governable, with explicit boundaries, validation, monitoring, and fallback behaviour.

Operational Excellence

Cost Awareness by Design: Description: Treat service cost, infrastructure consumption, and operational run-rate as first-class architectural concerns. Design applications to capture, attribute, store, and analyse cost-related data from the outset, enabling informed engineering and business decisions.

FinOps-Driven Architecture: Description: Design systems with explicit visibility of resource consumption, usage patterns, and cost drivers. Enable continuous optimisation by linking technical design decisions to measurable operational and financial impact.

Clear and Purpose-Driven Documentation: Description: Produce documentation that is precise, accurate, meaningful, and maintainable. Structure documentation according to user needs, using approaches such as Diátaxis to distinguish tutorials, how-to guides, explanations, and reference material.



Technology Stack