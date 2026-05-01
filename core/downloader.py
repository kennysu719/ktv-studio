"""YouTube downloading with yt-dlp."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from .utils import LogFn, ensure_dir, find_executable, require_ffmpeg, run_stream, _noop


def _ytdlp_cmd() -> list[str]:
    exe = find_executable("yt-dlp")
    if exe:
        return [exe]
    import sys
    return [sys.executable, "-m", "yt_dlp"]


def download_video(
    url: str,
    out_dir: str | Path,
    max_height: int = 1080,
    log: LogFn = _noop,
) -> Path:
    """Download best video+audio up to max_height, merged to MP4. Return file path."""
    out_dir = ensure_dir(out_dir)
    require_ffmpeg()
    out_tmpl = str(Path(out_dir) / "%(title)s [%(id)s].%(ext)s")
    cmd = _ytdlp_cmd() + [
        "-f",
        f"bestvideo[height<={max_height}][ext=mp4]+bestaudio[ext=m4a]/"
        f"bestvideo[height<={max_height}]+bestaudio/best[height<={max_height}]",
        "--merge-output-format", "mp4",
        "--no-playlist",
        "--print", "after_move:filepath",
        "--no-simulate",
        "-o", out_tmpl,
        url,
    ]
    captured: list[str] = []

    def _cap(line: str) -> None:
        captured.append(line)
        log(line)

    run_stream(cmd, log=_cap)
    for line in reversed(captured):
        line = line.strip()
        if line and Path(line).exists():
            return Path(line)
    # Fallback: latest mp4 in out_dir
    files = sorted(Path(out_dir).glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
    if files:
        return files[0]
    raise RuntimeError("yt-dlp 完成但找不到輸出檔案")


def download_audio(
    url: str,
    out_dir: str | Path,
    fmt: str = "mp3",
    bitrate_kbps: int = 320,
    log: LogFn = _noop,
) -> Path:
    out_dir = ensure_dir(out_dir)
    require_ffmpeg()
    out_tmpl = str(Path(out_dir) / "%(title)s [%(id)s].%(ext)s")
    cmd = _ytdlp_cmd() + [
        "-f", "bestaudio/best",
        "--no-playlist",
        "-x", "--audio-format", fmt,
        "--audio-quality", f"{bitrate_kbps}K",
        # ── 寫入 ID3 標籤、嵌入封面、抓取章節 ─────────────────
        "--embed-metadata",
        "--embed-thumbnail",
        "--add-metadata",
        "--convert-thumbnails", "jpg",
        # 嘗試從標題萃取 "歌手 - 歌名"、"歌手【歌名】"、"歌手「歌名」" 等樣式
        "--parse-metadata", "%(title)s:%(meta_title)s",
        "--parse-metadata", "%(uploader,creator)s:%(meta_artist)s",
        "--parse-metadata", r"title:(?P<meta_artist>.+?) ?[-‐–—] ?(?P<meta_title>.+)",
        "--parse-metadata", r"title:(?P<meta_artist>.+?) ?【(?P<meta_title>[^】]+)】",
        "--parse-metadata", r"title:(?P<meta_artist>.+?) ?「(?P<meta_title>[^」]+)」",
        "--parse-metadata", "%(uploader)s:%(meta_album_artist)s",
        "--parse-metadata", "%(upload_date>%Y)s:%(meta_date)s",
        "--print", "after_move:filepath",
        "--no-simulate",
        "-o", out_tmpl,
        url,
    ]
    captured: list[str] = []

    def _cap(line: str) -> None:
        captured.append(line)
        log(line)

    run_stream(cmd, log=_cap)
    result: Optional[Path] = None
    for line in reversed(captured):
        line = line.strip()
        if line and Path(line).exists():
            result = Path(line)
            break
    if result is None:
        files = sorted(Path(out_dir).glob(f"*.{fmt}"),
                       key=lambda p: p.stat().st_mtime, reverse=True)
        if files:
            result = files[0]
    if result is None:
        raise RuntimeError("yt-dlp 完成但找不到輸出檔案")

    # Replace embedded cover with real album art (MP3 only)
    if fmt == "mp3":
        try:
            from . import cover_art
            cover_art.replace_cover(result, log=log)
        except Exception as e:
            log(f"封面替換失敗（保留 YouTube 縮圖）：{e}")
        try:
            result = _rename_by_tags(result, log=log)
        except Exception as e:
            log(f"重新命名失敗：{e}")
    return result


def _rename_by_tags(mp3_path: Path, log: LogFn = _noop) -> Path:
    """Rename MP3 to '<artist> - <title>.mp3' based on its ID3 tags."""
    from mutagen.id3 import ID3, ID3NoHeaderError
    from .utils import safe_filename

    try:
        tags = ID3(mp3_path)
    except ID3NoHeaderError:
        return mp3_path

    def _t(k: str) -> str:
        f = tags.get(k)
        if f and getattr(f, "text", None):
            return str(f.text[0])
        return ""

    artist = _t("TPE1").strip()
    title = _t("TIT2").strip()
    if not artist or not title:
        return mp3_path

    new_name = safe_filename(f"{artist} - {title}") + ".mp3"
    new_path = mp3_path.with_name(new_name)
    if new_path.resolve() == mp3_path.resolve():
        return mp3_path
    # Avoid overwrite: append numeric suffix if needed
    n = 1
    while new_path.exists():
        new_path = mp3_path.with_name(
            safe_filename(f"{artist} - {title} ({n})") + ".mp3"
        )
        n += 1
    mp3_path.rename(new_path)
    log(f"重新命名：{new_path.name}")
    return new_path


def download_mp4(
    url: str,
    out_dir: str | Path,
    max_height: int = 1080,
    log: LogFn = _noop,
) -> Path:
    return download_video(url, out_dir, max_height=max_height, log=log)
