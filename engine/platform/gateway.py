"""
BridEngine Feature #60 — API Gateway
REST-like API routing. Middleware. Auth. Versioning.
"""
import time, hashlib, json, re
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Callable, Any
from enum import Enum

class HttpMethod(Enum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"

@dataclass
class Request:
    method: HttpMethod
    path: str
    body: Any = None
    headers: Dict[str, str] = field(default_factory=dict)
    params: Dict[str, str] = field(default_factory=dict)
    user_id: str = ""
    timestamp: float = field(default_factory=time.time)

@dataclass
class Response:
    status: int
    body: Any = None
    headers: Dict[str, str] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300

@dataclass
class Route:
    method: HttpMethod
    pattern: str
    handler: Callable
    middleware: List[Callable] = field(default_factory=list)
    auth_required: bool = False
    version: str = "v1"

class APIGateway:
    def __init__(self):
        self._routes: List[Route] = []
        self._global_middleware: List[Callable] = []
        self._api_keys: Dict[str, str] = {}
        self._total_requests = 0
        self._total_errors = 0
        self._request_log: List[Dict] = []

    @property
    def route_count(self) -> int:
        return len(self._routes)

    @property
    def total_requests(self) -> int:
        return self._total_requests

    @property
    def total_errors(self) -> int:
        return self._total_errors

    def route(self, method: HttpMethod, path: str, handler: Callable,
              auth_required: bool = False, version: str = "v1"):
        self._routes.append(Route(method=method, pattern=path,
                                  handler=handler, auth_required=auth_required, version=version))

    def add_middleware(self, fn: Callable):
        self._global_middleware.append(fn)

    def register_api_key(self, key: str, user_id: str):
        self._api_keys[key] = user_id

    def verify_api_key(self, key: str) -> Optional[str]:
        return self._api_keys.get(key)

    def handle(self, request: Request) -> Response:
        self._total_requests += 1
        for mw in self._global_middleware:
            result = mw(request)
            if isinstance(result, Response):
                return result
        for route in self._routes:
            if route.method == request.method and self._match_path(route.pattern, request.path):
                if route.auth_required and not request.user_id:
                    self._log_request(request, 401)
                    return Response(401, {"error": "Unauthorized"})
                try:
                    result = route.handler(request)
                    self._log_request(request, 200)
                    if isinstance(result, Response):
                        return result
                    return Response(200, result)
                except Exception as e:
                    self._total_errors += 1
                    self._log_request(request, 500)
                    return Response(500, {"error": str(e)})
        self._log_request(request, 404)
        return Response(404, {"error": "Not found"})

    def _match_path(self, pattern: str, path: str) -> bool:
        return pattern.rstrip('/') == path.rstrip('/')

    def _log_request(self, req: Request, status: int):
        self._request_log.append({
            'method': req.method.value, 'path': req.path,
            'status': status, 'ts': time.time(),
        })
        if len(self._request_log) > 1000:
            self._request_log = self._request_log[-500:]

    def get_routes(self) -> List[Route]:
        return list(self._routes)

    def get_request_log(self, limit: int = 50) -> List[Dict]:
        return self._request_log[-limit:]

    def stats(self) -> dict:
        return {
            'routes': self.route_count,
            'requests': self._total_requests,
            'errors': self._total_errors,
            'api_keys': len(self._api_keys),
        }
