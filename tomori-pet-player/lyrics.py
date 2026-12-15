"""LRC 歌词：解析、清洗，以及从网易云公开接口按歌名抓取。"""
from __future__ import annotations

import difflib
import json
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass

_UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
    "Referer": "https://music.163.com/",
}

_TIME_RE = re.compile(r"\[(\d{1,3}):(\d{1,2})(?:[.:](\d{1,3}))?\]")
_META_RE = re.compile(r"^\[(ti|ar|al|by|offset|re|ve|length|tool|kana):(.*)\]$", re.I)
_CREDIT_RE = re.compile(
    r"^(作词|作曲|词曲|编曲|词|曲|制作人|制作|制作助理|制作统筹|制作棚|制作公司|"
    r"混音|混音师|混音棚|母带|母带工程师|母带棚|录音|录音师|录音棚|吉他|贝斯|鼓|鼓手|"
    r"键盘|钢琴|弦乐|弦乐编写|和声|和声编唱|和音|伴唱|合唱|人声编辑|声乐指导|"
    r"音乐总监|项目统筹|监制|出品|出品人|发行|发行公司|OP|SP|策划|统筹|营销|营销推广|推广|"
    r"特别鸣谢|鸣谢|美术|摄影|封面|专辑封面设计|封面设计|设计|PV|MV|视频|字幕|后期|调音|调校|"
    r"混音&调音|演唱|演唱者|原唱|翻唱|作词人|作曲人|词作者|曲作者|版权|厂牌|"
    r"制作人|编曲人|监制人|录音师|配唱|配唱制作人|配唱指导)\s*[:：]"
)
# lines that are only a bracketed name/tag, e.g. 【奇然】 or （和声）
_TAG_ONLY_RE = re.compile(r"^[【\[（(][^】\]）)]{1,24}[】\]）)]$")
# generic "role : name" credit lines (short prefix before a colon)
_GENERIC_CREDIT_RE = re.compile(r"^[^\s:：，。！？、]{1,16}\s*[:：]\s*\S")
# "歌曲名 - 歌手 (English Name)" style title lines
_TITLE_CREDIT_RE = re.compile(r"^.{1,24}\s[-–—]\s.{1,24}\([^)]*\)\s*$")


@dataclass
class LyricLine:
    time: float
    text: str


def parse_lrc(raw: str) -> list[LyricLine]:
    """Parse an LRC document into sorted, credit-free timed lines."""
    offset = 0.0
    out: list[LyricLine] = []
    for line in (raw or "").replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        s = line.strip()
        if not s:
            continue
        meta = _META_RE.match(s)
        if meta:
            if meta.group(1).lower() == "offset":
                try:
                    offset = float(meta.group(2)) / 1000.0
                except ValueError:
                    pass
            continue
        stamps = list(_TIME_RE.finditer(s))
        if not stamps:
            continue
        text = _TIME_RE.sub("", s).strip()
        if not text:
            continue
        if (_CREDIT_RE.match(text) or _TAG_ONLY_RE.match(text) or
                _GENERIC_CREDIT_RE.match(text) or _TITLE_CREDIT_RE.match(text)):
            continue
        for m in stamps:
            mm, ss, frac = m.group(1), m.group(2), m.group(3)
            t = int(mm) * 60 + int(ss)
            if frac:
                t += int(frac) / (10 ** len(frac))
            out.append(LyricLine(max(0.0, t - offset), text))
    out.sort(key=lambda item: item.time)
    dedup: list[LyricLine] = []
    for item in out:
        if dedup and abs(dedup[-1].time - item.time) < 0.001 and dedup[-1].text == item.text:
            continue
        dedup.append(item)
    return dedup


