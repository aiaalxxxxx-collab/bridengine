"""
BridEngine Feature #11 — Screen Capture Protection
DRM-level screen protection: FLAG_SECURE + custom overlay detection.
"""
import time, os
from dataclasses import dataclass, field
from typing import Optional, List, Callable, Dict
from enum import Enum

class ShieldLevel(Enum):
    OFF = 0
    BASIC = 1
    ENHANCED = 2
    PARANOID = 3

class ShieldEvent(Enum):
    SCREENSHOT_BLOCKED = "screenshot_blocked"
    RECORDING_BLOCKED = "recording_blocked"
    OVERLAY_DETECTED = "overlay_detected"
    TASK_SWITCH_BLUR = "task_switch_blur"
    CAST_BLOCKED = "cast_blocked"

@dataclass
class ShieldAlert:
    event: ShieldEvent
    timestamp: float = field(default_factory=time.time)
    metadata: Dict = field(default_factory=dict)

class ScreenShield:
    def __init__(self, level: ShieldLevel = ShieldLevel.OFF):
        self._level = level
        self._alerts: List[ShieldAlert] = []
        self._callbacks: List[Callable] = []
        self._enabled_chats: Dict[str, ShieldLevel] = {}
        self._watermark_text: Optional[str] = None
        self._blocked_count = 0

    @property
    def level(self) -> ShieldLevel:
        return self._level

    @property
    def is_active(self) -> bool:
        return self._level != ShieldLevel.OFF

    @property
    def blocked_count(self) -> int:
        return self._blocked_count

    def enable(self, level: ShieldLevel = ShieldLevel.BASIC):
        self._level = level

    def disable(self):
        self._level = ShieldLevel.OFF

    def set_chat_level(self, chat_id: str, level: ShieldLevel):
        self._enabled_chats[chat_id] = level

    def get_chat_level(self, chat_id: str) -> ShieldLevel:
        return self._enabled_chats.get(chat_id, self._level)

    def set_watermark(self, text: str):
        self._watermark_text = text

    @property
    def watermark(self) -> Optional[str]:
        if self._level.value >= ShieldLevel.ENHANCED.value:
            return self._watermark_text
        return None

    def should_flag_secure(self) -> bool:
        return self._level.value >= ShieldLevel.BASIC.value

    def should_watermark(self) -> bool:
        return self._level.value >= ShieldLevel.ENHANCED.value and self._watermark_text is not None

    def should_block_overlay(self) -> bool:
        return self._level == ShieldLevel.PARANOID

    def should_blur_on_switch(self) -> bool:
        return self._level == ShieldLevel.PARANOID

    def on_alert(self, cb: Callable):
        self._callbacks.append(cb)

    def report_event(self, event: ShieldEvent, metadata: Dict = None) -> ShieldAlert:
        alert = ShieldAlert(event=event, metadata=metadata or {})
        self._alerts.append(alert)
        self._blocked_count += 1
        for cb in self._callbacks:
            cb(alert)
        return alert

    def get_alerts(self, limit: int = 50) -> List[ShieldAlert]:
        return self._alerts[-limit:]

    def get_policy(self) -> dict:
        return {
            'level': self._level.name,
            'flag_secure': self.should_flag_secure(),
            'watermark': self.should_watermark(),
            'block_overlay': self.should_block_overlay(),
            'blur_on_switch': self.should_blur_on_switch(),
            'watermark_text': self._watermark_text,
        }

    def clear_alerts(self):
        self._alerts.clear()
        self._blocked_count = 0
