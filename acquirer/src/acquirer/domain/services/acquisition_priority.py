from __future__ import annotations

from typing import Sequence


def determine_acquisition_plan(
    available_content: Sequence[str],
    preferred_order: Sequence[str] = ("transcript", "audio", "video"),
) -> list[str]:
    """Return the available content in domain-preferred acquisition order."""

    supported = {name for name in preferred_order}
    ordered = [
        name for name in preferred_order if name in available_content and name in supported
    ]
    return ordered


def get_next_acquisition_step(
    current_step: str,
    completed_steps: Sequence[str],
    preferred_order: Sequence[str] = ("transcript", "audio", "video"),
) -> str:
    """Return the next step after the current one in the preferred cascade."""

    if current_step in preferred_order:
        current_index = preferred_order.index(current_step)
        for candidate in preferred_order[current_index + 1 :]:
            if candidate not in completed_steps:
                return candidate

        for candidate in preferred_order[:current_index]:
            if candidate not in completed_steps:
                return candidate

    for candidate in preferred_order:
        if candidate not in completed_steps:
            return candidate

    return current_step
