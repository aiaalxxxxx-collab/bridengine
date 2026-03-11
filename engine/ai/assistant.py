"""BridEngine AI Assistant — translate, explain code."""

class Assistant:
    def __init__(self, llm=None):
        self.llm = llm

    async def translate(self, text, target_lang="en"):
        if not self.llm:
            return text
        prompt = f"Translate to {target_lang}: {text}"
        return await self.llm.generate(
            prompt, system="You are a translator. Output only the translation.")

    async def explain_code(self, code):
        prompt = f"""Explain this code briefly:
```
{code}
```"""
        if not self.llm:
            return "LLM not available"
        return await self.llm.generate(prompt)

    async def suggest_reply(self, messages, count=3):
        if not self.llm:
            return []
        context = "\n".join(messages[-5:])
        prompt = f"""Suggest {count} short reply options for this conversation:
{context}"""
        result = await self.llm.generate(prompt)
        return [line.strip() for line in result.strip().split("\n") if line.strip()][:count]
