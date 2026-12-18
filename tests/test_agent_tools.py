import json

from tools.agent_tools import (
    calculate_expression,
    build_document_search_tool,
)


def test_calculator_tool():

    result = calculate_expression.invoke({
        "expression": "20 * 5"
    })

    data = json.loads(result)

    assert data["success"] is True
    assert data["result"] == 100


def test_calculator_tool_handles_errors():

    result = calculate_expression.invoke({
        "expression": "10 / 0"
    })

    data = json.loads(result)

    assert data["success"] is False


def test_document_search_tool():

    class FakeDocumentEngine:

        def search(self, query, top_k):

            return [
                {
                    "source": "notes.pdf",
                    "page": 3,
                    "text": "Logic gates are fundamental digital circuits.",
                    "score": 2.5,
                }
            ]

    engine = FakeDocumentEngine()

    search_tool = build_document_search_tool(engine)

    result = search_tool.invoke({
        "query": "logic gates"
    })

    data = json.loads(result)

    assert data[0]["source"] == "notes.pdf"
    assert data[0]["page"] == 3


def test_document_search_handles_no_results():

    class EmptyDocumentEngine:

        def search(self, query, top_k):
            return []

    engine = EmptyDocumentEngine()

    search_tool = build_document_search_tool(engine)

    result = search_tool.invoke({
        "query": "quantum physics"
    })

    assert "No relevant information" in result