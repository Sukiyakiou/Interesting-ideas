"""把已有歌曲放进曲库（一次性脚本）。用法：python seed.py"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WS = HERE.parent

SEEDS = [
    {
        "title": "道别是一件难事",
        "artist": "上海彩虹室内合唱团",
        "src": WS / ".video-qa/cache/audio/BV1E34y1679J/道别是一件难事.m4a",
        "source": "https://www.bilibili.com/video/BV1E34y1679J/",
    },
    {
        "title": "天后",
        "artist": "陈势安",
        "src": WS / ".video-qa/cache/audio/BV1pmo4BsESu/天后.m4a",
        "source": "https://www.bilibili.com/video/BV1pmo4BsESu/",
    },
    {
        "title": "三百六十五里路",
        "artist": "文章",
        "src": WS / ".video-qa/cache/audio/BV1awwZeyE4h/三百六十五里路.m4a",
        "source": "https://www.bilibili.com/video/BV1awwZeyE4h/",
    },
    {
        "title": "Never Gonna Give You Up",
        "artist": "Rick Astley",
        "src": WS / ".video-qa/cache/audio/BV1GJ411x7h7/【官方 MV】Never Gonna Give You Up - Rick Astley.mp3",
        "source": "https://www.bilibili.com/video/BV1GJ411x7h7/",
    },
]


def main() -> int:
    sys.path.insert(0, str(HERE))
    import library

    existing = {(s["title"], s["artist"]) for s in library.load_songs()}
    for seed in SEEDS:
        key = (seed["title"], seed["artist"])
        if key in existing:
            print("skip", key)
            continue
        if not seed["src"].is_file():
            print("missing source", seed["src"])
            continue
        print("seed", key)
        meta = library.add_song_from_file(
            seed["src"], title=seed["title"], artist=seed["artist"],
            source=seed["source"], log=print,
        )
        print("  ->", meta["folder"], "| lrc:", bool(meta["lrc_path"]), "| dur:", meta["duration"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
