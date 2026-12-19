import pytest

from services.conversation_memory import ConversationMemory


def test_add_message():

    memory = ConversationMemory()

    memory.add_message("user", "Hello AgentX")

    messages = memory.get_messages()

    assert len(messages) == 1
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "Hello AgentX"


def test_multiple_messages():

    memory = ConversationMemory()

    memory.add_message("user", "Hello")
    memory.add_message("assistant", "Hello! How can I help?")

    assert memory.get_message_count() == 2


def test_message_limit():

    memory = ConversationMemory(max_messages=3)

    memory.add_message("user", "Message 1")
    memory.add_message("assistant", "Message 2")
    memory.add_message("user", "Message 3")
    memory.add_message("assistant", "Message 4")

    messages = memory.get_messages()

    assert len(messages) == 3
    assert messages[0]["content"] == "Message 2"


def test_clear_memory():

    memory = ConversationMemory()

    memory.add_message("user", "Hello")

    memory.clear()

    assert memory.get_message_count() == 0


def test_invalid_role():

    memory = ConversationMemory()

    with pytest.raises(ValueError):
        memory.add_message("system", "Invalid message")


def test_empty_message():

    memory = ConversationMemory()

    with pytest.raises(ValueError):
        memory.add_message("user", "")


def test_invalid_message_limit():

    with pytest.raises(ValueError):
        ConversationMemory(max_messages=0)