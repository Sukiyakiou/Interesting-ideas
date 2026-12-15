"""曲库：目录结构、导入（本地文件 / 视频链接）、能量包络、歌词。"""
from __future__ import annotations

import array
import json
import math
import re
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

import lyrics as lyr

HERE = Path(__file__).resolve().parent
LIB_DIR = HERE / "library"
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_AUDIO_KEEP = {".m4a", ".mp3", ".flac", ".wav"}


def run(cmd: list[str], log=None, check: bool = True, timeout: int | None = None) -> subprocess.CompletedProcess:
    if log:
        log("$ " + " ".join(str(c) for c in cmd[:6]) + (" …" if len(cmd) > 6 else ""))
    proc = subprocess.run(
        [str(c) for c in cmd],
        capture_output=True,
        timeout=timeout,
        creationflags=_NO_WINDOW,
    )
    if check and proc.returncode != 0:
        err = proc.stderr.decode("utf-8", errors="replace").strip().splitlines()
        raise RuntimeError((err[-1] if err else f"exit {proc.returncode}"))
    return proc


def slugify(name: str) -> str:
    s = re.sub(r'[\\/:*?"<>|]+', " ", name or "")
    s = re.sub(r"\s+", " ", s).strip(" .")
    return s[:60] or "song"


def _unique_dir(name: str) -> Path:
    LIB_DIR.mkdir(parents=True, exist_ok=True)
    base = slugify(name)
    cand = LIB_DIR / base
    i = 2
    while cand.exists():
        cand = LIB_DIR / f"{base} {i}"
        i += 1
    return cand


def ffprobe_duration(path: Path) -> float:
    proc = run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        check=False,
        timeout=60,
    )
    try:
        return float(proc.stdout.decode("utf-8", errors="replace").strip().splitlines()[0])
    except Exception:
        return 0.0


