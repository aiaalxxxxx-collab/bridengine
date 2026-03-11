"""Boss 56: MIGRATION TOOLS."""
import json, time
from dataclasses import dataclass, field
from typing import List, Dict, Optional

@dataclass
class ImportedMessage:
    sender: str
    text: str
    timestamp: str = ""
    media: str = ""

@dataclass
class ImportResult:
    source: str
    messages_imported: int = 0
    contacts_imported: int = 0
    stickers_imported: int = 0
    errors: List[str] = field(default_factory=list)
    @property
    def success(self) -> bool:
        return self.messages_imported > 0 or self.contacts_imported > 0
    @property
    def total_imported(self) -> int:
        return self.messages_imported + self.contacts_imported + self.stickers_imported

class TelegramImporter:
    def import_json(self, data: dict) -> ImportResult:
        result = ImportResult(source="telegram")
        messages = data.get("messages", [])
        for msg in messages:
            if "text" in msg:
                result.messages_imported += 1
        return result

class WhatsAppImporter:
    def import_txt(self, text: str) -> ImportResult:
        result = ImportResult(source="whatsapp")
        for line in text.strip().split("\n"):
            if ": " in line:
                result.messages_imported += 1
        return result

class VCardImporter:
    def import_vcf(self, text: str) -> ImportResult:
        result = ImportResult(source="vcard")
        for line in text.split("\n"):
            if line.startswith("BEGIN:VCARD"):
                result.contacts_imported += 1
        return result

class StickerImporter:
    def import_pack(self, pack_url: str) -> ImportResult:
        result = ImportResult(source="sticker")
        if pack_url.startswith("https://"):
            result.stickers_imported = 1  # simulate
        return result

@dataclass
class InviteLink:
    code: str
    creator_id: int
    created: float = field(default_factory=time.time)
    @property
    def url(self) -> str:
        return f"https://brid.net/join/{self.code}"

class MigrationTools:
    def __init__(self):
        self.telegram = TelegramImporter()
        self.whatsapp = WhatsAppImporter()
        self.vcard = VCardImporter()
        self.stickers = StickerImporter()
        self._invites: List[InviteLink] = []

    def create_invite(self, creator_id: int, code: str = "") -> InviteLink:
        import secrets
        link = InviteLink(code=code or secrets.token_urlsafe(8), creator_id=creator_id)
        self._invites.append(link)
        return link

    @property
    def invite_count(self) -> int:
        return len(self._invites)
