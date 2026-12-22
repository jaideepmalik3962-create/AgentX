import json
import sqlite3

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


class ConversationManager:
    """
    Manages AgentX conversations using SQLite storage.
    """

    def __init__(self, db_path=":memory:"):

        self.db_path = str(db_path)

        # Maintain a single connection for in-memory databases.
        self._memory_connection = None

        if self.db_path == ":memory:":
            self._memory_connection = sqlite3.connect(":memory:")

        else:
            Path(self.db_path).parent.mkdir(
                parents=True,
                exist_ok=True,
            )

        self._initialize_database()

        self.conversations = self._load_conversations()

    def _get_connection(self):

        if self._memory_connection is not None:
            return self._memory_connection

        return sqlite3.connect(self.db_path)

    def _initialize_database(self):

        with self._get_connection() as connection:

            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    messages TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    def _load_conversations(self):

        conversations = {}

        with self._get_connection() as connection:

            rows = connection.execute(
                """
                SELECT id, title, messages, created_at, updated_at
                FROM conversations
                ORDER BY created_at
                """
            ).fetchall()

        for row in rows:

            (
                conversation_id,
                title,
                messages,
                created_at,
                updated_at,
            ) = row

            conversations[conversation_id] = {
                "id": conversation_id,
                "title": title,
                "messages": json.loads(messages),
                "created_at": created_at,
                "updated_at": updated_at,
            }

        return conversations

    def _save_conversation(self, conversation):

        with self._get_connection() as connection:

            connection.execute(
                """
                INSERT INTO conversations (
                    id,
                    title,
                    messages,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?)

                ON CONFLICT(id) DO UPDATE SET
                    title = excluded.title,
                    messages = excluded.messages,
                    updated_at = excluded.updated_at
                """,
                (
                    conversation["id"],
                    conversation["title"],
                    json.dumps(conversation["messages"]),
                    conversation["created_at"],
                    conversation["updated_at"],
                ),
            )

    def create_conversation(self, title="New Chat"):

        conversation_id = str(uuid4())

        now = datetime.now(
            timezone.utc
        ).isoformat()

        conversation = {
            "id": conversation_id,
            "title": title,
            "messages": [],
            "created_at": now,
            "updated_at": now,
        }

        self.conversations[conversation_id] = conversation

        self._save_conversation(conversation)

        return conversation_id

    def add_message(self, conversation_id, role, content):

        if conversation_id not in self.conversations:
            raise ValueError("Conversation not found.")

        if role not in {"user", "assistant"}:
            raise ValueError("Invalid message role.")

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Message cannot be empty.")

        conversation = self.conversations[conversation_id]

        message = {
            "role": role,
            "content": content,
        }

        conversation["messages"].append(message)

        conversation["updated_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        if (
            conversation["title"] == "New Chat"
            and role == "user"
        ):
            conversation["title"] = content[:35]

        self._save_conversation(conversation)

        return message

    def get_conversation(self, conversation_id):

        if conversation_id not in self.conversations:
            raise ValueError("Conversation not found.")

        conversation = self.conversations[conversation_id]

        return {
            **conversation,
            "messages": [
                message.copy()
                for message in conversation["messages"]
            ],
        }

    def get_all_conversations(self):

        return [
            {
                "id": conversation["id"],
                "title": conversation["title"],
                "updated_at": conversation["updated_at"],
            }
            for conversation in self.conversations.values()
        ]

    def rename_conversation(self, conversation_id, new_title):

        if conversation_id not in self.conversations:
            raise ValueError("Conversation not found.")

        if not isinstance(new_title, str) or not new_title.strip():
            raise ValueError("Title cannot be empty.")

        conversation = self.conversations[conversation_id]

        conversation["title"] = new_title.strip()

        conversation["updated_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        self._save_conversation(conversation)

    def delete_conversation(self, conversation_id):

        if conversation_id not in self.conversations:
            raise ValueError("Conversation not found.")

        del self.conversations[conversation_id]

        with self._get_connection() as connection:

            connection.execute(
                "DELETE FROM conversations WHERE id = ?",
                (conversation_id,),
            )

    def clear_all(self):

        self.conversations.clear()

        with self._get_connection() as connection:

            connection.execute(
                "DELETE FROM conversations"
            )