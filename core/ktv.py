"""KTV MKV builder: mux video + dual audio tracks (guide vocal / instrumental)."""
from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Optional

from .downloader import download_video
from .separator import separate
from .utils import (
    LogFn,
    _noop,
    ensure_dir,
    require_ffmpeg,
    run_stream,
    safe_filename,
)


def extract_audio(video: Path, out_wav: Path, log: LogFn = _noop) -> Path:
    ffmpeg = require_ffmpeg()
    cmd = [
        ffmpeg, "-y", "-i", str(video),
        "-vn", "-ac", "2", "-ar", "44100",
        "-c:a", "pcm_s16le",
        str(out_wav),
    ]
    run_stream(cmd, log=log)
    return out_wav


def mux_ktv_mkv(
    video: Path,
    vocals: Path,
    accompaniment: Path,
    out_mkv: Path,
    log: LogFn = _noop,
    audio_bitrate: str = "256k",
) -> Path:
    """Build an MKV containing:
        - video stream (copy)
        - track 1: guide vocal (人聲導唱) = original mix-like (vocals + instrumental remix)
                   We use the original audio for naturalness.
        - track 2: instrumental only (伴唱)
    Track titles are set so KTV-style players can switch tracks.
    """
    ffmpeg = require_ffmpeg()
    out_mkv.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg, "-y",
        "-i", str(video),           # 0: video (and original audio)
        "-i", str(accompaniment),   # 1: instrumental
        "-i", str(vocals),          # 2: vocals (unused mapping target, kept for future)
        "-map", "0:v:0",
        "-map", "1:a:0",            # track #1 (default) = instrumental 伴唱
        "-map", "0:a:0",            # track #2 = guide vocal 導唱 (original)
        "-c:v", "copy",
        "-c:a:0", "aac", "-b:a:0", audio_bitrate,
        "-c:a:1", "aac", "-b:a:1", audio_bitrate,
        "-metadata:s:a:0", "title=伴唱 Instrumental",
        "-metadata:s:a:0", "language=chi",
        "-metadata:s:a:1", "title=導唱 Guide Vocal",
        "-metadata:s:a:1", "language=chi",
        "-disposition:a:0", "default",
        "-disposition:a:1", "0",
        str(out_mkv),
    ]
    run_stream(cmd, log=log)
    return out_mkv


def youtube_to_ktv(
    url: str,
    out_dir: str | Path,
    workdir: Optional[str | Path] = None,
    max_height: int = 1080,
    log: LogFn = _noop,
) -> Path:
    out_dir = ensure_dir(out_dir)
    work_ctx = tempfile.TemporaryDirectory(prefix="ktv_") if workdir is None else None
    work = Path(workdir) if workdir else Path(work_ctx.name)  # type: ignore[union-attr]
    try:
        log(f"[1/4] 下載 YouTube 影片：{url}")
        video = download_video(url, work, max_height=max_height, log=log)

        log("[2/4] 抽取音訊")
        wav = work / "audio.wav"
        extract_audio(video, wav, log=log)

        log("[3/4] AI 人聲分離（Demucs）")
        sep_dir = work / "sep"
        vocals, accomp = separate(wav, sep_dir, log=log)

        log("[4/4] 合成 KTV MKV（雙音軌）")
        out_mkv = Path(out_dir) / (safe_filename(video.stem) + ".KTV.mkv")
        mux_ktv_mkv(video, vocals, accomp, out_mkv, log=log)
        log(f"完成：{out_mkv}")
        return out_mkv
    finally:
        if work_ctx is not None:
            work_ctx.cleanup()


def local_to_ktv(
    media: str | Path,
    out_dir: str | Path,
    workdir: Optional[str | Path] = None,
    log: LogFn = _noop,
) -> Path:
    """Convert a local audio/video file to KTV MKV. For audio-only inputs we
    still produce an MKV (with a black video stream would be wasteful), so
    audio-only inputs produce just an MKA — but per the user's spec we keep
    MKV. We embed a tiny still-image video if audio-only."""
    media = Path(media)
    out_dir = ensure_dir(out_dir)
    work_ctx = tempfile.TemporaryDirectory(prefix="ktv_local_") if workdir is None else None
    work = Path(workdir) if workdir else Path(work_ctx.name)  # type: ignore[union-attr]
    try:
        ffmpeg = require_ffmpeg()
        is_audio = media.suffix.lower() in {".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg", ".wma", ".opus"}

        if is_audio:
            video = work / "_still.mp4"
            cmd = [
                ffmpeg, "-y",
                "-f", "lavfi", "-i", "color=c=black:s=1280x720:r=2",
                "-i", str(media),
                "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "256k",
                "-shortest",
                str(video),
            ]
            run_stream(cmd, log=log)
        else:
            video = media

        log("抽取音訊")
        wav = work / "audio.wav"
        extract_audio(video, wav, log=log)

        log("AI 人聲分離（Demucs）")
        vocals, accomp = separate(wav, work / "sep", log=log)

        out_mkv = Path(out_dir) / (safe_filename(media.stem) + ".KTV.mkv")
        log("合成 KTV MKV")
        mux_ktv_mkv(video, vocals, accomp, out_mkv, log=log)
        log(f"完成：{out_mkv}")
        return out_mkv
    finally:
        if work_ctx is not None:
            work_ctx.cleanup()
