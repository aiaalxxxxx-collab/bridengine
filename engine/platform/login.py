"""Boss 48: BRIDLOGIN."""
import time, secrets, hashlib
from dataclasses import dataclass, field
from typing import Dict, Optional, List

@dataclass
class OAuthClient:
    client_id: str
    client_secret: str
    redirect_uri: str
    name: str = ""

@dataclass
class AuthCode:
    code: str
    client_id: str
    user_id: int
    scope: str = "profile"
    expires: float = 0.0
    used: bool = False

    @property
    def is_expired(self) -> bool:
        return time.time() > self.expires

@dataclass
class AccessToken:
    token: str
    user_id: int
    client_id: str
    scope: str = "profile"
    expires: float = 0.0

    @property
    def is_valid(self) -> bool:
        return time.time() < self.expires

@dataclass
class UserProfile:
    user_id: int
    username: str
    display_name: str = ""
    email: str = ""
    avatar_url: str = ""

class BridLogin:
    """OAuth2 authorization server."""
    def __init__(self):
        self._clients: Dict[str, OAuthClient] = {}
        self._codes: Dict[str, AuthCode] = {}
        self._tokens: Dict[str, AccessToken] = {}
        self._profiles: Dict[int, UserProfile] = {}

    def register_client(self, name: str, redirect_uri: str) -> OAuthClient:
        client = OAuthClient(
            client_id=secrets.token_hex(16),
            client_secret=secrets.token_hex(32),
            redirect_uri=redirect_uri, name=name
        )
        self._clients[client.client_id] = client
        return client

    def register_user(self, user_id: int, username: str, **kwargs) -> UserProfile:
        profile = UserProfile(user_id=user_id, username=username, **kwargs)
        self._profiles[user_id] = profile
        return profile

    def authorize(self, client_id: str, user_id: int, scope: str = "profile") -> Optional[AuthCode]:
        if client_id not in self._clients:
            return None
        code = AuthCode(
            code=secrets.token_hex(16), client_id=client_id,
            user_id=user_id, scope=scope,
            expires=time.time() + 300
        )
        self._codes[code.code] = code
        return code

    def exchange_token(self, code: str, client_id: str, client_secret: str) -> Optional[AccessToken]:
        auth = self._codes.get(code)
        if not auth or auth.used or auth.is_expired:
            return None
        client = self._clients.get(client_id)
        if not client or client.client_secret != client_secret:
            return None
        auth.used = True
        token = AccessToken(
            token=secrets.token_hex(32), user_id=auth.user_id,
            client_id=client_id, scope=auth.scope,
            expires=time.time() + 3600
        )
        self._tokens[token.token] = token
        return token

    def get_user_info(self, token: str) -> Optional[UserProfile]:
        t = self._tokens.get(token)
        if not t or not t.is_valid:
            return None
        return self._profiles.get(t.user_id)

    @property
    def client_count(self) -> int:
        return len(self._clients)
