"""Persistent app settings (default output folder, etc)."""
from __future__ import annotations

import json
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent.parent / "settings.json"
DEFAULT_OUT = r"D:\Kenny\Videos\KTV_Output"

_defaults = {"default_out_dir": DEFAULT_OUT}


def load() -> dict:
    if CONFIG_PATH.exists():
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            return {**_defaults, **data}
        except Exception:
            pass
    return dict(_defaults)


def save(cfg: dict) -> None:
    CONFIG_PATH.write_text(
        json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def get_default_out() -> str:
    return load().get("default_out_dir", DEFAULT_OUT)


def set_default_out(path: str) -> None:
    cfg = load()
    cfg["default_out_dir"] = path
    save(cfg)


def sub(kind: str) -> str:
    """Return the appropriate subfolder under default out: KTV / MP3 / MP4 / Separated."""
    base = Path(get_default_out())
    p = base / kind
    p.mkdir(parents=True, exist_ok=True)
    return str(p)
