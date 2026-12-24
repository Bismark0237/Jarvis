
# ==========================================
# JARVIS V7.11 - CONVERSATION MEMORY
# ==========================================

from collections import deque


class ConversationMemory:
    """
    Temporary conversation memory.

    - Stores recent user and assistant messages
    - Does not save personal data to disk
    - Does not invent missing conversation history
    - Can be cleared at any time
    """

    def __init__(self, max_messages=12):

        if type(max_messages) is not int or max_messages < 2:
            raise ValueError("max_messages must be at least 2")

        self.messages = deque(maxlen=max_messages)

    def add_message(self, role, content):

        if role not in ("user", "assistant"):
            raise ValueError("Invalid message role")

        if not isinstance(content, str):
            raise TypeError("Message content must be text")

        content = content.strip()

        if not content:
            return False

        # Limit message size to control Ollama token usage.
        content = content[:1500]

        self.messages.append({
            "role": role,
            "content": content
        })

        return True

    def add_exchange(self, user_text, assistant_text):
        """
        Record a completed conversation exchange.
        """

        if not user_text or not assistant_text:
            return False

        self.add_message("user", user_text)
        self.add_message("assistant", assistant_text)

        return True

    def get_context(self):
        """
        Return a copy of the recent conversation.
        """

        return [
            message.copy()
            for message in self.messages
        ]

    def clear(self):
        self.messages.clear()

    def count(self):
        return len(self.messages)


# ==========================================
# STANDALONE TESTS
# ==========================================

if __name__ == "__main__":

    print("\nJARVIS V7.11 - MEMORY TEST\n")

    memory = ConversationMemory(max_messages=4)

    memory.add_exchange(
        "Tell me about the Audi RS6.",
        "The Audi RS6 is a performance estate car."
    )

    assert memory.count() == 2
    print("TEST 1: PASS - Conversation saved")

    context = memory.get_context()

    assert context[0]["role"] == "user"
    assert context[1]["role"] == "assistant"

    print("TEST 2: PASS - Correct message roles")

    memory.add_exchange(
        "How much horsepower does it have?",
        "That depends on the RS6 generation."
    )

    assert memory.count() == 4
    print("TEST 3: PASS - Follow-up stored")

    memory.add_exchange(
        "What about its acceleration?",
        "Acceleration varies by model."
    )

    assert memory.count() == 4
    assert (
        memory.get_context()[0]["content"]
        == "How much horsepower does it have?"
    )

    print("TEST 4: PASS - Old messages removed")

    # Modifying a returned copy must not affect memory.
    context = memory.get_context()
    context[0]["content"] = "changed"

    assert memory.get_context()[0]["content"] != "changed"

    print("TEST 5: PASS - Context copy protected")

    memory.clear()

    assert memory.count() == 0

    print("TEST 6: PASS - Memory cleared")

    print("\nCONVERSATION MEMORY RESULT: 6/6 tests passed")
