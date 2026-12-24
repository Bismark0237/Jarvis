
# ==========================================
# JARVIS V7.11.1 - SMART MEMORY
# ==========================================

from core.conversation_memory import ConversationMemory


class SmartMemory:
    """
    Lightweight conversation context manager.

    Keeps recent exchanges together and limits
    how much text is sent to Ollama.

    No additional AI calls.
    No permanent storage.
    """

    def __init__(
        self,
        max_messages=12,
        max_context_chars=3500,
        recent_exchanges=3
    ):
        if max_context_chars < 200:
            raise ValueError("Context limit too small")

        if recent_exchanges < 1:
            raise ValueError("Invalid exchange limit")

        self.memory = ConversationMemory(
            max_messages=max_messages
        )

        self.max_context_chars = max_context_chars
        self.recent_exchanges = recent_exchanges

    def add_exchange(self, user_text, assistant_text):
        return self.memory.add_exchange(
            user_text,
            assistant_text
        )

    def get_context(self):
        """
        Keep the most recent complete exchanges.

        Never split a user/assistant exchange.
        """

        messages = self.memory.get_context()

        # Only keep complete user/assistant pairs.
        pairs = []

        for i in range(0, len(messages) - 1, 2):
            first = messages[i]
            second = messages[i + 1]

            if (
                first["role"] == "user"
                and second["role"] == "assistant"
            ):
                pairs.append((first, second))

        selected = []
        total_chars = 0

        # Newest exchanges first.
        for user_msg, assistant_msg in reversed(
            pairs[-self.recent_exchanges:]
        ):
            pair_size = (
                len(user_msg["content"])
                + len(assistant_msg["content"])
            )

            if (
                total_chars + pair_size
                > self.max_context_chars
            ):
                break

            selected.insert(0, user_msg.copy())
            selected.insert(1, assistant_msg.copy())

            total_chars += pair_size

        return selected

    def count(self):
        return self.memory.count()

    def clear(self):
        self.memory.clear()


# ==========================================
# STANDALONE TESTS
# ==========================================

if __name__ == "__main__":

    print("\nJARVIS V7.11.1 - SMART MEMORY TEST\n")

    memory = SmartMemory(
        max_messages=12,
        max_context_chars=3500,
        recent_exchanges=3
    )

    memory.add_exchange(
        "Tell me about the Ferrari F40.",
        "The Ferrari F40 is an Italian supercar."
    )

    assert len(memory.get_context()) == 2
    print("TEST 1: PASS - First exchange stored")

    memory.add_exchange(
        "Tell me about the Lamborghini Diablo.",
        "The Lamborghini Diablo is a V12 supercar."
    )

    context = memory.get_context()

    assert len(context) == 4
    print("TEST 2: PASS - Recent context preserved")

    memory.add_exchange(
        "How much horsepower does it have?",
        "The Diablo originally produced 492 horsepower."
    )

    assert len(memory.get_context()) == 6
    print("TEST 3: PASS - Follow-up context available")

    memory.add_exchange(
        "What is its top speed?",
        "The Diablo's top speed varies by version."
    )

    context = memory.get_context()

    assert len(context) == 6

    assert "Lamborghini" in context[0]["content"]

    print("TEST 4: PASS - Oldest exchange excluded")

    # Test context budget.
    small = SmartMemory(
        max_messages=12,
        max_context_chars=200,
        recent_exchanges=3
    )

    small.add_exchange("Hello", "Hi")
    small.add_exchange(
        "Explain this",
        "A" * 300
    )

    assert len(small.get_context()) == 0
    print("TEST 5: PASS - Context budget enforced")

    memory.clear()

    assert memory.count() == 0
    assert memory.get_context() == []

    print("TEST 6: PASS - Memory cleared")

    print("\nSMART MEMORY RESULT: 6/6 tests passed")
