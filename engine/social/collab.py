"""BridEngine Collab — checklists, split bill, reminders."""
import uuid, time, logging
from typing import Dict, List

log = logging.getLogger("social.collab")

class ChecklistItem:
    def __init__(self, text: str):
        self.id = uuid.uuid4().hex[:8]
        self.text = text
        self.done = False
        self.assigned: bytes = b""

class Checklist:
    def __init__(self, title: str, chat_id: bytes):
        self.id = uuid.uuid4().bytes
        self.title = title
        self.chat_id = chat_id
        self.items: List[ChecklistItem] = []

    def add(self, text: str) -> ChecklistItem:
        item = ChecklistItem(text)
        self.items.append(item)
        return item

    def toggle(self, item_id: str):
        for item in self.items:
            if item.id == item_id:
                item.done = not item.done

    @property
    def progress(self) -> float:
        if not self.items:
            return 0
        return sum(1 for i in self.items if i.done) / len(self.items)

class SplitBill:
    def __init__(self, title: str, total: float):
        self.id = uuid.uuid4().bytes
        self.title = title
        self.total = total
        self.members: Dict[bytes, float] = {}
        self.paid: Dict[bytes, float] = {}

    def add_member(self, uid: bytes, share: float = 0):
        self.members[uid] = share

    def split_equal(self, uids: List[bytes]):
        share = self.total / max(len(uids), 1)
        for uid in uids:
            self.members[uid] = share

    def mark_paid(self, uid: bytes, amount: float = 0):
        self.paid[uid] = amount or self.members.get(uid, 0)

    def balance(self, uid: bytes) -> float:
        return self.members.get(uid, 0) - self.paid.get(uid, 0)

class Reminder:
    def __init__(self, text: str, remind_at: int, chat_id: bytes):
        self.id = uuid.uuid4().bytes
        self.text = text
        self.remind_at = remind_at
        self.chat_id = chat_id
        self.fired = False

class CollabManager:
    def __init__(self, db):
        self.db = db
        self.checklists: Dict[bytes, Checklist] = {}
        self.bills: Dict[bytes, SplitBill] = {}
        self.reminders: List[Reminder] = []

    def create_checklist(self, title: str, chat_id: bytes) -> Checklist:
        cl = Checklist(title, chat_id)
        self.checklists[cl.id] = cl
        return cl

    def create_bill(self, title: str, total: float) -> SplitBill:
        sb = SplitBill(title, total)
        self.bills[sb.id] = sb
        return sb

    def add_reminder(self, text: str, remind_at: int, chat_id: bytes):
        self.reminders.append(Reminder(text, remind_at, chat_id))

    def tick_reminders(self) -> List[Reminder]:
        now = int(time.time())
        fired = [r for r in self.reminders if r.remind_at <= now and not r.fired]
        for r in fired:
            r.fired = True
        return fired
