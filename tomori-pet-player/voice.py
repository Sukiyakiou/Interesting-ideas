"""歌手音色特化：把一首歌转成指定歌手的音色（结果缓存在 library/<歌名>/voices/）。"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
VOICES_DIR = HERE / "voices"
RVC_PYTHON = HERE / ".venv-rvc" / "Scripts" / "python.exe"
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def load_voices() -> list[dict]:
    try:
        data = json.loads((VOICES_DIR / "voices.json").read_text(encoding="utf-8"))
        rows = [v for v in data.get("voices", []) if v.get("id") and v.get("name")]
    except Exception:
        rows = []
    return [{"id": "original", "name": "原声", "type": "original"}] + rows


def voice_by_id(voice_id: str) -> dict | None:
    for v in load_voices():
        if v["id"] == voice_id:
            return v
    return None


def converted_path(song: dict, voice_id: str) -> Path:
    return Path(song["folder"]) / "voices" / f"{voice_id}.m4a"


def ensure_converted(song: dict, voice_id: str, log=None, force: bool = False) -> str:
    """Return the path of the song sung in `voice_id`'s timbre (generating it if needed)."""
    voice = voice_by_id(voice_id)
    if voice is None or voice.get("type") == "original":
        return song["audio_path"]
    target = converted_path(song, voice_id)
    if target.is_file() and target.stat().st_size > 5000 and not force:
        return str(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    if voice.get("type") == "rvc":
        python = str(RVC_PYTHON) if RVC_PYTHON.is_file() else sys.executable
    else:
        python = sys.executable
    cmd = [python, str(HERE / "voice_worker.py"), "--voice", voice_id,
           "--input", song["audio_path"], "--output", str(target)]
    if force:
        cmd.append("--force")
    if log:
        log(f"开始特化：{voice['name']}（{voice['type']}）…")
    started = time.time()
    env = {**os.environ, "TORCH_HOME": str(HERE / ".torch_home"), "PYTHONIOENCODING": "utf-8"}
    proc = subprocess.run(cmd, capture_output=True, timeout=10800, creationflags=_NO_WINDOW, env=env)
    err = proc.stderr.decode("utf-8", errors="replace").strip()
    out = proc.stdout.decode("utf-8", errors="replace").strip()
    if log and (out or err):
        for line in (out + "\n" + err).splitlines()[-4:]:
            if line.strip():
                log(line.strip()[:160])
    if proc.returncode != 0 or not target.is_file():
        tail = "\n".join((err or out).splitlines()[-8:])
        raise RuntimeError(f"特化失败（{voice['name']}）：{tail or '未知错误'}")
    if log:
        log(f"特化完成：{voice['name']}，用时 {time.time() - started:.0f} 秒")
    return str(target)
