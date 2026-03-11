"""
BridEngine Feature #93 — Compliance Export
GDPR/HIPAA export for legal teams. Full data portability.
"""
import time, hashlib, os, json
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class ExportFormat(Enum):
    JSON = "json"
    CSV = "csv"
    PDF = "pdf"

class ComplianceType(Enum):
    GDPR = "gdpr"
    HIPAA = "hipaa"
    SOX = "sox"
    CCPA = "ccpa"

@dataclass
class DataRequest:
    request_id: str
    user_id: str
    compliance_type: ComplianceType
    format: ExportFormat = ExportFormat.JSON
    status: str = "pending"
    requested_at: float = field(default_factory=time.time)
    completed_at: float = 0.0
    export_data: str = ""

@dataclass
class DeletionRequest:
    request_id: str
    user_id: str
    reason: str = ""
    status: str = "pending"
    requested_at: float = field(default_factory=time.time)
    completed_at: float = 0.0

class ComplianceManager:
    def __init__(self):
        self._data_requests: Dict[str, DataRequest] = {}
        self._deletion_requests: Dict[str, DeletionRequest] = {}
        self._user_data: Dict[str, Dict] = {}
        self._retention_days: int = 365
        self._counter = 0

    @property
    def request_count(self) -> int:
        return len(self._data_requests) + len(self._deletion_requests)

    def set_user_data(self, user_id: str, data: Dict):
        self._user_data[user_id] = data

    def request_export(self, user_id: str, compliance_type: ComplianceType,
                       fmt: ExportFormat = ExportFormat.JSON) -> DataRequest:
        self._counter += 1
        rid = hashlib.sha256(f"export:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        req = DataRequest(request_id=rid, user_id=user_id,
                          compliance_type=compliance_type, format=fmt)
        self._data_requests[rid] = req
        return req

    def process_export(self, request_id: str) -> Optional[str]:
        req = self._data_requests.get(request_id)
        if not req or req.status != "pending":
            return None
        data = self._user_data.get(req.user_id, {})
        if req.format == ExportFormat.JSON:
            req.export_data = json.dumps(data)
        elif req.format == ExportFormat.CSV:
            lines = [f"{k},{v}" for k, v in data.items()]
            req.export_data = "\n".join(lines)
        else:
            req.export_data = f"PDF_PLACEHOLDER:{json.dumps(data)}"
        req.status = "completed"
        req.completed_at = time.time()
        return req.export_data

    def request_deletion(self, user_id: str, reason: str = "") -> DeletionRequest:
        self._counter += 1
        rid = hashlib.sha256(f"del:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        req = DeletionRequest(request_id=rid, user_id=user_id, reason=reason)
        self._deletion_requests[rid] = req
        return req

    def process_deletion(self, request_id: str) -> bool:
        req = self._deletion_requests.get(request_id)
        if not req or req.status != "pending":
            return False
        self._user_data.pop(req.user_id, None)
        req.status = "completed"
        req.completed_at = time.time()
        return True

    def get_request(self, request_id: str) -> Optional[DataRequest]:
        return self._data_requests.get(request_id)

    def get_deletion(self, request_id: str) -> Optional[DeletionRequest]:
        return self._deletion_requests.get(request_id)

    def set_retention(self, days: int):
        self._retention_days = days

    def get_retention(self) -> int:
        return self._retention_days

    def stats(self) -> dict:
        return {
            'exports': len(self._data_requests),
            'deletions': len(self._deletion_requests),
            'completed': sum(1 for r in self._data_requests.values() if r.status == "completed") +
                         sum(1 for r in self._deletion_requests.values() if r.status == "completed"),
        }
