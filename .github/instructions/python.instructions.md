---
description: Production-grade Python standards for data engineering and ML pipelines, favoring functional programming principles alongside pragmatic OO.
applyTo: "**/*.py"
---

# Python Engineering Standards (Functional‑First)

These instructions define how Python code in this repository should be written.
They prioritize clarity, composability, testability, and correctness for
data engineering and ML pipeline systems.

---

### Style guide reference

In the absence of other clear direction, defer to the Google Python style guide for general formatting and style questions: https://google.github.io/styleguide/pyguide.html

Adopt clean code principles where functions are very small, focussed on a single task and are used as much for readability and abstraction as for reuse.  Avoid large classes with many methods, and instead prefer grouping related pure functions together in modules or classes used as namespaces.

---

## Core Philosophy

1. Prefer pure functions
   - Depend only on inputs
   - Deterministic outputs
   - No hidden side effects

2. Make effects explicit
   - I/O, state mutation, randomness, and clock access are effects
   - Isolate effects at system boundaries
   - Keep the core of the system as pure as possible

3. Immutability by default
   - Treat data as immutable values
   - Create new values instead of mutating existing ones
   - Mutations are allowed only at clearly defined boundaries

4. Pragmatic OO
   - Use classes for configuration, grouping related pure functions,
     and adapters at system boundaries
   - Avoid inheritance-heavy or anemic object models

---

## Function Design

### Pure Functions

- Prefer small, composable functions
- Functions should have explicit inputs and outputs
- Avoid global state
- Pass dependencies as parameters

---

### Side‑Effect Boundaries

- Separate pure computation from effects
- Name effectful functions clearly

---

### Package structures

Prefer to structure python projects using the `src/` layout.  All projects will have an `src/`, `tests/`, and `README.md` at the root.

Adopt a combination of ports-and-adapters with functional-core-imperative-shell for structuring code.  The exact structure may vary based on the problem domain, but the key principle is to isolate side effects and state mutation to the edges of the system, while keeping the core logic pure and functional.

For traditional applications or services, a common structure is shown below for a fake_microservice:

src/fake_microservice/application
src/fake_microservice/application/ports
src/fake_microservice/application/use_cases
src/fake_microservice/domain
src/fake_microservice/domain/services
src/fake_microservice/domain/aggregates
src/fake_microservice/adapters
src/fake_microservice/configuration
src/fake_microservice/entrypoints

Suggested structure for pipeline-style solutions:

src/fake_pipeline/
  core/
    transformations/
  ports/
  adapters/
  pipelines/              # ← use-case equivalent
    daily_orders_pipeline.py
    user_features_pipeline.py
  jobs/                   # ← execution layer
    daily_orders_job.py
    user_features_job.py
  orchestration/          # Airflow / Databricks / Prefect
    airflow_dags.py
    databricks_jobs.json


---

## Data Modeling

- Prefer immutable value objects
- Use frozen dataclasses, TypedDict, or NamedTuple

---

## Error Handling

- Prefer explicit error signaling
- Use exceptions only at boundaries

---

## Functional Constructs

- Use comprehensions and generators
- Avoid unreadable cleverness

---

## Pandas / Data Engineering Guidance

- Treat DataFrames as immutable values
- Prefer method chaining

---

## Typing and Contracts

- Type annotations required on public and boundary functions and should be used throughout the codebase for clarity and correctness for all variables, function parameters, and return types.  Use `mypy` to enforce type correctness.

---

## Testing Implications

- Pure functions should be deterministic and easy to test

---

## Performance and Pragmatism

- Optimize only with evidence
- Document any required mutation

---

## Anti‑Patterns to Avoid

- Hidden global state
- God functions
- Mixing I/O with business logic

---

## Logging
Prefer non-invasive logging that does not mutate state or affect function outputs. Loggers can be configured at the edges of the system, but core logic should not perform logging directly.
Libraries like [aspectlib](https://pypi.org/project/aspectlib/) can be used to add logging as a cross-cutting concern without polluting core logic.

---


## Return Values and Exceptions

Prefer, where possible and suitable, to use the returns library: [https://pypi.org/project/returns/](https://pypi.org/project/returns/) to signal errors and exceptional conditions in a pure functional style, rather than using exceptions. This allows for more explicit error handling and better composability of functions.  This may not always be possible or practical, especially at system boundaries where exceptions may be more appropriate, but it should be the default approach for pure functions in the core of the system and for pipeline steps where the error handling can be composed as part of the pipeline definition.

An example of using the returns library in a pure function:

```python
class ProcessingResult(NamedTuple):
    success: bool
    data: Union[JsonDict, str]


def is_success(result: Result) -> bool:
    """Check if a Result is a Success instance."""
    return isinstance(result, Success)

def _run_pipeline(initial_input: JsonDict, stages: PipelineStages) -> ProcessingResult:
    """
    Run a pipeline of stages on the initial input_html.

    Args:
        initial_input: The initial input_html to the pipeline
        stages: List of (stage_func, stage_args) tuples

    Returns:
        ProcessingResult containing success status and data
    """
    result: Result[JsonDict, str] = Success(initial_input)

    for stage_func, stage_args in stages:
        if not _is_success(result):
            return ProcessingResult(success=False, data=str(result.failure()))

        result = stage_func(result.unwrap(), *stage_args)

    if not _is_success(result):
        return ProcessingResult(success=False, data=str(result.failure()))

    return ProcessingResult(success=True, data=result.unwrap())
  ```


## Summary Rule

Write Python as deterministic data transformers and push state and I/O to the edges.
