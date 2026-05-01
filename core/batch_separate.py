"""Batch audio separation: input audio files -> vocals + accompaniment in chosen format."""
from __future__ import annotations

from pathlib import Path

from .separator import separate
from .utils import LogFn, _noop, ensure_dir, require_ffmpeg, run_stream, safe_filename


def _convert_wav(src: Path, dst: Path, fmt: str, log: LogFn) -> Path:
    ffmpeg = require_ffmpeg()
    args = [ffmpeg, "-y", "-i", str(src)]
    f = fmt.lower()
    if f == "mp3":
        args += ["-c:a", "libmp3lame", "-b:a", "320k"]
    elif f == "flac":
        args += ["-c:a", "flac"]
    elif f == "wav":
        args += ["-c:a", "pcm_s16le"]
    else:
        raise ValueError(f"不支援的格式：{fmt}")
    args += [str(dst)]
    run_stream(args, log=log)
    return dst


def separate_one(
    audio: str | Path,
    out_dir: str | Path,
    fmt: str = "mp3",
    log: LogFn = _noop,
) -> tuple[Path, Path]:
    audio = Path(audio)
    out_dir = ensure_dir(out_dir)
    vocals_wav, accomp_wav = separate(audio, Path(out_dir) / "_work", log=log)
    stem = safe_filename(audio.stem)
    vocals_out = Path(out_dir) / f"{stem}.vocals.{fmt}"
    accomp_out = Path(out_dir) / f"{stem}.instrumental.{fmt}"
    _convert_wav(vocals_wav, vocals_out, fmt, log)
    _convert_wav(accomp_wav, accomp_out, fmt, log)
    return vocals_out, accomp_out
