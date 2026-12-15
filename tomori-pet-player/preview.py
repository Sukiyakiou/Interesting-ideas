"""把桌宠动画离屏渲染成 GIF/PNG，方便预览效果。
用法：python preview.py [输出文件名前缀] [从第几行歌词开始]
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QLinearGradient, QPainter, QRadialGradient
from PIL import Image

import library
from stage import Stage

W, H, FPS = 420, 640, 30


def paint_background(p: QPainter, w: int, h: int) -> None:
    grad = QLinearGradient(0, 0, 0, h)
    grad.setColorAt(0.0, QColor("#EEF3FF"))
    grad.setColorAt(1.0, QColor("#D7E3FA"))
    p.fillRect(0, 0, w, h, grad)
    for cx, cy, r, color in [
        (70, 120, 90, QColor(255, 190, 220, 90)),
        (350, 80, 70, QColor(160, 220, 255, 90)),
        (330, 480, 110, QColor(190, 180, 255, 70)),
    ]:
        rg = QRadialGradient(QPointF(cx, cy), r)
        rg.setColorAt(0, color)
        rg.setColorAt(1, QColor(color.red(), color.green(), color.blue(), 0))
        p.setBrush(rg)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(cx, cy), r, r)


def to_pil(img: QImage) -> Image.Image:
    img = img.convertToFormat(QImage.Format.Format_RGBA8888)
    w, h = img.width(), img.height()
    data = bytes(img.constBits())
    pil = Image.frombuffer("RGBA", (w, h), data, "raw", "RGBA", img.bytesPerLine(), 1)
    return pil.copy().convert("RGB")


def render(song: dict, line_no: int, clip: float, out_prefix: str) -> None:
    env = library.load_envelope(song)
    vals = env.get("values") or [0.0]
    env_fps = env.get("fps", 20)
    lines = [(l.time, l.text) for l in library.load_lrc(song)]
    stage = Stage()
    stage.set_song(song["title"], lines)

    target = lines[min(line_no, len(lines) - 1)]
    start = max(0.0, target[0] - 1.0)
    frames = []
    total = int(clip * FPS)
    t = start
    for i in range(total):
        pos = start + i / FPS
        if vals:
            x = max(0.0, pos * env_fps)
            k = min(len(vals) - 1, int(x))
            k2 = min(len(vals) - 1, k + 1)
            level = vals[k] + (vals[k2] - vals[k]) * (x - int(x))
        else:
            level = 0.0
        stage.advance(1.0 / FPS, True, pos, level)
        img = QImage(W, H, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(Qt.GlobalColor.transparent)
        p = QPainter(img)
        paint_background(p, W, H)
        stage.paint(p, W, H)
        p.end()
        frames.append(to_pil(img))
        if i == total // 3:
            to_pil(img).save(f"{out_prefix}.png")

    gif_path = f"{out_prefix}.gif"
    frames[0].save(gif_path, save_all=True, append_images=frames[1:], duration=int(1000 / FPS), loop=0, optimize=True)
    print("wrote", gif_path, out_prefix + ".png")


def main() -> int:
    app = QGuiApplication(sys.argv[:1])
    songs = library.load_songs()
    if not songs:
        print("library is empty; run seed.py first")
        return 1
    song = next((s for s in songs if (sys.argv[3] if len(sys.argv) > 3 else "道别") in s.get("title", "")), songs[0])
    prefix = sys.argv[1] if len(sys.argv) > 1 else str(HERE / "preview")
    line_no = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    render(song, line_no, 4.6, prefix)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
