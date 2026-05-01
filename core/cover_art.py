"""Replace MP3 embedded cover with the real album artwork from iTunes Search API.

iTunes Search is free, requires no auth, and exposes high-resolution artwork
URLs (we upscale 100x100 → 1000x1000 by URL substitution).
"""
from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable, Optional

from mutagen.id3 import APIC, ID3, ID3NoHeaderError, TALB
from mutagen.mp3 import MP3

LogFn = Callable[[str], None]


def _noop(_: str) -> None:
    pass


def _http_get(url: str, timeout: float = 8.0) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "KTVStudio/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def itunes_lookup(artist: str, title: str, log: LogFn = _noop) -> Optional[dict]:
    """Return the best-matching iTunes track dict, or None."""
    title_clean = _strip_noise(title)
    artist_clean = _strip_noise(artist)
    queries = [
        f"{artist_clean} {title_clean}",
        title_clean,
        f"{artist_clean} {title_clean.split()[0]}" if title_clean.split() else artist_clean,
    ]
    seen = set()
    for q in queries:
        q = q.strip()
        if not q or q in seen:
            continue
        seen.add(q)
        params = urllib.parse.urlencode({
            "term": q, "entity": "song", "limit": 5, "country": "tw",
        })
        url = f"https://itunes.apple.com/search?{params}"
        try:
            data = json.loads(_http_get(url))
        except Exception as e:
            log(f"iTunes 查詢失敗：{e}")
            continue
        results = data.get("results", [])
        if not results:
            continue
        # Pick best by simple score: title contains query title
        best = _best_match(results, artist_clean, title_clean)
        if best:
            log(f"iTunes 命中：{best.get('artistName')} - {best.get('trackName')} "
                f"(專輯：{best.get('collectionName')})")
            return best
    return None


def _strip_noise(s: str) -> str:
    if not s:
        return ""
    # Remove common YouTube clutter
    patterns = [
        r"\([^)]*(official|mv|music\s*video|audio|lyric|hd|4k|live)[^)]*\)",
        r"\[[^\]]*(official|mv|music\s*video|audio|lyric|hd|4k|live)[^\]]*\]",
        r"【[^】]*(official|mv|music\s*video|audio|lyric|hd|4k|live)[^】]*】",
        r"\bofficial\s*(music\s*)?video\b",
        r"\bmv\b", r"\bhd\b", r"\b4k\b",
    ]
    out = s
    for p in patterns:
        out = re.sub(p, "", out, flags=re.IGNORECASE)
    out = re.sub(r"\s+", " ", out).strip(" -—–·|/")
    return out


def _best_match(results: list[dict], artist: str, title: str) -> Optional[dict]:
    a_low = artist.lower()
    t_low = title.lower()
    scored: list[tuple[int, dict]] = []
    for r in results:
        score = 0
        rname = (r.get("artistName") or "").lower()
        tname = (r.get("trackName") or "").lower()
        if a_low and (a_low in rname or rname in a_low):
            score += 3
        if t_low and (t_low in tname or tname in t_low):
            score += 4
        if r.get("artworkUrl100"):
            score += 1
        scored.append((score, r))
    scored.sort(key=lambda x: -x[0])
    if scored and scored[0][0] >= 4:
        return scored[0][1]
    return scored[0][1] if scored else None


def _hires_artwork(track: dict) -> Optional[str]:
    url = track.get("artworkUrl100") or track.get("artworkUrl60")
    if not url:
        return None
    return re.sub(r"/\d+x\d+(bb)?\.(jpg|jpeg|png)",
                  "/1000x1000bb.jpg", url, count=1)


def replace_cover(mp3_path: Path | str, log: LogFn = _noop) -> bool:
    """Look up the real album art and replace the embedded picture in the MP3.

    Returns True if cover was replaced, False otherwise.
    """
    mp3_path = Path(mp3_path)
    if not mp3_path.exists() or mp3_path.suffix.lower() != ".mp3":
        return False
    try:
        audio = MP3(mp3_path, ID3=ID3)
    except Exception as e:
        log(f"無法讀取 MP3：{e}")
        return False
    try:
        tags = audio.tags or ID3()
    except ID3NoHeaderError:
        tags = ID3()

    artist = _frame_text(tags, "TPE1")
    title = _frame_text(tags, "TIT2")
    if not artist and not title:
        log("MP3 沒有標題/演出者標籤，跳過封面替換")
        return False
    log(f"查詢專輯封面：{artist} - {title}")

    track = itunes_lookup(artist, title, log=log)
    if not track:
        log("iTunes 找不到符合的專輯，保留原封面")
        return False
    art_url = _hires_artwork(track)
    if not art_url:
        return False
    try:
        data = _http_get(art_url, timeout=15)
    except Exception as e:
        log(f"下載專輯封面失敗：{e}")
        return False

    # Replace APIC and album name
    tags.delall("APIC")
    tags.add(APIC(encoding=3, mime="image/jpeg", type=3,
                  desc="Cover", data=data))
    album = track.get("collectionName")
    if album:
        tags.delall("TALB")
        tags.add(TALB(encoding=3, text=album))
    tags.save(mp3_path, v2_version=3)
    log(f"已套用 iTunes 專輯封面（{len(data)//1024} KB）")
    return True


def _frame_text(tags: ID3, key: str) -> str:
    f = tags.get(key)
    if f is None:
        return ""
    try:
        return str(f.text[0]) if f.text else ""
    except Exception:
        return str(f)
