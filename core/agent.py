"""
AgentX - Agent Engine

Creates the tool-using AI agent.
"""

from langchain.agents import create_agent

from tools.agent_tools import get_agent_tools


SYSTEM_PROMPT = """
You are AgentX, an intelligent student workflow assistant.

Your responsibilities:

1. Help students understand academic concepts.
2. Perform mathematical calculations accurately.
3. Search uploaded documents when relevant.
4. Explain answers in clear and simple language.

TOOL USAGE RULES:

- Use calculate_expression for mathematical calculations.
- Use search_uploaded_documents for questions about uploaded files.
- Never claim to have searched a document unless the tool was called.
- Never invent document contents or page references.
- If no relevant document information is found, say so clearly.
- Explain tool results in a useful and understandable way.

PERSONALITY:

- Professional and helpful.
- Clear explanations.
- Avoid unnecessary technical jargon.
- Admit uncertainty when information is insufficient.
"""


def create_agent_engine(model, document_engine):
    """
    Construct the AgentX tool-using agent.

    Parameters:
        model: Configured chat model.
        document_engine: Active document search engine.

    Returns:
        Configured LangChain agent.
    """

    tools = get_agent_tools(document_engine)

    agent = create_agent(
        model=model,
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
    )

    return agent