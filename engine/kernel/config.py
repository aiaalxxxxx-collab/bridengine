"""
BOSS 5: CONFIG — engine.toml + CLI args.
"""
import argparse, json, os, copy
from typing import Any, Dict, Optional

DEFAULT_CONFIG = {
    "engine": {"name": "BridEngine", "version": "0.1.0", "mode": "messenger", "dev": False, "profile": False},
    "kernel": {"ui_fps": 60, "bg_fps": 1, "max_tasks": 10000, "event_queue_size": 65536},
    "render": {"backend": "sdl2_opengl", "width": 1280, "height": 720, "fullscreen": False, "vsync": True, "dpi_aware": True, "theme": "dark"},
    "net": {"port": 9117, "mesh_enabled": True, "dht_enabled": True, "transports": ["tcp", "ble", "wifi_direct"], "max_peers": 256, "heartbeat_interval": 30},
    "crypto": {"algorithm": "x25519", "cipher": "chacha20-poly1305", "key_rotation_interval": 86400, "sealed_sender": True},
    "data": {"db_path": "data/bridengine.db", "wal_mode": True, "cache_size_mb": 64, "fts_enabled": True},
    "media": {"audio_codec": "opus", "audio_bitrate": 16000, "video_codec": "vp8", "denoise": True, "vad": True},
    "web": {"user_agent": "BridBrowser/0.1", "js_enabled": True, "max_connections_per_host": 6, "cache_size_mb": 256},
    "ai": {"enabled": False, "ollama_url": "http://localhost:11434", "whisper_model": "base", "smart_reply": False},
}


class EngineConfig:
    def __init__(self):
        self._config = copy.deepcopy(DEFAULT_CONFIG)

    def load_toml(self, path: str = "engine.toml") -> bool:
        if not os.path.exists(path):
            return False
        try:
            try:
                import tomllib
                with open(path, "rb") as f:
                    data = tomllib.load(f)
            except ImportError:
                try:
                    import tomli
                    with open(path, "rb") as f:
                        data = tomli.load(f)
                except ImportError:
                    return False
            self._merge(self._config, data)
            return True
        except Exception:
            return False

    def load_json(self, path: str) -> bool:
        if not os.path.exists(path):
            return False
        try:
            with open(path) as f:
                self._merge(self._config, json.load(f))
            return True
        except Exception:
            return False

    def parse_cli(self, args=None):
        p = argparse.ArgumentParser(description="BridEngine")
        p.add_argument("--mode", choices=["messenger", "browser"], default=None)
        p.add_argument("--dev", action="store_true", default=None)
        p.add_argument("--profile", action="store_true", default=None)
        p.add_argument("--port", type=int, default=None)
        p.add_argument("--theme", default=None)
        p.add_argument("--config", type=str, default=None)
        a = p.parse_args(args or [])
        if a.config:
            self.load_toml(a.config) if a.config.endswith(".toml") else self.load_json(a.config)
        if a.mode: self._config["engine"]["mode"] = a.mode
        if a.dev: self._config["engine"]["dev"] = True
        if a.profile: self._config["engine"]["profile"] = True
        if a.port: self._config["net"]["port"] = a.port
        if a.theme: self._config["render"]["theme"] = a.theme

    def get(self, section: str, key: str = None, default: Any = None) -> Any:
        s = self._config.get(section, {})
        return s if key is None else s.get(key, default)

    def set(self, section: str, key: str, value: Any):
        self._config.setdefault(section, {})[key] = value

    def _merge(self, base, override):
        for k, v in override.items():
            if k in base and isinstance(base[k], dict) and isinstance(v, dict):
                self._merge(base[k], v)
            else:
                base[k] = v

    @property
    def mode(self): return self._config["engine"]["mode"]
    @property
    def is_dev(self): return self._config["engine"].get("dev", False)
    @property
    def is_browser_mode(self): return self.mode == "browser"
    @property
    def is_messenger_mode(self): return self.mode == "messenger"
    def dump(self): return self._config.copy()
