"""BridEngine AI Compose — smart text completion."""

class ComposeEngine:
    def __init__(self, llm=None):
        self.llm = llm
        self.enabled = True

    async def complete(self, text, context=None):
        if not self.llm or not self.enabled or len(text) < 3:
            return ""

        prompt = f"Complete this message (output ONLY the completion, not the original): {text}"
        if context:
            prompt = f"""Context: {context}
{prompt}"""

        try:
            result = await self.llm.generate(prompt, max_tokens=50)
            return result.strip()
        except Exception:
            return ""

    async def rephrase(self, text, style="formal"):
        if not self.llm:
            return text
        prompt = f"Rephrase in {style} style: {text}"
        try:
            return (await self.llm.generate(prompt)).strip()
        except Exception:
            return text
