"""
BridEngine Feature #94 — White-Label Branding
Companies deploy with their own logo, colors, name.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict

@dataclass
class BrandConfig:
    brand_id: str
    company: str
    app_name: str
    logo_url: str = ""
    primary_color: str = "#0088ff"
    secondary_color: str = "#ffffff"
    font: str = "Inter"
    custom_domain: str = ""
    welcome_text: str = ""
    features_enabled: Dict[str, bool] = field(default_factory=dict)
    created: float = field(default_factory=time.time)

class WhiteLabelManager:
    def __init__(self):
        self._brands: Dict[str, BrandConfig] = {}
        self._domain_map: Dict[str, str] = {}
        self._counter = 0

    @property
    def brand_count(self) -> int:
        return len(self._brands)

    def create(self, company: str, app_name: str, logo_url: str = "",
               primary_color: str = "#0088ff") -> BrandConfig:
        self._counter += 1
        bid = hashlib.sha256(f"brand:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        brand = BrandConfig(brand_id=bid, company=company, app_name=app_name,
                            logo_url=logo_url, primary_color=primary_color)
        self._brands[bid] = brand
        return brand

    def update(self, brand_id: str, **kwargs) -> bool:
        b = self._brands.get(brand_id)
        if not b:
            return False
        for k, v in kwargs.items():
            if hasattr(b, k):
                setattr(b, k, v)
        return True

    def set_domain(self, brand_id: str, domain: str) -> bool:
        b = self._brands.get(brand_id)
        if not b:
            return False
        b.custom_domain = domain
        self._domain_map[domain] = brand_id
        return True

    def get_by_domain(self, domain: str) -> Optional[BrandConfig]:
        bid = self._domain_map.get(domain)
        return self._brands.get(bid) if bid else None

    def toggle_feature(self, brand_id: str, feature: str, enabled: bool) -> bool:
        b = self._brands.get(brand_id)
        if not b:
            return False
        b.features_enabled[feature] = enabled
        return True

    def is_feature_enabled(self, brand_id: str, feature: str) -> bool:
        b = self._brands.get(brand_id)
        if not b:
            return False
        return b.features_enabled.get(feature, True)

    def get_brand(self, brand_id: str) -> Optional[BrandConfig]:
        return self._brands.get(brand_id)

    def delete(self, brand_id: str) -> bool:
        b = self._brands.get(brand_id)
        if b:
            if b.custom_domain:
                self._domain_map.pop(b.custom_domain, None)
            del self._brands[brand_id]
            return True
        return False

    def list_brands(self) -> List[BrandConfig]:
        return list(self._brands.values())

    def stats(self) -> dict:
        return {'brands': self.brand_count, 'domains': len(self._domain_map)}
