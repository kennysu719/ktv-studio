"""Shared utilities: ffmpeg/yt-dlp/demucs invocation, path helpers, logging."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, Iterable, Optional

LogFn = Callable[[str], None]


def _noop(_: str) -> None:
    pass


def find_executable(name: str) -> Optional[str]:
    exe = shutil.which(name)
    if exe:
        return exe
    if sys.platform == "win32" and not name.lower().endswith(".exe"):
        return shutil.which(name + ".exe")
    return None


def require_ffmpeg() -> str:
    exe = find_executable("ffmpeg")
    if not exe:
        raise RuntimeError(
            "找不到 ffmpeg。請安裝 ffmpeg 並加入 PATH（https://ffmpeg.org/download.html）。"
        )
    return exe


def require_ffprobe() -> str:
    exe = find_executable("ffprobe")
    if not exe:
        raise RuntimeError("找不到 ffprobe（通常隨 ffmpeg 一起安裝）。")
    return exe


def safe_filename(name: str) -> str:
    bad = '<>:"/\\|?*\n\r\t'
    cleaned = "".join("_" if c in bad else c for c in name).strip().rstrip(".")
    return cleaned or "output"


def run_stream(
    cmd: list[str],
    log: LogFn = _noop,
    cwd: Optional[str] = None,
    check: bool = True,
) -> int:
    log("$ " + " ".join(_quote(c) for c in cmd))
    creationflags = 0
    if sys.platform == "win32":
        creationflags = 0x08000000  # CREATE_NO_WINDOW
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=cwd,
        creationflags=creationflags,
    )
    assert proc.stdout is not None
    for line in proc.stdout:
        log(line.rstrip())
    rc = proc.wait()
    if check and rc != 0:
        raise RuntimeError(f"指令失敗 (rc={rc}): {cmd[0]}")
    return rc


def _quote(s: str) -> str:
    if " " in s or '"' in s:
        return '"' + s.replace('"', '\\"') + '"'
    return s


def ensure_dir(p: str | os.PathLike) -> Path:
    path = Path(p)
    path.mkdir(parents=True, exist_ok=True)
    return path


def iter_media_files(paths: Iterable[str], audio_only: bool = False) -> list[Path]:
    audio_ext = {".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg", ".wma", ".opus"}
    video_ext = {".mp4", ".mkv", ".mov", ".avi", ".webm", ".flv", ".wmv", ".ts", ".m4v"}
    exts = audio_ext if audio_only else (audio_ext | video_ext)
    out: list[Path] = []
    for p in paths:
        path = Path(p)
        if path.is_dir():
            for f in path.rglob("*"):
                if f.is_file() and f.suffix.lower() in exts:
                    out.append(f)
        elif path.is_file() and path.suffix.lower() in exts:
            out.append(path)
    return out
