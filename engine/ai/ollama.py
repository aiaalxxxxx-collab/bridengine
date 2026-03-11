""""Ollama Local LLM — run AI models locally."""
import json


class OllamaClient:
    DEFAULT_URL = "http://localhost:11434"

    def __init__(self, base_url=None, model="llama3"):
        self.url = base_url or self.DEFAULT_URL
        self.model = model

    async def generate(self, prompt, system=None, temperature=0.7):
        try:
            import aiohttp
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": temperature},
            }
            if system:
                payload["system"] = system

            async with aiohttp.ClientSession() as s:
                async with s.post(f"{self.url}/api/generate", json=payload) as r:
                    data = await r.json()
                    return data.get("response", "")
        except Exception as e:
            return f"[Ollama offline: {e}]"

    async def chat(self, messages, temperature=0.7):
        try:
            import aiohttp
            payload = {
                "model": self.model,
                "messages": messages,
                "stream": False,
                "options": {"temperature": temperature},
            }
            async with aiohttp.ClientSession() as s:
                async with s.post(f"{self.url}/api/chat", json=payload) as r:
                    data = await r.json()
                    return data.get("message", {}).get("content", "")
        except Exception:
            return "[Ollama unavailable]"

    async def list_models(self):
        try:
            import aiohttp
            async with aiohttp.ClientSession() as s:
                async with s.get(f"{self.url}/api/tags") as r:
                    data = await r.json()
                    return [m["name"] for m in data.get("models", [])]
        except Exception:
            return []

    def is_available(self):
        try:
            import urllib.request
            urllib.request.urlopen(f"{self.url}/api/tags", timeout=2)
            return True
        except Exception:
            return False
