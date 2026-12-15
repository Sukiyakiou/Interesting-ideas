"""Import ready-made Tomori AI cover songs (no RVC conversion needed)."""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import library

CANDIDATES = [
    # (bvid, clean title, original artist)
    ("BV1Mjgg6BEei", "说了再见", "周杰伦"),
    ("BV1ykC9BvERQ", "晴天", "周杰伦"),
    ("BV1P1swzoEe8", "小幸运", "田馥甄"),
    ("BV1PyRjBfEQW", "海屿你", ""),
    ("BV1ugjm6fEQN", "琵琶行", ""),
    ("BV1E4XMBHE1A", "月半小夜曲", "李克勤"),
    ("BV1FztG6VEEr", "出山", ""),
    ("BV1VEPxehEnU", "Never Gonna Give You Up", "Rick Astley"),
    ("BV1j7yAzeEBT", "Reason", ""),
]
ONLY = sys.argv[1:] if len(sys.argv) > 1 else None


def already(bv: str) -> dict | None:
    for s in library.load_songs():
        if bv in (s.get("source") or ""):
            return s
    return None


def mark_builtin(song: dict, title: str, artist: str, orig_artist: str) -> None:
    p = Path(song["folder"]) / "meta.json"
    meta = json.loads(p.read_text(encoding="utf-8"))
    meta["title"] = title
    meta["artist"] = artist
    meta["builtin_voice"] = "tomori"
    meta["ready_made"] = True
    if orig_artist:
        meta["original_artist"] = orig_artist
    p.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    for bv, title, artist in CANDIDATES:
        if ONLY and bv not in ONLY:
            continue
        prev = already(bv)
        if prev:
            print(f"[skip] {bv} already in library: {prev.get('title')}", flush=True)
            mark_builtin(prev, prev.get("title", title), prev.get("artist", ""), artist)
            continue
        url = f"https://www.bilibili.com/video/{bv}/"
        ok = False
        for attempt in range(1, 4):
            try:
                print(f"\n=== importing {bv} {title} ({attempt}) ===", flush=True)
                song = library.add_from_url(url, title_override=title, artist_override=artist,
                                            log=lambda s: print("  ", s, flush=True))
                mark_builtin(song, f"{title}（高松灯）", "高松灯（AI翻唱）", artist)
                print(f"[ok] {song['title']} -> {song['folder']}", flush=True)
                ok = True
                break
            except Exception as exc:  # noqa: BLE001
                print(f"[retry] {bv} failed: {exc}", flush=True)
                time.sleep(4)
        if not ok:
            print(f"[FAILED] {bv} {title}", flush=True)
    print("\nALL DONE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
