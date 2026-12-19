import pytest

from services.activity_tracker import AgentActivityTracker
from types import SimpleNamespace

def test_record_activity():

    tracker = AgentActivityTracker()

    event = tracker.record_activity(
        tool_name="Calculator",
        status="completed",
        details="Addition performed",
    )

    assert event["tool"] == "Calculator"
    assert event["status"] == "completed"
    assert event["details"] == "Addition performed"
    assert "timestamp" in event


def test_get_multiple_events():

    tracker = AgentActivityTracker()

    tracker.record_activity("Calculator", "started")
    tracker.record_activity("Calculator", "completed")

    events = tracker.get_events()

    assert len(events) == 2


def test_clear_activity():

    tracker = AgentActivityTracker()

    tracker.record_activity("Calculator", "completed")

    tracker.clear()

    assert tracker.get_events() == []


def test_invalid_status():

    tracker = AgentActivityTracker()

    with pytest.raises(ValueError):
        tracker.record_activity(
            "Calculator",
            "unknown",
        )


def test_empty_tool_name():

    tracker = AgentActivityTracker()

    with pytest.raises(ValueError):
        tracker.record_activity(
            "",
            "completed",
        )

        from types import SimpleNamespace


def test_record_successful_tool_result():

    tracker = AgentActivityTracker()

    message = SimpleNamespace(
        type="tool",
        name="Calculator",
        status="success",
        content="Result: 25",
    )

    event = tracker.record_tool_result(message)

    assert event["tool"] == "Calculator"
    assert event["status"] == "completed"
    assert event["details"] == "Result: 25"


def test_record_failed_tool_result():

    tracker = AgentActivityTracker()

    message = SimpleNamespace(
        type="tool",
        name="Calculator",
        status="error",
        content="Division by zero",
    )

    event = tracker.record_tool_result(message)

    assert event["status"] == "failed"


def test_ignore_non_tool_message():

    tracker = AgentActivityTracker()

    message = SimpleNamespace(
        type="ai",
        content="Hello!",
    )

    result = tracker.record_tool_result(message)

    assert result is None
    assert tracker.get_events() == []