"""
AgentX - Agent Tool Registry

Connects existing application capabilities
to the LangChain agent interface.
"""

import json

from langchain.tools import tool

from tools.calculator import calculate


@tool
def calculate_expression(expression: str) -> str:
    """
    Calculate a mathematical expression.

    Use this tool when the user requests arithmetic,
    percentages, or mathematical calculations.
    """

    result = calculate(expression)

    return json.dumps(result, ensure_ascii=False)


def build_document_search_tool(document_engine):
    """
    Create a document-search tool connected
    to the current user's document collection.
    """

    @tool
    def search_uploaded_documents(query: str) -> str:
        """
        Search uploaded PDF documents for relevant information.

        Use this tool when the user asks questions about
        their uploaded study material or documents.
        """

        results = document_engine.search(
            query=query,
            top_k=5,
        )

        if not results:
            return "No relevant information found in uploaded documents."

        formatted_results = []

        for result in results:

            formatted_results.append({
                "source": result["source"],
                "page": result["page"],
                "content": result["text"],
                "relevance_score": result["score"],
            })

        return json.dumps(
            formatted_results,
            ensure_ascii=False,
            indent=2,
        )

    return search_uploaded_documents


def get_agent_tools(document_engine):
    """
    Return all tools available to AgentX.
    """

    document_tool = build_document_search_tool(
        document_engine
    )

    return [
        calculate_expression,
        document_tool,
    ]