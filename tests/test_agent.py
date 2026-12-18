from core import agent as agent_module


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