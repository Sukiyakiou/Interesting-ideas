"""咕咕嘎嘎企鹅：桌宠绘制 + 飘字歌词（纯 QPainter，可离屏渲染预览）。"""
from __future__ import annotations

import bisect
import json
import math
import random
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetricsF,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)

FONT_FAMILY = "Microsoft YaHei UI"

# 高松灯帧素材（从参考视频逐帧抠出，见 assets/tomori/）
ASSET_DIR = Path(__file__).resolve().parent / "assets" / "tomori"
_SPRITES: dict[str, QPixmap] = {}
PET_HEIGHT = 330.0  # logical px at scale 1.0
_MOUTH_FRAMES: list[tuple[float, QPixmap]] = []
_MOUTH_PATCHES: list[tuple[float, QPixmap]] = []
_BASE_SPRITE: QPixmap | None = None
_BLINK_HALF: QPixmap | None = None
_BLINK_CLOSED: QPixmap | None = None
_LOOP_FRAMES: list[QPixmap] = []
_LOOP_FPS = 30.0
_FRAMES_LOADED = False


def ensure_frames() -> None:
    """Lazy-load the sprite rig described by frames.json.

    Rig format: one fixed base body + mouth overlay patches + blink overlays.
    Only the mouth/eye areas change, so the body never jitters or ghosts.
    Old format (full-frame mouth levels) is still accepted as a fallback.
    """
    global _BASE_SPRITE, _BLINK_HALF, _BLINK_CLOSED, _FRAMES_LOADED, _LOOP_FPS
    if _FRAMES_LOADED:
        return
    _FRAMES_LOADED = True
    # Preferred mode: the original video's multi-frame loop (body, hands, mic, mouth, blink all real).
    loop_dir = ASSET_DIR / "loop"
    loop_meta = loop_dir / "loop.json"
    if loop_meta.is_file():
        try:
            lm = json.loads(loop_meta.read_text(encoding="utf-8"))
            for name in lm.get("frames", []):
                pm = QPixmap(str(loop_dir / name))
                if not pm.isNull():
                    _LOOP_FRAMES.append(pm)
            if _LOOP_FRAMES:
                _LOOP_FPS = float(lm.get("fps", 30.0))
        except Exception:
            _LOOP_FRAMES.clear()
    meta_path = ASSET_DIR / "frames.json"
    if not meta_path.is_file():
        return
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except Exception:
        return
    base_file = meta.get("base")
    if base_file:
        pm = QPixmap(str(ASSET_DIR / base_file))
        if not pm.isNull():
            _BASE_SPRITE = pm
    target = _MOUTH_PATCHES if _BASE_SPRITE is not None else _MOUTH_FRAMES
    for item in meta.get("mouth", []):
        op = float(item.get("open", 0.0))
        if _BASE_SPRITE is not None and op <= 0.0:
            continue
        pm = QPixmap(str(ASSET_DIR / item.get("file", "")))
        if not pm.isNull():
            target.append((op, pm))
    target.sort(key=lambda pair: pair[0])
    blink = meta.get("blink", {})
    if blink.get("half"):
        _BLINK_HALF = QPixmap(str(ASSET_DIR / blink["half"]))
    if blink.get("closed"):
        _BLINK_CLOSED = QPixmap(str(ASSET_DIR / blink["closed"]))


def get_sprite(name: str) -> QPixmap:
    pm = _SPRITES.get(name)
    if pm is None:
        path = ASSET_DIR / f"{name}.png"
        pm = QPixmap(str(path)) if path.is_file() else QPixmap()
        _SPRITES[name] = pm
    return pm

# ---------- palette ----------
BODY_TOP = QColor("#34426B")
BODY_BOTTOM = QColor("#1B2440")
BODY_LINE = QColor("#0F1528")
BELLY_TOP = QColor("#FFFFFF")
BELLY_BOTTOM = QColor("#DCE7FB")
HAIR_TOP = QColor("#B9CDEC")
HAIR_BOTTOM = QColor("#7E97C6")
HAIR_LINE = QColor("#4C5F88")
EYE = QColor("#141C30")
IRIS = QColor("#D95C82")
BEAK = QColor("#FFAD3B")
BEAK_DARK = QColor("#C77A1B")
MOUTH = QColor("#7C3A12")
FOOT = QColor("#F3A43C")
BLUSH = QColor(255, 138, 170, 96)
ACCENTS = [QColor("#FF9ECB"), QColor("#FFD166"), QColor("#8BE9FD"), QColor("#C9A7FF"), QColor("#B5F27A")]


