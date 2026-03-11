""""Inline Mode + Keyboards — inline queries, reply/inline keyboards."""


class InlineKeyboardButton:
    def __init__(self, text, callback_data=None, url=None):
        self.text = text
        self.callback_data = callback_data
        self.url = url

    def to_dict(self):
        d = {"text": self.text}
        if self.callback_data: d["callback_data"] = self.callback_data
        if self.url: d["url"] = self.url
        return d


class InlineKeyboardMarkup:
    def __init__(self, rows=None):
        self.rows = rows or []

    def add_row(self, *buttons):
        self.rows.append([b.to_dict() if hasattr(b, 'to_dict') else b for b in buttons])
        return self

    def to_dict(self):
        return {"inline_keyboard": self.rows}


class ReplyKeyboardMarkup:
    def __init__(self, rows=None, resize=True, one_time=False):
        self.rows = rows or []
        self.resize = resize
        self.one_time = one_time

    def add_row(self, *buttons):
        self.rows.append(list(buttons))
        return self

    def to_dict(self):
        return {
            "keyboard": self.rows,
            "resize_keyboard": self.resize,
            "one_time_keyboard": self.one_time,
        }


class InlineQuery:
    def __init__(self, query_id, from_user, query_text):
        self.id = query_id
        self.from_user = from_user
        self.query = query_text

    def answer(self, results, cache_time=300):
        return {
            "inline_query_id": self.id,
            "results": results,
            "cache_time": cache_time,
        }


class InlineResult:
    @staticmethod
    def article(result_id, title, description, text):
        return {
            "type": "article", "id": result_id,
            "title": title, "description": description,
            "input_message_content": {"message_text": text},
        }
