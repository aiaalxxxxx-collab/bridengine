"""
BridEngine Feature #92 — LDAP/SSO Integration
Corporate authentication. SAML/OIDC simulation.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class AuthProvider(Enum):
    LDAP = "ldap"
    SAML = "saml"
    OIDC = "oidc"

class SessionState(Enum):
    ACTIVE = "active"
    EXPIRED = "expired"
    REVOKED = "revoked"

@dataclass
class SSOConfig:
    provider: AuthProvider
    domain: str
    endpoint: str = ""
    client_id: str = ""
    client_secret: str = ""
    enabled: bool = True

@dataclass
class SSOSession:
    session_id: str
    user_id: str
    provider: AuthProvider
    domain: str
    state: SessionState = SessionState.ACTIVE
    created: float = field(default_factory=time.time)
    expires: float = 0.0
    attributes: Dict[str, str] = field(default_factory=dict)

class SSOManager:
    def __init__(self):
        self._configs: Dict[str, SSOConfig] = {}
        self._sessions: Dict[str, SSOSession] = {}
        self._users: Dict[str, Dict] = {}
        self._counter = 0

    @property
    def provider_count(self) -> int:
        return len(self._configs)

    def add_provider(self, domain: str, provider: AuthProvider,
                     endpoint: str = "", client_id: str = "") -> SSOConfig:
        cfg = SSOConfig(provider=provider, domain=domain, endpoint=endpoint, client_id=client_id)
        self._configs[domain] = cfg
        return cfg

    def remove_provider(self, domain: str) -> bool:
        if domain in self._configs:
            del self._configs[domain]
            return True
        return False

    def authenticate(self, domain: str, user_id: str, credentials: str = "",
                     attrs: Dict[str, str] = None) -> Optional[SSOSession]:
        cfg = self._configs.get(domain)
        if not cfg or not cfg.enabled:
            return None
        self._counter += 1
        sid = hashlib.sha256(f"sso:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:16]
        session = SSOSession(session_id=sid, user_id=user_id, provider=cfg.provider,
                             domain=domain, expires=time.time() + 3600,
                             attributes=attrs or {})
        self._sessions[sid] = session
        self._users[user_id] = {"domain": domain, "session": sid, "attrs": attrs or {}}
        return session

    def validate_session(self, session_id: str) -> bool:
        s = self._sessions.get(session_id)
        if not s or s.state != SessionState.ACTIVE:
            return False
        if s.expires > 0 and time.time() > s.expires:
            s.state = SessionState.EXPIRED
            return False
        return True

    def revoke_session(self, session_id: str) -> bool:
        s = self._sessions.get(session_id)
        if s and s.state == SessionState.ACTIVE:
            s.state = SessionState.REVOKED
            return True
        return False

    def get_user_session(self, user_id: str) -> Optional[SSOSession]:
        info = self._users.get(user_id)
        if info:
            return self._sessions.get(info.get("session"))
        return None

    def disable_provider(self, domain: str) -> bool:
        cfg = self._configs.get(domain)
        if cfg:
            cfg.enabled = False
            return True
        return False

    def get_sessions(self, domain: str = None) -> List[SSOSession]:
        sessions = list(self._sessions.values())
        if domain:
            sessions = [s for s in sessions if s.domain == domain]
        return sessions

    def stats(self) -> dict:
        active = sum(1 for s in self._sessions.values() if s.state == SessionState.ACTIVE)
        return {'providers': self.provider_count, 'sessions': len(self._sessions), 'active': active}
