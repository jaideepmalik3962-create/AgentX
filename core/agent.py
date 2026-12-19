from langchain.agents import create_agent

from tools.agent_tools import get_agent_tools
from services.llm_service import create_gemini_model
from services.activity_tracker import AgentActivityTracker


SYSTEM_PROMPT = """
You are AgentX, an intelligent student workflow assistant.

Your responsibilities:
1. Help students understand academic concepts.
2. Perform mathematical calculations using the calculator tool.
3. Search uploaded documents when relevant.
4. Explain answers clearly and simply.

Rules:
- Use calculate_expression for calculations.
- Use search_uploaded_documents for questions about uploaded files.
- Never claim to search a document unless the tool was called.
- Never invent document contents or page references.
- If no relevant document information is found, say so.
- Be professional, clear, and admit uncertainty.
"""


def create_agent_engine(model, document_engine):
    """
    Create an AgentX agent with its available tools.
    """

    tools = get_agent_tools(document_engine)

    agent = create_agent(
        model=model,
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
    )

    return agent


def create_configured_agent(document_engine, model_name):
    """
    Create an AgentX agent using the configured Gemini model.
    """

    model = create_gemini_model(model_name)

    return create_agent_engine(
        model=model,
        document_engine=document_engine,
    )


def run_agent(agent, conversation, activity_tracker=None):
    """
    Execute the agent and record its tool activities.
    """

    if activity_tracker is None:
        activity_tracker = AgentActivityTracker()

    result = agent.invoke(
        {
            "messages": conversation
        }
    )

    for message in result.get("messages", []):

        activity_tracker.record_tool_result(message)

    return result, activity_tracker.get_events()