def make_envelope(audio_path: Path, out_path: Path, fps: int = 20) -> None:
    """Write a 0–1 loudness curve (20 fps) used for the singing mouth."""
    proc = run(
        ["ffmpeg", "-v", "error", "-i", str(audio_path), "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
        timeout=300,
    )
    raw = proc.stdout
    samples = array.array("h")
    samples.frombytes(raw[: len(raw) // 2 * 2])
    hop = 8000 // fps
    vals = []
    for i in range(0, len(samples) - hop + 1, hop):
        seg = samples[i:i + hop]
        vals.append(math.sqrt(sum(v * v for v in seg) / hop))
    if not vals:
        vals = [0.0]
    ordered = sorted(vals)
    peak = ordered[int(len(ordered) * 0.95)] or ordered[-1] or 1.0
    norm = [round(min(1.0, v / peak), 3) for v in vals]
    out_path.write_text(json.dumps({"fps": fps, "values": norm}), encoding="utf-8")


def load_songs() -> list[dict]:
    songs = []
    if not LIB_DIR.exists():
        return songs
    for meta_path in sorted(LIB_DIR.glob("*/meta.json")):
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        folder = meta_path.parent
        audio = folder / meta.get("audio", "")
        if not audio.is_file():
            continue
        meta["folder"] = str(folder)
        meta["audio_path"] = str(audio)
        meta["lrc_path"] = str(folder / meta["lrc"]) if meta.get("lrc") else ""
        meta["env_path"] = str(folder / meta.get("env", "env.json"))
        songs.append(meta)
    songs.sort(key=lambda m: m.get("added", 0))
    return songs


def load_envelope(song: dict) -> dict:
    path = Path(song["env_path"])
    if not path.is_file():
        try:
            make_envelope(Path(song["audio_path"]), path)
        except Exception:
            return {"fps": 20, "values": []}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {"fps": 20, "values": []}


def load_lrc(song: dict) -> list[lyr.LyricLine]:
    path = song.get("lrc_path") or ""
    if not path or not Path(path).is_file():
        return []
    try:
        lines = lyr.parse_lrc(Path(path).read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return []
    off = float(song.get("lrc_offset") or 0.0)
    if off:
        for line in lines:
            line.time = max(0.0, line.time + off)
    return lines


def add_song_from_file(
    src: str | Path,
    title: str | None = None,
    artist: str = "",
    source: str = "",
    duration: float | None = None,
    log=None,
) -> dict:
    """Copy/transcode one audio/video file into the library and fetch its lyrics."""
    src = Path(src)
    if not src.is_file():
        raise FileNotFoundError(f"找不到文件：{src}")
    title = (title or "").strip() or src.stem
    folder = _unique_dir(lyr.clean_title(title))
    folder.mkdir(parents=True, exist_ok=True)

    ext = src.suffix.lower()
    if ext in _AUDIO_KEEP:
        target = folder / f"song{ext}"
        if log:
            log(f"复制音频：{src.name}")
        shutil.copyfile(src, target)
    else:
        target = folder / "song.m4a"
        if log:
            log("转码为 AAC 256k …")
        run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-vn", "-c:a", "aac", "-b:a", "256k", str(target)],
            log=log, timeout=1800)

    if not duration:
        duration = ffprobe_duration(target)

    lrc_name = ""
    if log:
        log(f"搜索歌词：{lyr.clean_title(title)}")
    try:
        found = lyr.fetch_lyrics(title, artist, duration)
    except Exception:
        found = None
    if found:
        (folder / "song.lrc").write_text(found["lrc"], encoding="utf-8")
        lrc_name = "song.lrc"
        if log:
            log(f"歌词命中：{found['match']['name']} — {found['match']['artists']}")
    elif log:
        log("没有匹配到歌词（可手动放一个 song.lrc）")

    if log:
        log("分析音量包络 …")
    make_envelope(target, folder / "env.json")

    meta = {
        "title": title,
        "artist": artist,
        "duration": round(float(duration or 0), 2),
        "audio": target.name,
        "lrc": lrc_name,
        "env": "env.json",
        "source": source,
        "added": time.time(),
    }
    (folder / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    loaded = dict(meta)
    loaded.update({
        "folder": str(folder),
        "audio_path": str(target),
        "lrc_path": str(folder / lrc_name) if lrc_name else "",
        "env_path": str(folder / "env.json"),
    })
    return loaded


def add_from_url(url: str, log=None, title_override: str | None = None,
                 artist_override: str | None = None, duration_hint: float | None = None) -> dict:
    """Pull a song from a video page with yt-dlp, then add it to the library."""
    url = url.strip()
    if log:
        log("读取视频信息 …")
    info_proc = run(["yt-dlp", "--no-playlist", "--no-warnings", "-J", url], check=False, timeout=180)
    if info_proc.returncode != 0:
        err = info_proc.stderr.decode("utf-8", errors="replace").strip().splitlines()
        raise RuntimeError("yt-dlp 读取失败：" + (err[-1] if err else "未知错误"))
    info = json.loads(info_proc.stdout.decode("utf-8", errors="replace"))
    raw_title = info.get("title") or "未命名"
    parsed_title, artist_guess = lyr.parse_title_artist(raw_title)
    title = (title_override or parsed_title or raw_title).strip()
    artist = artist_override if artist_override is not None else (artist_guess or info.get("artist") or info.get("uploader") or "")
    duration = duration_hint or float(info.get("duration") or 0) or None

    tmp_dir = HERE / f".import_{uuid.uuid4().hex[:8]}"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    try:
        if log:
            log(f"下载音频：{title}")
        run(["yt-dlp", "--no-playlist", "--no-warnings", "-f", "bestaudio/best", "--no-part",
             "-o", str(tmp_dir / "source.%(ext)s"), url], log=log, timeout=3600)
        files = [p for p in tmp_dir.iterdir() if p.is_file() and p.name.startswith("source.")]
        if not files:
            raise RuntimeError("下载完成但没有找到音频文件")
        return add_song_from_file(files[0], title=title, artist=artist, source=url, duration=duration, log=log)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ---------------- 搜歌导入：网易云拿歌名/歌手/时长，B 站拿音频 ----------------

def bilibili_search(keyword: str, limit: int = 10) -> list[dict]:
    import html as html_lib
    import http.cookiejar
    import json as json_lib
    import re as re_lib
    import urllib.parse
    import urllib.request

    ua = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36",
          "Referer": "https://www.bilibili.com/"}
    try:
        jar = http.cookiejar.CookieJar()
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
        opener.open(urllib.request.Request("https://www.bilibili.com/", headers=ua), timeout=15).read(2048)
        url = ("https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword="
               + urllib.parse.quote(keyword) + "&page=1")
        data = json_lib.loads(opener.open(urllib.request.Request(url, headers=ua), timeout=15).read().decode("utf-8", "replace"))
    except Exception:
        return []
    rows = []
    for r in ((data.get("data") or {}).get("result") or [])[:limit]:
        title = re_lib.sub(r"<[^>]+>", "", r.get("title") or "")
        rows.append({
            "bvid": r.get("bvid") or "",
            "title": html_lib.unescape(title).strip(),
            "duration": r.get("duration") or "",
            "play": r.get("play") or 0,
        })
    return rows


def search_and_add(query: str, log=None) -> dict:
    """Search a song by name, then download its audio from the top matching Bilibili video."""
    if log:
        log(f"搜索歌曲：{query}")
    try:
        cands = lyr.netease_search(query, limit=6)
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"网易云搜索失败：{exc}")
    if not cands:
        raise RuntimeError("没有搜到这首歌（换个关键词试试）")

    def score_candidate(c: dict) -> float:
        qn = lyr.normalize(query)
        name = lyr.normalize(c["name"])
        artists = [p.strip() for p in c["artists"].split("/") if p.strip()]
        s = 0.0
        if name and name in qn:
            s += 30
        if any(lyr.normalize(p) and lyr.normalize(p) in qn for p in artists):
            s += 20
        if any(len(lyr.normalize(p)) >= 2 and qn.startswith(lyr.normalize(p)) for p in artists):
            s += 8
        if len(artists) > 1:
            s -= 10
        dur = c.get("duration") or 0
        if 150 <= dur <= 330:
            s += 15
        elif dur < 90:
            s -= 18
        elif dur > 420:
            s -= 10
        s += (c.get("pop") or 0) / 100.0 * 5.0
        s -= (c.get("rank") or 0) * 0.8
        noisy = ("Remix", "remix", "Live", "live", "伴奏", "翻唱", "DJ", "串烧", "钢琴版")
        if any(w in c["name"] for w in noisy) and not any(w in query for w in noisy):
            s -= 14
        return s

    pick = max(cands, key=score_candidate)
    title = lyr.clean_title(pick["name"])
    artist = pick["artists"]
    duration = pick.get("duration") or 0
    if log:
        log(f"选中：{title} — {artist}")
    videos = bilibili_search(f"{title} {artist} MV", limit=10)
    if not videos:
        raise RuntimeError("B 站没有搜到对应视频")
    chosen = None
    best_score = -1.0
    for v in videos:
        vt = lyr.normalize(v["title"])
        score = 0.0
        if lyr.normalize(title) and lyr.normalize(title) in vt:
            score += 30
        if lyr.normalize(artist) and lyr.normalize(artist.split("/")[0]) in vt:
            score += 15
        parts = v["duration"].split(":")
        try:
            secs = int(parts[0]) * 60 + int(parts[1])
            if duration:
                score -= min(25.0, abs(secs - duration) / 2.5)
            if secs < 90:
                score -= 20
        except Exception:
            pass
        bad_words = ("合唱", "翻唱", "钢琴", "伴奏", "串烧", "合集", "教学", "吉他", "指弹", "大赛", "选手", "片花")
        if any(w in v["title"] for w in bad_words) and not any(w in query for w in bad_words):
            score -= 18
        if score > best_score:
            best_score = score
            chosen = v
    if not chosen:
        raise RuntimeError("没有合适的视频")
    if log:
        log(f"B 站视频：{chosen['title']}")
    url = f"https://www.bilibili.com/video/{chosen['bvid']}/"
    last_err = None
    for attempt in range(3):
        try:
            return add_from_url(url, log=log, title_override=title, artist_override=artist,
                                duration_hint=duration or None)
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            if log:
                log(f"第 {attempt + 1} 次下载失败，重试 …")
            time.sleep(4)
    raise RuntimeError(f"下载失败：{last_err}")
