from services.conversation_manager import ConversationManager


def test_conversation_survives_restart(tmp_path):

    db_path = tmp_path / "agentx_test.db"

    # First application session
    manager1 = ConversationManager(db_path=db_path)

    chat_id = manager1.create_conversation()

    manager1.add_message(
        chat_id,
        "user",
        "Explain artificial intelligence.",
    )

    # Simulate application restart
    manager2 = ConversationManager(db_path=db_path)

    conversation = manager2.get_conversation(chat_id)

    assert conversation["id"] == chat_id
    assert len(conversation["messages"]) == 1

    assert (
        conversation["messages"][0]["content"]
        == "Explain artificial intelligence."
    )


def test_renamed_conversation_survives_restart(tmp_path):

    db_path = tmp_path / "agentx_test.db"

    manager1 = ConversationManager(db_path=db_path)

    chat_id = manager1.create_conversation()

    manager1.rename_conversation(
        chat_id,
        "My Study Chat",
    )

    manager2 = ConversationManager(db_path=db_path)

    conversation = manager2.get_conversation(chat_id)

    assert conversation["title"] == "My Study Chat"


def test_deleted_conversation_stays_deleted(tmp_path):

    db_path = tmp_path / "agentx_test.db"

    manager1 = ConversationManager(db_path=db_path)

    chat_id = manager1.create_conversation()

    manager1.delete_conversation(chat_id)

    manager2 = ConversationManager(db_path=db_path)

    assert manager2.get_all_conversations() == []


def test_multiple_conversations_persist(tmp_path):

    db_path = tmp_path / "agentx_test.db"

    manager1 = ConversationManager(db_path=db_path)

    chat1 = manager1.create_conversation("Maths")

    chat2 = manager1.create_conversation("Physics")

    manager2 = ConversationManager(db_path=db_path)

    conversations = manager2.get_all_conversations()

    assert len(conversations) == 2

    titles = [chat["title"] for chat in conversations]

    assert "Maths" in titles
    assert "Physics" in titles