"""BridEngine AI Summary — chat summarizer."""

class Summarizer:
    MAX_MESSAGES = 50

    def __init__(self, llm=None):
        self.llm = llm

    async def summarize(self, messages):
        if not self.llm:
            return self._basic_summary(messages)

        text = "\n".join([
            f"{m.get('sender','?')}: {m.get('text','')}"
            for m in messages[:self.MAX_MESSAGES]
        ])
        prompt = f"""Summarize this conversation in 2-3 sentences:
{text}"""
        try:
            return (await self.llm.generate(prompt)).strip()
        except Exception:
            return self._basic_summary(messages)

    def _basic_summary(self, messages):
        if not messages:
            return "No messages"
        count = len(messages)
        senders = set(m.get("sender", "?") for m in messages)
        return f"{count} messages from {len(senders)} participants"
