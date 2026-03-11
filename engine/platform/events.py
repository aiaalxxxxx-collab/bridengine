"""
BridEngine Feature #89 — Event Tickets (was #90 in MD)
Create events with RSVP and ticket sales.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class RSVPStatus(Enum):
    GOING = "going"
    MAYBE = "maybe"
    NOT_GOING = "not_going"

@dataclass
class Ticket:
    ticket_id: str
    event_id: str
    holder: str
    tier: str = "general"
    price: float = 0.0
    purchased: float = field(default_factory=time.time)
    used: bool = False

@dataclass
class Event:
    event_id: str
    title: str
    creator: str
    description: str = ""
    location: str = ""
    start_time: float = 0.0
    end_time: float = 0.0
    max_tickets: int = 0
    rsvps: Dict[str, RSVPStatus] = field(default_factory=dict)
    ticket_tiers: Dict[str, float] = field(default_factory=dict)
    created: float = field(default_factory=time.time)

class EventManager:
    def __init__(self):
        self._events: Dict[str, Event] = {}
        self._tickets: Dict[str, Ticket] = {}
        self._counter = 0

    @property
    def event_count(self) -> int:
        return len(self._events)

    @property
    def ticket_count(self) -> int:
        return len(self._tickets)

    def create_event(self, title: str, creator: str, description: str = "",
                     location: str = "", max_tickets: int = 100,
                     ticket_tiers: Dict[str, float] = None) -> Event:
        self._counter += 1
        eid = hashlib.sha256(f"event:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        event = Event(event_id=eid, title=title, creator=creator, description=description,
                      location=location, max_tickets=max_tickets,
                      ticket_tiers=ticket_tiers or {"general": 0.0})
        self._events[eid] = event
        return event

    def rsvp(self, event_id: str, user_id: str, status: RSVPStatus) -> bool:
        e = self._events.get(event_id)
        if not e:
            return False
        e.rsvps[user_id] = status
        return True

    def buy_ticket(self, event_id: str, user_id: str, tier: str = "general") -> Optional[Ticket]:
        e = self._events.get(event_id)
        if not e:
            return None
        price = e.ticket_tiers.get(tier)
        if price is None:
            return None
        event_tickets = [t for t in self._tickets.values() if t.event_id == event_id]
        if e.max_tickets > 0 and len(event_tickets) >= e.max_tickets:
            return None
        self._counter += 1
        tid = hashlib.sha256(f"ticket:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        ticket = Ticket(ticket_id=tid, event_id=event_id, holder=user_id, tier=tier, price=price)
        self._tickets[tid] = ticket
        return ticket

    def use_ticket(self, ticket_id: str) -> bool:
        t = self._tickets.get(ticket_id)
        if t and not t.used:
            t.used = True
            return True
        return False

    def get_event(self, event_id: str) -> Optional[Event]:
        return self._events.get(event_id)

    def get_rsvps(self, event_id: str) -> Dict[str, RSVPStatus]:
        e = self._events.get(event_id)
        return e.rsvps if e else {}

    def get_going_count(self, event_id: str) -> int:
        e = self._events.get(event_id)
        if not e: return 0
        return sum(1 for s in e.rsvps.values() if s == RSVPStatus.GOING)

    def get_tickets(self, event_id: str) -> List[Ticket]:
        return [t for t in self._tickets.values() if t.event_id == event_id]

    def get_user_tickets(self, user_id: str) -> List[Ticket]:
        return [t for t in self._tickets.values() if t.holder == user_id]

    def stats(self) -> dict:
        revenue = sum(t.price for t in self._tickets.values())
        return {'events': self.event_count, 'tickets': self.ticket_count, 'revenue': revenue}
