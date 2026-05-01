"""AI vocal/accompaniment separation using Demucs."""
from __future__ import annotations

import sys
from pathlib import Path

from .utils import LogFn, ensure_dir, run_stream, _noop


DEFAULT_MODEL = "htdemucs"


def separate(
    input_audio: str | Path,
    out_dir: str | Path,
    model: str = DEFAULT_MODEL,
    log: LogFn = _noop,
) -> tuple[Path, Path]:
    """Run Demucs on a file. Returns (vocals_path, accompaniment_path).

    Demucs writes to: {out_dir}/{model}/{stem_name}/{vocals,no_vocals}.wav
    We use --two-stems=vocals to get just vocals + no_vocals.
    """
    input_audio = Path(input_audio).resolve()
    out_dir = ensure_dir(out_dir)

    cmd = [
        sys.executable, "-m", "demucs.separate",
        "-n", model,
        "--two-stems", "vocals",
        "--mp3", "--mp3-bitrate", "320",
        "-o", str(out_dir),
        str(input_audio),
    ]
    run_stream(cmd, log=log)

    stem = input_audio.stem
    base = Path(out_dir) / model / stem
    vocals = base / "vocals.mp3"
    accomp = base / "no_vocals.mp3"
    if not vocals.exists() or not accomp.exists():
        raise RuntimeError(f"Demucs 輸出檔案不存在於 {base}")
    return vocals, accomp
