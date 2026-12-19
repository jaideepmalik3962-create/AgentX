from types import SimpleNamespace

from core import agent as agent_module
from services.activity_tracker import AgentActivityTracker


def test_configured_agent_uses_llm_service(monkeypatch):

    fake_model = object()
    fake_agent = object()
    fake_document_engine = object()

    def fake_create_model(model_name):
        assert model_name == "test-model"
        return fake_model

    def fake_create_agent_engine(model, document_engine):
        assert model is fake_model
        assert document_engine is fake_document_engine
        return fake_agent

    monkeypatch.setattr(
        agent_module,
        "create_gemini_model",
        fake_create_model,
    )

    monkeypatch.setattr(
        agent_module,
        "create_agent_engine",
        fake_create_agent_engine,
    )

    result = agent_module.create_configured_agent(
        document_engine=fake_document_engine,
        model_name="test-model",
    )

    assert result is fake_agent


def test_run_agent_records_tool_activity():

    class FakeAgent:

        def invoke(self, input_data):
            return {
                "messages": [
                    SimpleNamespace(
                        type="tool",
                        name="Calculator",
                        status="success",
                        content="Result: 25",
                    )
                ]
            }

    agent = FakeAgent()

    result, activities = agent_module.run_agent(
        agent=agent,
        conversation=[
            {"role": "user", "content": "Calculate 5 * 5"}
        ],
    )

    assert len(result["messages"]) == 1
    assert len(activities) == 1
    assert activities[0]["tool"] == "Calculator"
    assert activities[0]["status"] == "completed"


def test_run_agent_uses_provided_tracker():

    class FakeAgent:

        def invoke(self, input_data):
            return {
                "messages": [
                    SimpleNamespace(
                        type="tool",
                        name="Calculator",
                        status="success",
                        content="Result: 10",
                    )
                ]
            }

    tracker = AgentActivityTracker()

    result, activities = agent_module.run_agent(
        agent=FakeAgent(),
        conversation=[],
        activity_tracker=tracker,
    )

    assert len(tracker.get_events()) == 1
    assert activities == tracker.get_events()


def test_run_agent_handles_no_tool_activity():

    class FakeAgent:

        def invoke(self, input_data):
            return {
                "messages": [
                    SimpleNamespace(
                        type="ai",
                        content="Hello! How can I help?",
                    )
                ]
            }

    result, activities = agent_module.run_agent(
        agent=FakeAgent(),
        conversation=[],
    )

    assert result["messages"][0].content.startswith("Hello")
    assert activities == []