def wrap_text(text: str, font: QFont, max_width: float) -> list[str]:
    """Greedy wrap that keeps ASCII words together and lets CJK break anywhere."""
    fm = QFontMetricsF(font)
    tokens: list[str] = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch.isascii() and (ch.isalnum() or ch in "'-"):
            j = i
            while j < len(text) and text[j].isascii() and (text[j].isalnum() or text[j] in "'-"):
                j += 1
            tokens.append(text[i:j])
            i = j
        else:
            tokens.append(ch)
            i += 1
    lines: list[str] = []
    cur = ""
    for tok in tokens:
        cand = cur + tok
        if cur and fm.horizontalAdvance(cand) > max_width:
            lines.append(cur.rstrip())
            cur = tok.lstrip()
        else:
            cur = cand
    if cur.strip():
        lines.append(cur.rstrip())
    return lines or [text]


def _smooth(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _pen(color: QColor, width: float) -> QPen:
    pen = QPen(color, width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return pen


def draw_penguin(p: QPainter, cx: float, ground: float, t: float, level: float, blink: float, scale: float = 1.0) -> None:
    """Draw the singing penguin, feet on (cx, ground)."""
    s = scale
    # shadow stays on the ground while the body bobs
    p.save()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(10, 14, 28, 60))
    p.drawEllipse(QPointF(cx, ground + 4 * s), 74 * s, 14 * s)
    p.restore()

    bob = (math.sin(t * 2 * math.pi * 1.15) * 3.2 + level * 4.0) * s
    sway = math.sin(t * 2 * math.pi * 0.52) * 2.4 + math.sin(t * 2 * math.pi * 1.1) * 1.2 * level

    p.save()
    p.translate(cx, ground - bob)
    p.rotate(sway)
    p.scale(s, s)

    # ---- feet ----
    for side in (-1, 1):
        foot = QPainterPath()
        foot.addEllipse(QPointF(side * 30, -7), 23, 11)
        p.setBrush(QBrush(FOOT))
        p.setPen(_pen(BEAK_DARK, 2.2))
        p.drawPath(foot)

    # ---- wings (behind the body) ----
    wing_deg = 20 + level * 30 + math.sin(t * 2 * math.pi * 2.3) * 6 + math.sin(t * 2 * math.pi * 0.55) * 3
    for side in (-1, 1):
        p.save()
        p.translate(side * 80, -152)
        p.rotate(-side * wing_deg)
        wing = QPainterPath()
        wing.moveTo(0, 0)
        wing.cubicTo(-18, 8, -28, 48, -14, 88)
        wing.cubicTo(-4, 66, 2, 30, 0, 0)
        wing.closeSubpath()
        grad = QLinearGradient(-20, 0, 0, 80)
        grad.setColorAt(0, QColor("#3A4A76"))
        grad.setColorAt(1, QColor("#1D2845"))
        p.setBrush(QBrush(grad))
        p.setPen(_pen(BODY_LINE, 2.6))
        p.drawPath(wing)
        p.restore()

    # ---- body ----
    body = QPainterPath()
    body.moveTo(0, -206)
    body.cubicTo(58, -206, 86, -170, 88, -118)
    body.cubicTo(90, -62, 62, -6, 0, -2)
    body.cubicTo(-62, -6, -90, -62, -88, -118)
    body.cubicTo(-86, -170, -58, -206, 0, -206)
    body.closeSubpath()
    grad = QLinearGradient(0, -206, 0, 0)
    grad.setColorAt(0, BODY_TOP)
    grad.setColorAt(1, BODY_BOTTOM)
    p.setBrush(QBrush(grad))
    p.setPen(_pen(BODY_LINE, 3.2))
    p.drawPath(body)

    # ---- belly ----
    belly = QPainterPath()
    belly.moveTo(0, -158)
    belly.cubicTo(44, -158, 62, -128, 62, -92)
    belly.cubicTo(62, -44, 38, -18, 0, -18)
    belly.cubicTo(-38, -18, -62, -44, -62, -92)
    belly.cubicTo(-62, -128, -44, -158, 0, -158)
    belly.closeSubpath()
    grad = QLinearGradient(0, -158, 0, -18)
    grad.setColorAt(0, BELLY_TOP)
    grad.setColorAt(1, BELLY_BOTTOM)
    p.setBrush(QBrush(grad))
    p.setPen(_pen(QColor(190, 205, 235, 200), 2.0))
    p.drawPath(belly)

    # ---- hair (Tomori-ish ash-blue bob) ----
    hair = QPainterPath()
    hair.moveTo(-66, -150)
    hair.cubicTo(-80, -188, -58, -220, 0, -220)
    hair.cubicTo(58, -220, 80, -188, 66, -150)
    hair.cubicTo(58, -160, 50, -168, 40, -164)
    hair.cubicTo(34, -178, 20, -184, 10, -170)
    hair.cubicTo(2, -184, -14, -188, -24, -172)
    hair.cubicTo(-36, -182, -54, -176, -66, -150)
    hair.closeSubpath()
    grad = QLinearGradient(0, -220, 0, -150)
    grad.setColorAt(0, HAIR_TOP)
    grad.setColorAt(1, HAIR_BOTTOM)
    p.setBrush(QBrush(grad))
    p.setPen(_pen(HAIR_LINE, 2.8))
    p.drawPath(hair)
    # ahoge
    ahoge = QPainterPath()
    ahoge.moveTo(4, -216)
    ahoge.cubicTo(10, -232, 26, -236, 34, -228)
    ahoge.cubicTo(22, -228, 14, -222, 12, -212)
    p.setBrush(QBrush(HAIR_TOP))
    p.setPen(_pen(HAIR_LINE, 2.6))
    p.drawPath(ahoge)
    # hair highlight
    p.setPen(_pen(QColor(255, 255, 255, 70), 3.2))
    hl = QPainterPath()
    hl.moveTo(-40, -196)
    hl.cubicTo(-24, -208, -4, -210, 14, -204)
    p.drawPath(hl)
    # little star hair clip
    star = QPainterPath()
    scx, scy, r = 52, -186, 8
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        x, y = scx + math.cos(ang) * rr, scy + math.sin(ang) * rr
        (star.moveTo if i == 0 else star.lineTo)(QPointF(x, y))
    star.closeSubpath()
    p.setBrush(QBrush(QColor("#FFD95E")))
    p.setPen(_pen(QColor("#C99A1E"), 1.8))
    p.drawPath(star)

    # ---- eyes ----
    for side in (-1, 1):
        ex, ey = side * 31, -144
        if blink > 0.5:
            p.setPen(_pen(EYE, 4.2))
            arc = QPainterPath()
            arc.moveTo(ex - 12, ey + 2)
            arc.quadTo(ex, ey - 9, ex + 12, ey + 2)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(arc)
        else:
            eye = QPainterPath()
            eye.addEllipse(QPointF(ex, ey), 13.5, 16.5)
            p.setBrush(QBrush(EYE))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawPath(eye)
            iris = QPainterPath()
            iris.addEllipse(QPointF(ex, ey + 5), 7.6, 8.6)
            p.setBrush(QBrush(IRIS))
            p.drawPath(iris)
            pupil = QPainterPath()
            pupil.addEllipse(QPointF(ex, ey + 5), 3.6, 4.4)
            p.setBrush(QBrush(QColor("#2A0F1C")))
            p.drawPath(pupil)
            p.setBrush(QBrush(QColor(255, 255, 255, 235)))
            p.drawEllipse(QPointF(ex - 4.4, ey - 6), 4.0, 4.6)
            p.setBrush(QBrush(QColor(255, 255, 255, 170)))
            p.drawEllipse(QPointF(ex + 4.0, ey + 9), 2.0, 2.0)

    # ---- blush ----
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(BLUSH))
    for side in (-1, 1):
        p.drawEllipse(QPointF(side * 52, -124), 12, 6.5)

    # ---- beak ----
    jaw = level * 26.0  # degrees open
    if jaw > 2:
        p.setBrush(QBrush(MOUTH))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(0, -119), 9.5, 3 + jaw * 0.42)
    upper = QPainterPath()
    upper.moveTo(-16, -122)
    upper.quadTo(0, -136, 16, -122)
    upper.quadTo(0, -112, -16, -122)
    upper.closeSubpath()
    p.setBrush(QBrush(BEAK))
    p.setPen(_pen(BEAK_DARK, 2.2))
    p.drawPath(upper)
    # lower beak rotates open
    p.save()
    p.translate(0, -120)
    p.rotate(jaw)
    lower = QPainterPath()
    lower.moveTo(-11, 0)
    lower.quadTo(0, 14, 11, 0)
    lower.quadTo(0, -2, -11, 0)
    lower.closeSubpath()
    p.setBrush(QBrush(QColor("#F59A2B")))
    p.drawPath(lower)
    p.restore()

    p.restore()


