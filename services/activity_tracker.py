from datetime import datetime, timezone


class AgentActivityTracker:
    """
    Records and manages AgentX activity events.
    """

    VALID_STATUSES = {
        "started",
        "completed",
        "failed",
    }

    def __init__(self):
        self.events = []

    def record_activity(
        self,
        tool_name: str,
        status: str,
        details: str = "",
    ):
        """
        Record an activity performed by AgentX.
        """

        if not tool_name.strip():
            raise ValueError("Tool name cannot be empty.")

        if status not in self.VALID_STATUSES:
            raise ValueError("Invalid activity status.")

        event = {
            "tool": tool_name,
            "status": status,
            "details": details,
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(timespec="seconds"),
        }

        self.events.append(event)

        return event

    def record_tool_result(self, message):
        """
        Record a tool execution result from an agent message.
        """

        if getattr(message, "type", None) != "tool":
            return None

        tool_name = getattr(message, "name", None)

        if not tool_name:
            return None

        status = getattr(message, "status", "success")

        activity_status = (
            "failed" if status == "error" else "completed"
        )

        content = getattr(message, "content", "")

        if isinstance(content, str):
            details = content[:200]
        else:
            details = "Tool execution returned a result."

        return self.record_activity(
            tool_name=tool_name,
            status=activity_status,
            details=details,
        )

    def get_events(self):
        """
        Return all recorded activity events.
        """

        return list(self.events)

    def clear(self):
        """
        Clear the activity history.
        """

        self.events.clear()