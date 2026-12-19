class ConversationMemory:
    """
    Manages conversation history for AgentX.
    """

    VALID_ROLES = {"user", "assistant"}

    def __init__(self, max_messages=20):

        if max_messages <= 0:
            raise ValueError("Maximum messages must be positive.")

        self.max_messages = max_messages
        self.messages = []

    def add_message(self, role, content):
        """
        Add a message to conversation history.
        """

        if role not in self.VALID_ROLES:
            raise ValueError("Invalid message role.")

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Message content cannot be empty.")

        message = {
            "role": role,
            "content": content,
        }

        self.messages.append(message)

        # Keep only the most recent messages
        if len(self.messages) > self.max_messages:
            self.messages = self.messages[-self.max_messages:]

        return message

    def get_messages(self):
        """
        Return conversation history.
        """

        return [
            message.copy()
            for message in self.messages
        ]

    def clear(self):
        """
        Clear conversation history.
        """

        self.messages.clear()

    def get_message_count(self):
        """
        Return the total number of stored messages.
        """

        return len(self.messages)