class Stage:
    """Animation state for the tray-less overlay: penguin, notes, lyric bubbles."""

    def __init__(self) -> None:
        self.t = 0.0
        self.level = 0.0
        self.playing = False
        self.blink_start = -10.0
        self.next_blink = 2.2
        self.bubbles: list[dict] = []
        self.particles: list[dict] = []
        self.next_note = 0.0
        self.rng = random.Random(20240601)
        self.lines: list[tuple[float, str]] = []
        self.times: list[float] = []
        self.line_index = -1
        self.line_counter = 0
        self.song_title = ""
        self.pet_height = PET_HEIGHT
        self.mouth = 0.0
        self.blink_strength = 0.0
        self.loop_pos = 0.0

    # ---------- control ----------
    def set_song(self, title: str, lines: list[tuple[float, str]]) -> None:
        self.song_title = title or ""
        self.lines = lines
        self.times = [t for t, _ in lines]
        self.line_index = -1
        self.bubbles.clear()
        self.particles.clear()
        self.loop_pos = 0.0

    def advance(self, dt: float, playing: bool, pos: float, level_target: float) -> None:
        self.t += dt
        self._pos = pos
        self.playing = playing
        ensure_frames()
        if playing and _LOOP_FRAMES:
            cycle = len(_LOOP_FRAMES) / max(1e-6, _LOOP_FPS)
            self.loop_pos = (self.loop_pos + dt) % cycle
        target = max(0.0, min(1.0, level_target)) if playing else 0.0
        rate_level = 26.0 if target > self.level else 9.0
        self.level += (target - self.level) * (1.0 - math.exp(-dt * rate_level))

        # blink (smooth close → hold → open)
        if self.t >= self.next_blink:
            self.blink_start = self.t
            self.next_blink = self.t + self.rng.uniform(2.4, 5.2)
        age = self.t - self.blink_start
        dur = 0.26
        self.blink_strength = math.sin(math.pi * age / dur) if 0.0 <= age <= dur else 0.0

        # lip-sync: continuous mouth openness following the loudness envelope
        target_mouth = max(0.0, min(1.0, (self.level - 0.02) * 1.15)) if playing else 0.0
        rate = 22.0 if target_mouth > self.mouth else 10.0
        self.mouth += (target_mouth - self.mouth) * (1.0 - math.exp(-dt * rate))

        # lyric line detection
        idx = bisect.bisect_right(self.times, pos) - 1 if self.times else -1
        if playing and idx != self.line_index:
            self.line_index = idx
            if idx >= 0:
                text = self.lines[idx][1].strip()
                if text and text != "…":
                    start = self.times[idx]
                    end = self.times[idx + 1] if idx + 1 < len(self.times) else start + 4.0
                    self._spawn_bubble(text, start, end)
        elif not playing:
            self.line_index = idx

        # notes while singing
        if playing and self.level > 0.12 and self.t >= self.next_note:
            self._spawn_note()
            self.next_note = self.t + self.rng.uniform(0.22, 0.5)

        # expire bubbles
        for b in list(self.bubbles):
            age = self.t - b["born"]
            expire = b.get("expire")
            if age > b["life"] or (expire is not None and self.t > expire):
                self.bubbles.remove(b)
        # particles physics
        for n in list(self.particles):
            age = self.t - n["born"]
            if age > n["life"]:
                self.particles.remove(n)
                continue
            n["x"] += n["vx"] * dt + math.sin(self.t * 2.6 + n["phase"]) * 12 * dt
            n["y"] += n["vy"] * dt

    def _spawn_bubble(self, text: str, start: float, end: float) -> None:
        for b in self.bubbles:
            b["expire"] = min(b.get("expire") or 1e9, self.t + 0.28)
        life = max(2.8, min(6.0, end - start + 1.4))
        accent = ACCENTS[self.line_counter % len(ACCENTS)]
        self.line_counter += 1
        self.bubbles.append({
            "text": text, "start": start, "end": max(end, start + 0.6),
            "born": self.t, "life": life, "accent": accent,
            "x_off": self.rng.uniform(-18, 18),
        })

    def _spawn_note(self) -> None:
        if len(self.particles) > 14:
            return
        glyph = self.rng.choice(["♪", "♫", "♬", "♩"])
        self.particles.append({
            "x": self.rng.uniform(-54, 54), "y": -(self.pet_height + 4) - self.rng.uniform(0, 24),
            "vx": self.rng.uniform(-14, 14), "vy": -self.rng.uniform(34, 62),
            "born": self.t, "life": self.rng.uniform(1.7, 2.7),
            "glyph": glyph, "size": self.rng.uniform(15, 24),
            "color": ACCENTS[self.rng.randrange(len(ACCENTS))], "phase": self.rng.uniform(0, 6.28),
        })

    # ---------- drawing ----------
    def blink_amount(self) -> float:
        age = self.t - self.blink_start
        return 1.0 if 0.0 <= age <= 0.13 else 0.0

    def paint(self, p: QPainter, w: int, h: int) -> None:
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        ground = h - 26
        cx = w / 2
        scale = min(1.08, max(0.86, w / 380.0))
        pet_h = PET_HEIGHT * scale
        self.pet_height = pet_h

        ensure_frames()
        if _LOOP_FRAMES:
            idx = int(self.loop_pos * _LOOP_FPS) % len(_LOOP_FRAMES)
            self._paint_loop(p, _LOOP_FRAMES[idx], cx, ground, scale, pet_h)
        elif _BASE_SPRITE is not None and not _BASE_SPRITE.isNull():
            self._paint_sprite(p, _BASE_SPRITE, cx, ground, scale, pet_h)
            self._paint_mouth_patches(p, cx, ground, scale, pet_h)
            self._paint_blink(p, cx, ground, scale, pet_h)
        elif _MOUTH_FRAMES:
            self._paint_mouth_layers(p, cx, ground, scale, pet_h)
            self._paint_blink(p, cx, ground, scale, pet_h)
        else:
            eyes_closed = self.blink_amount() > 0.5
            sprite_name = ("eyes_closed" if eyes_closed else "eyes_open") + (
                "_mouth_open" if self.mouth > 0.5 else "_mouth_closed")
            sprite = get_sprite(sprite_name)
            if not sprite.isNull():
                self._paint_sprite(p, sprite, cx, ground, scale, pet_h)
            else:
                draw_penguin(p, cx, ground, self.t, self.level, self.blink_amount(), scale)

        # notes (local pet coordinates → screen)
        for n in self.particles:
            age = self.t - n["born"]
            life_t = max(0.0, 1.0 - age / n["life"])
            alpha = _smooth(min(1.0, age / 0.18)) * _smooth(life_t / 0.35)
            color = QColor(n["color"])
            color.setAlphaF(max(0.0, min(1.0, alpha)))
            p.setPen(QPen(color))
            font = QFont(FONT_FAMILY, int(n["size"] * 0.75), QFont.Weight.Bold)
            p.setFont(font)
            p.drawText(QPointF(cx + n["x"], ground + n["y"]), n["glyph"])

        # lyric bubbles
        self._paint_bubbles(p, w, h, ground, scale)

    def _paint_loop(self, p: QPainter, frame: QPixmap, cx: float, ground: float, scale: float, pet_h: float) -> None:
        """Draw one frame of the original video loop (motion already baked in)."""
        p.save()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(10, 14, 28, 55))
        p.drawEllipse(QPointF(cx, ground + 4 * scale), 78 * scale, 14 * scale)
        p.restore()
        w = pet_h * frame.width() / max(1, frame.height())
        p.save()
        p.translate(cx, ground)
        p.drawPixmap(QRectF(-w / 2, -pet_h, w, pet_h), frame, QRectF(frame.rect()))
        p.restore()

    def _paint_blink(self, p: QPainter, cx: float, ground: float, scale: float, pet_h: float) -> None:
        if self.blink_strength <= 0.01:
            return
        s = self.blink_strength
        if _BLINK_HALF is not None and not _BLINK_HALF.isNull():
            self._paint_sprite(p, _BLINK_HALF, cx, ground, scale, pet_h, opacity=min(1.0, s * 2.4), shadow=False)
        if _BLINK_CLOSED is not None and not _BLINK_CLOSED.isNull():
            self._paint_sprite(p, _BLINK_CLOSED, cx, ground, scale, pet_h,
                               opacity=max(0.0, min(1.0, (s - 0.35) / 0.65)), shadow=False)

    def _paint_mouth_patches(self, p: QPainter, cx: float, ground: float, scale: float, pet_h: float) -> None:
        """Blend mouth-only patches over the fixed base body (no full-frame swapping)."""
        if not _MOUTH_PATCHES:
            return
        m = max(0.0, min(1.0, self.mouth))
        if m <= 0.004:
            return
        stops = [open_value for open_value, _ in _MOUTH_PATCHES]
        if m <= stops[0]:
            # fade the first patch in from the closed base mouth
            self._paint_sprite(p, _MOUTH_PATCHES[0][1], cx, ground, scale, pet_h,
                               opacity=m / max(1e-6, stops[0]), shadow=False)
            return
        if m >= stops[-1]:
            self._paint_sprite(p, _MOUTH_PATCHES[-1][1], cx, ground, scale, pet_h, shadow=False)
            return
        idx = bisect.bisect_right(stops, m) - 1
        o0, pm0 = _MOUTH_PATCHES[idx]
        o1, pm1 = _MOUTH_PATCHES[idx + 1]
        frac = (m - o0) / max(1e-6, o1 - o0)
        self._paint_sprite(p, pm0, cx, ground, scale, pet_h, shadow=False)
        if frac > 0.01:
            self._paint_sprite(p, pm1, cx, ground, scale, pet_h, opacity=frac, shadow=False)

    def _paint_mouth_layers(self, p: QPainter, cx: float, ground: float, scale: float, pet_h: float) -> None:
        m = max(0.0, min(1.0, self.mouth))
        stops = [open_value for open_value, _ in _MOUTH_FRAMES]
        if m <= stops[0]:
            self._paint_sprite(p, _MOUTH_FRAMES[0][1], cx, ground, scale, pet_h)
            return
        if m >= stops[-1]:
            self._paint_sprite(p, _MOUTH_FRAMES[-1][1], cx, ground, scale, pet_h)
            return
        idx = bisect.bisect_right(stops, m) - 1
        o0, pm0 = _MOUTH_FRAMES[idx]
        o1, pm1 = _MOUTH_FRAMES[idx + 1]
        frac = (m - o0) / max(1e-6, o1 - o0)
        self._paint_sprite(p, pm0, cx, ground, scale, pet_h)
        if frac > 0.01:
            self._paint_sprite(p, pm1, cx, ground, scale, pet_h, opacity=frac, shadow=False)

    def _paint_sprite(self, p: QPainter, sprite: QPixmap, cx: float, ground: float, scale: float, pet_h: float,
                      opacity: float = 1.0, shadow: bool = True) -> None:
        bob = (math.sin(self.t * 2 * math.pi * 1.15) * 3.2 + self.level * 4.0) * scale
        sway = math.sin(self.t * 2 * math.pi * 0.52) * 2.0 + math.sin(self.t * 2 * math.pi * 1.1) * 1.1 * self.level
        # ground shadow
        if shadow:
            p.save()
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(10, 14, 28, 55))
            p.drawEllipse(QPointF(cx, ground + 4 * scale), 78 * scale, 14 * scale)
            p.restore()
        w = pet_h * sprite.width() / max(1, sprite.height())
        p.save()
        p.setOpacity(opacity)
        p.translate(cx, ground - bob)
        p.rotate(sway)
        p.drawPixmap(QRectF(-w / 2, -pet_h, w, pet_h), sprite, QRectF(sprite.rect()))
        p.restore()

    def _paint_bubbles(self, p: QPainter, w: int, h: int, ground: float, scale: float) -> None:
        if not self.bubbles:
            return
        font = QFont(FONT_FAMILY, 17, QFont.Weight.Bold)
        fm = QFontMetricsF(font)
        max_width = max(180.0, w - 72.0)
        line_h = fm.height() * 1.24
        pad_x, pad_y = 16.0, 10.0
        base_y = ground - self.pet_height - 34

        for b in self.bubbles:
            age = self.t - b["born"]
            life = b["life"]
            if age < 0:
                continue
            appear = _smooth(age / 0.22)
            fade_start = life - 0.9
            fade = 1.0 if age < fade_start else max(0.0, (life - age) / 0.9)
            expire = b.get("expire")
            if expire is not None and self.t > expire:
                fade *= max(0.0, 1.0 - (self.t - expire) / 0.28)
            alpha = appear * fade
            if alpha <= 0.01:
                continue

            lines = wrap_text(b["text"], font, max_width - 2 * pad_x)
            widths = [fm.horizontalAdvance(line) for line in lines]
            block_w = max(widths) if widths else 0.0
            block_h = line_h * len(lines)
            rise = _smooth(min(1.0, age / 3.4)) * 46.0
            center = QPointF(w / 2 + b["x_off"] * _smooth(min(1.0, age / 1.2)), base_y - rise)
            grow = 0.90 + 0.10 * _smooth(min(1.0, age / 0.25))

            p.save()
            p.setOpacity(alpha)
            p.translate(center)
            p.scale(grow, grow)
            rect = QRectF(-block_w / 2 - pad_x, -block_h / 2 - pad_y, block_w + 2 * pad_x, block_h + 2 * pad_y)
            path = QPainterPath()
            path.addRoundedRect(rect, 18, 18)
            p.setPen(_pen(QColor(255, 255, 255, 46), 1.4))
            p.setBrush(QColor(17, 23, 45, 176))
            p.drawPath(path)
            # little pointer tail toward the penguin
            tail = QPainterPath()
            tail.moveTo(-9, rect.bottom() - 1)
            tail.lineTo(0, rect.bottom() + 12)
            tail.lineTo(9, rect.bottom() - 1)
            tail.closeSubpath()
            p.setBrush(QColor(17, 23, 45, 176))
            p.setPen(_pen(QColor(255, 255, 255, 46), 1.4))
            p.drawPath(tail)

            # karaoke progress
            span = max(0.35, b["end"] - b["start"])
            prog = max(0.0, min(1.0, (self._pos_hint(b) - b["start"]) / span))
            top = -block_h / 2
            remaining = prog * sum(widths)
            p.setFont(font)
            y = top
            for line, lw in zip(lines, widths):
                x = -lw / 2
                baseline = y + fm.ascent()
                # soft shadow then base text
                p.setPen(QColor(0, 0, 0, 140))
                p.drawText(QPointF(x + 1.2, baseline + 1.8), line)
                p.setPen(QColor(255, 255, 255, 232))
                p.drawText(QPointF(x, baseline), line)
                if remaining > 0:
                    shown = min(lw, remaining)
                    p.save()
                    p.setClipRect(QRectF(x, y - 1, shown, line_h + 2))
                    p.setPen(b["accent"])
                    p.drawText(QPointF(x, baseline), line)
                    p.restore()
                    remaining -= lw
                y += line_h
            p.restore()

    def _pos_hint(self, b: dict) -> float:
        """Active playback position remembered by the window (set each tick)."""
        return getattr(self, "_pos", 0.0)

    def set_pos(self, pos: float) -> None:
        self._pos = pos
