import logging

from acquirer.logging import BoundaryLoggingAspect


def test_boundary_logging_aspect_logs_function_calls(caplog) -> None:
    class Example:
        @BoundaryLoggingAspect
        def run(self, value: int) -> int:
            return value + 1

    with caplog.at_level(logging.INFO):
        result = Example().run(2)

    assert result == 3
    assert "Entering Example.run" in caplog.text
    assert "Exiting Example.run" in caplog.text
