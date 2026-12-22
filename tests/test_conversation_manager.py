import pytest

from services.conversation_manager import ConversationManager


def test_create_conversation():

    manager = ConversationManager()

    conversation_id = manager.create_conversation()

    conversation = manager.get_conversation(conversation_id)

    assert conversation["title"] == "New Chat"
    assert conversation["messages"] == []


def test_create_multiple_conversations():

    manager = ConversationManager()

    chat1 = manager.create_conversation()
    chat2 = manager.create_conversation()

    assert chat1 != chat2
    assert len(manager.get_all_conversations()) == 2


def test_add_message():

    manager = ConversationManager()

    chat_id = manager.create_conversation()

    manager.add_message(
        chat_id,
        "user",
        "Explain Python.",
    )

    conversation = manager.get_conversation(chat_id)

    assert len(conversation["messages"]) == 1
    assert conversation["messages"][0]["content"] == "Explain Python."


def test_automatic_title():

    manager = ConversationManager()

    chat_id = manager.create_conversation()

    manager.add_message(
        chat_id,
        "user",
        "Explain artificial intelligence",
    )

    conversation = manager.get_conversation(chat_id)

    assert conversation["title"] == "Explain artificial intelligence"


def test_rename_conversation():

    manager = ConversationManager()

    chat_id = manager.create_conversation()

    manager.rename_conversation(chat_id, "My Study Chat")

    assert manager.get_conversation(chat_id)["title"] == "My Study Chat"


def test_delete_conversation():

    manager = ConversationManager()

    chat_id = manager.create_conversation()

    manager.delete_conversation(chat_id)

    assert manager.get_all_conversations() == []


def test_invalid_conversation():

    manager = ConversationManager()

    with pytest.raises(ValueError):
        manager.add_message(
            "invalid-id",
            "user",
            "Hello",
        )


def test_invalid_role():

    manager = ConversationManager()

    chat_id = manager.create_conversation()

    with pytest.raises(ValueError):
        manager.add_message(
            chat_id,
            "system",
            "Hello",
        )


def test_clear_all():

    manager = ConversationManager()

    manager.create_conversation()
    manager.create_conversation()

    manager.clear_all()

    assert manager.get_all_conversations() == []