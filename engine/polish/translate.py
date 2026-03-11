""""Translate Message — LibreTranslate API, auto-translate per chat."""


class Translator:
    LIBRE_URL = "https://libretranslate.com/translate"

    def __init__(self):
        self.auto_translate = {}  # chat_id -> target_lang

    async def translate(self, text, target="en", source="auto"):
        try:
            import aiohttp
            async with aiohttp.ClientSession() as s:
                payload = {"q": text, "source": source, "target": target}
                async with s.post(self.LIBRE_URL, json=payload) as r:
                    data = await r.json()
                    return data.get("translatedText", text)
        except Exception:
            return f"[Translation unavailable]"

    def set_auto(self, chat_id, target_lang):
        self.auto_translate[chat_id] = target_lang

    def should_translate(self, chat_id):
        return chat_id in self.auto_translate

    def get_target(self, chat_id):
        return self.auto_translate.get(chat_id, "en")
