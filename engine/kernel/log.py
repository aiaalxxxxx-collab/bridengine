"""
BOSS 5: LOG — Structured JSON logging + colored console + per-module level.
"""
import logging, sys, json, time
from typing import Optional, Dict

COLORS = {"DEBUG":"\033[36m","INFO":"\033[32m","WARNING":"\033[33m","ERROR":"\033[31m","CRITICAL":"\033[35m","RESET":"\033[0m"}


class ColorFormatter(logging.Formatter):
    def format(self, record):
        c = COLORS.get(record.levelname, "")
        r = COLORS["RESET"]
        ts = time.strftime("%H:%M:%S", time.localtime(record.created))
        ms = int((record.created % 1) * 1000)
        mod = record.name.replace("bridengine.", "")
        return f"{c}[{ts}.{ms:03d}] [{record.levelname:7s}] [{mod:20s}] {record.getMessage()}{r}"


class JSONFormatter(logging.Formatter):
    def format(self, record):
        entry = {"ts": record.created, "level": record.levelname, "module": record.name, "msg": record.getMessage()}
        if record.exc_info and record.exc_info[0]:
            entry["exc"] = str(record.exc_info[1])
        return json.dumps(entry, ensure_ascii=False)


_module_levels: Dict[str, int] = {}

def set_module_level(module: str, level: str):
    _module_levels[module] = getattr(logging, level.upper(), logging.INFO)
    logging.getLogger(f"bridengine.{module}").setLevel(_module_levels[module])

def setup_logging(console_level: str = "INFO", file_path: Optional[str] = None, json_console: bool = False):
    root = logging.getLogger("bridengine")
    root.setLevel(logging.DEBUG)
    root.handlers.clear()
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(getattr(logging, console_level.upper(), logging.INFO))
    ch.setFormatter(JSONFormatter() if json_console else ColorFormatter())
    root.addHandler(ch)
    if file_path:
        import os; os.makedirs(os.path.dirname(file_path) or ".", exist_ok=True)
        fh = logging.FileHandler(file_path, encoding="utf-8")
        fh.setLevel(logging.DEBUG)
        fh.setFormatter(JSONFormatter())
        root.addHandler(fh)

def get_logger(module_name: str) -> logging.Logger:
    logger = logging.getLogger(f"bridengine.{module_name}")
    if module_name in _module_levels:
        logger.setLevel(_module_levels[module_name])
    return logger