def _get_json(url: str, timeout: float = 15.0) -> dict:
    req = urllib.request.Request(url, headers=_UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def netease_search(query: str, limit: int = 10) -> list[dict]:
    q = urllib.parse.quote(query)
    urls = [
        f"https://music.163.com/api/cloudsearch/pc?s={q}&type=1&limit={limit}&offset=0",
        f"https://music.163.com/api/search/get/web?s={q}&type=1&limit={limit}&offset=0",
    ]
    data = None
    for url in urls:
        try:
            cand = _get_json(url)
        except Exception:
            continue
        if (cand.get("result") or {}).get("songs"):
            data = cand
            break
    songs = ((data or {}).get("result") or {}).get("songs") or []
    rows = []
    for idx, s in enumerate(songs):
        artists = s.get("artists") or s.get("ar") or []
        rows.append({
            "id": s.get("id"),
            "name": s.get("name") or "",
            "artists": " / ".join(a.get("name", "") for a in artists if a.get("name")),
            "duration": (s.get("duration") or s.get("dt") or 0) / 1000.0,
            "pop": float(s.get("pop") or 0),
            "rank": idx,
        })
    return rows


def netease_lyric(song_id: int) -> str:
    url = f"https://music.163.com/api/song/lyric?id={song_id}&lv=1&kv=1&tv=-1"
    data = _get_json(url)
    return (data.get("lrc") or {}).get("lyric") or ""


def normalize(text: str) -> str:
    return re.sub(r"[\W_]+", "", text or "", flags=re.UNICODE).lower()


_DECOR = re.compile(r"(?i)(hi-?res|hires|4k|2160p|1440p|1080p|60fps|official|live|mv)")
_DECOR_CN = [
    "无损音质封装", "Hi-Res无损音质", "无损音质", "无损", "音质", "封装",
    "修复版", "修复", "重制版", "重制", "官方", "超清", "高清", "现场版", "现场",
    "完整版", "字幕版", "中文字幕", "带字幕", "字幕", "试听", "完整", "版",
]


def _clean_part(text: str) -> str:
    s = re.sub(r"[【\[（(].*?[】\]）)]", " ", text or "")
    s = _DECOR.sub(" ", s)
    for word in _DECOR_CN:
        s = s.replace(word, " ")
    s = re.sub(r"[!！。.,，、~～]+$", "", s.strip())
    s = re.sub(r"^[!！。.,，、~～\s]+|[!！。.,，、~～\s]+$", "", s)
    s = re.sub(r"\s+", " ", s).strip(" -–—|｜·_")
    return s


def parse_title_artist(raw: str) -> tuple[str, str]:
    """Return (song title, artist guess) from a video title or filename."""
    t = (raw or "").strip()
    m = re.search(r"《([^》]{1,60})》", t)
    if m:
        return m.group(1).strip(), ""
    base = re.sub(r"[【\[（(].*?[】\]）)]", " ", t)
    base = _DECOR.sub(" ", base)
    for word in _DECOR_CN:
        base = base.replace(word, " ")
    base = re.sub(r"\s+", " ", base).strip(" -–—|｜·_")
    parts = [p.strip() for p in re.split(r"\s*[-–—|｜]\s*", base) if p.strip()]
    if len(parts) >= 2:
        left, right = parts[0], parts[-1]
        if len(left) >= 1 and 1 <= len(right) <= len(left) + 12:
            return _clean_part(right) or t, _clean_part(left)
    return _clean_part(base) or t, ""


def clean_title(title: str) -> str:
    """【4K】《歌名》（替换CD音频） → 歌名"""
    title_part, _ = parse_title_artist(title)
    return title_part or (title or "").strip()


def fetch_lyrics(title: str, artist: str = "", duration: float | None = None) -> dict | None:
    """Search NetEase for the song and return {'lrc', 'lines', 'match'} or None."""
    base = clean_title(title)
    queries = []
    if artist:
        queries.append(f"{base} {artist}")
    queries.append(base)
    pool: dict[int, dict] = {}
    for query in queries:
        try:
            for c in netease_search(query):
                pool.setdefault(c["id"], c)
        except Exception:
            continue

    scored: list[tuple[float, dict]] = []
    na = normalize(artist)
    nt = normalize(base)
    for order, c in enumerate(pool.values()):
        score = 0.0
        nc = normalize(c["name"])
        if nt and nt == nc:
            score += 50
        elif nt and (nt in nc or nc in nt):
            score += 30
        elif nt:
            score += 25 * difflib.SequenceMatcher(None, nt, nc).ratio()
        nca = normalize(c["artists"])
        if na and (na in nca or nca in na or any(p and p in na for p in nca.split("/")) or na in nc):
            score += 20
        if duration and c.get("duration"):
            diff = abs(c["duration"] - duration)
            score -= min(30.0, diff / 2.0)
            if diff <= 3:
                score += 10
        score += max(0.0, 8.0 - order * 1.2)
        score += (c.get("pop") or 0) / 100.0 * 4.0
        scored.append((score, c))
    scored.sort(key=lambda pair: -pair[0])
    for score, cand in scored[:6]:
        if score < 20:
            break
        try:
            raw = netease_lyric(cand["id"])
        except Exception:
            continue
        lines = parse_lrc(raw)
        if not lines:
            continue
        # Reject obviously broken timing (some uploads carry junk timestamps).
        if duration and lines[-1].time > duration * 1.6 + 30:
            continue
        return {"lrc": raw, "lines": lines, "match": cand}
    return None
