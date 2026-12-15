"""咕咕嘎嘎桌宠 · 歌词播放器
运行：python pet_app.py
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from PySide6.QtCore import QPoint, QPointF, QThread, QTimer, QUrl, Qt, Signal
from PySide6.QtGui import QColor, QCursor, QFont, QPainter, QPixmap
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

import library
import voice
from stage import Stage

CONFIG_PATH = HERE / "state.json"


def load_config() -> dict:
    try:
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}


def save_config(cfg: dict) -> None:
    try:
        CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def fmt_time(seconds: float) -> str:
    seconds = int(max(0, seconds))
    return f"{seconds // 60}:{seconds % 60:02d}"


class PetWindow(QWidget):
    """无边框透明置顶的小窗：企鹅 + 飘字歌词。"""

    def __init__(self, app: "PlayerApp") -> None:
        super().__init__(None)
        self.app = app
        self.setWindowTitle("咕咕嘎嘎")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.resize(420, 640)
        self.stage = Stage()
        self._drag: QPoint | None = None
        self._press_global: QPoint | None = None
        self._moved = False
        self._last = time.perf_counter()
        # cute gloved-hand cursor when the mouse comes near Tomori
        self.setMouseTracking(True)
        self._hover_pet = False
        self._arrow_cursor = QCursor(Qt.CursorShape.ArrowCursor)
        self._glove_cursor = None
        glove_path = HERE / "assets" / "cursors" / "glove_hand.png"
        if glove_path.is_file():
            glove_pm = QPixmap(str(glove_path))
            if not glove_pm.isNull():
                self._glove_cursor = QCursor(glove_pm, 21, 4)

        pos = app.config.get("pet_pos")
        if isinstance(pos, list) and len(pos) == 2:
            self.move(int(pos[0]), int(pos[1]))
        else:
            screen = QApplication.primaryScreen().availableGeometry()
            self.move(screen.right() - 450, screen.bottom() - 670)

        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self._tick)
        self.timer.start(16)

    def _tick(self) -> None:
        now = time.perf_counter()
        dt = min(0.05, max(0.0, now - self._last))
        self._last = now
        pos, playing, level = self.app.playback_state()
        self.stage.advance(dt, playing, pos, level)
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        self.stage.paint(painter, self.width(), self.height())
        painter.end()

    # ---- window dragging + click to toggle playback ----
    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_global = event.globalPosition().toPoint()
            self._drag = self._press_global - self.frameGeometry().topLeft()
            self._moved = False

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self._drag is not None and event.buttons() & Qt.MouseButton.LeftButton:
            now = event.globalPosition().toPoint()
            if self._press_global is not None and (now - self._press_global).manhattanLength() > 4:
                self._moved = True
            if self._moved:
                self.move(now - self._drag)
        self._update_cursor(event.position().toPoint())

    # ---- gloved-hand hover cursor ----
    def _near_pet(self, pos: QPoint) -> bool:
        """True when the pointer is around the character (not the empty window corners)."""
        w, h = self.width(), self.height()
        cx = w / 2.0
        ground = h - 26.0
        scale = min(1.08, max(0.86, w / 380.0))
        pet_h = 330.0 * scale
        half_w = pet_h * (264.0 / 640.0) / 2.0 + 30.0
        top = ground - pet_h - 22.0
        return abs(pos.x() - cx) <= half_w and top <= pos.y() <= ground + 18.0

    def _update_cursor(self, pos: QPoint) -> None:
        near = self._near_pet(pos)
        if near == self._hover_pet:
            return
        self._hover_pet = near
        if near and self._glove_cursor is not None:
            self.setCursor(self._glove_cursor)
        else:
            self.setCursor(self._arrow_cursor)

    def enterEvent(self, event) -> None:  # noqa: N802
        self._update_cursor(self.mapFromGlobal(QCursor.pos()))
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        if self._hover_pet:
            self._hover_pet = False
            self.setCursor(self._arrow_cursor)
        super().leaveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if self._drag is not None:
            moved = self._moved
            self._drag = None
            if moved:
                self.app.config["pet_pos"] = [self.x(), self.y()]
                save_config(self.app.config)
            else:
                self.app.toggle_play()

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        self.app.show_library()

    def contextMenuEvent(self, event) -> None:  # noqa: N802
        menu = self.app.make_menu(self)
        menu.exec(event.globalPos())


class PlayerApp:
    def __init__(self) -> None:
        self.config = load_config()
        self.songs = library.load_songs()
        self.index = -1
        self.lines: list[tuple[float, str]] = []
        self.envelope = {"fps": 20, "values": []}
        self.voices = voice.load_voices()
        self.voice_id = self.config.get("voice", "original")
        if voice.voice_by_id(self.voice_id) is None:
            self.voice_id = "original"
        self.current_audio = ""
        self._voice_worker = None
        self.player = QMediaPlayer()
        self.audio = QAudioOutput()
        self.player.setAudioOutput(self.audio)
        self.audio.setVolume(float(self.config.get("volume", 0.85)))
        self.player.mediaStatusChanged.connect(self._on_status)
        self.overlay = PetWindow(self)
        self.library_win = LibraryWindow(self)
        self.overlay.show()
        self.library_win.show()
        QApplication.instance().setQuitOnLastWindowClosed(False)
        # restore last song (paused)
        last = self.config.get("last_song")
        if self.songs:
            start = 0
            for i, s in enumerate(self.songs):
                if s.get("folder") == last:
                    start = i
            self.index = start
            self._load_song(start, autoplay=False)
            self.library_win.refresh()

    # ---------- playback ----------
    def _prepare_song(self, index: int) -> dict:
        self.index = index % len(self.songs)
        song = self.songs[self.index]
        self.lines = [(line.time, line.text) for line in library.load_lrc(song)]
        self.envelope = library.load_envelope(song)
        self.player.stop()
        self.overlay.stage.set_song(song["title"], self.lines)
        self.config["last_song"] = song.get("folder", "")
        save_config(self.config)
        return song

    def _play_audio(self, path: str, autoplay: bool = True) -> None:
        self.current_audio = path
        self.player.setSource(QUrl.fromLocalFile(path))
        if autoplay:
            self.player.play()
        self.library_win.on_song_changed()

    def _voice_target(self, song: dict) -> str | None:
        """The audio file to play for the current singer (None → must be generated)."""
        # Ready-made AI cover songs already sing in Tomori's voice: no conversion needed.
        if song.get("builtin_voice") and song.get("builtin_voice") == self.voice_id:
            return song["audio_path"]
        if self.voice_id == "original":
            return song["audio_path"]
        path = voice.converted_path(song, self.voice_id)
        if path.is_file() and path.stat().st_size > 5000:
            return str(path)
        return None

    def _load_song(self, index: int, autoplay: bool = True) -> None:
        if not self.songs:
            return
        song = self._prepare_song(index)
        self.library_win.on_song_changed()
        target = self._voice_target(song)
        if target:
            self._play_audio(target, autoplay)
        elif autoplay:
            self._start_voice_job(song)
        else:
            self._play_audio(song["audio_path"], False)

    def _start_voice_job(self, song: dict) -> None:
        v = voice.voice_by_id(self.voice_id) or {"name": self.voice_id}
        self.library_win.set_busy(True, f"正在特化成「{v.get('name')}」音色… 首次需要 1–2 分钟")
        self._voice_worker = VoiceWorker(song, self.voice_id)
        self._voice_worker.log.connect(lambda line: self.library_win.set_busy(True, line))
        self._voice_worker.done.connect(self._on_voice_done)
        self._voice_worker.failed.connect(self._on_voice_failed)
        self._voice_worker.start()

    def _on_voice_done(self, path: str) -> None:
        song = self.current_song()
        v = voice.voice_by_id(self.voice_id) or {"name": self.voice_id}
        self.library_win.set_busy(False, f"特化完成：{v.get('name')} 音色")
        self.library_win.on_song_changed()
        if song is not None and str(voice.converted_path(song, self.voice_id)) == path:
            self._play_audio(path, True)

    def _on_voice_failed(self, message: str) -> None:
        self.library_win.set_busy(False, "特化失败")
        QMessageBox.warning(self.library_win, "特化失败", message)

    def set_voice(self, voice_id: str) -> None:
        if voice_id == self.voice_id or voice.voice_by_id(voice_id) is None:
            return
        self.voice_id = voice_id
        self.config["voice"] = voice_id
        save_config(self.config)
        self.library_win.on_song_changed()
        if self.current_song() is not None:
            self._load_song(self.index, autoplay=True)

    def adjust_lrc_offset(self, delta: float, reset: bool = False) -> None:
        """Nudge the lyric timing for the current song (saved in its meta.json)."""
        song = self.current_song()
        if song is None:
            return
        cur = 0.0 if reset else float(song.get("lrc_offset") or 0.0) + delta
        cur = round(cur, 2)
        if abs(cur) < 0.05:
            cur = 0.0
        song["lrc_offset"] = cur
        try:
            meta_path = Path(song["folder"]) / "meta.json"
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            meta["lrc_offset"] = cur
            meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass
        self.lines = [(line.time, line.text) for line in library.load_lrc(song)]
        self.overlay.stage.set_song(song.get("title", ""), self.lines)
        self.library_win.on_song_changed()
        self.library_win.set_busy(False, f"歌词同步：{cur:+.1f}s（已保存）" if cur else "歌词同步：0.0s")

    def play_index(self, index: int) -> None:
        self._load_song(index, autoplay=True)

    def toggle_play(self) -> None:
        if not self.songs:
            return
        song = self.current_song()
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            target = self._voice_target(song) if song else None
            if target and self.current_audio != target:
                self._play_audio(target, True)
            elif song is not None and target is None:
                self._start_voice_job(song)
            elif self.player.source().isEmpty():
                self._load_song(max(0, self.index), autoplay=True)
            else:
                self.player.play()
        self.library_win.on_song_changed()

    def next_song(self) -> None:
        if self.songs:
            self._load_song((self.index + 1) % len(self.songs), autoplay=True)

    def prev_song(self) -> None:
        if self.songs:
            self._load_song((self.index - 1) % len(self.songs), autoplay=True)

    def _on_status(self, status) -> None:
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            self.next_song()

    def current_song(self) -> dict | None:
        if 0 <= self.index < len(self.songs):
            return self.songs[self.index]
        return None

    def playback_state(self) -> tuple[float, bool, float]:
        song = self.current_song()
        if song is None:
            return 0.0, False, 0.0
        pos_ms = self.player.position()
        playing = self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState
        pos = pos_ms / 1000.0
        vals = self.envelope.get("values") or []
        fps = self.envelope.get("fps", 20) or 20
        level = 0.0
        if vals:
            x = max(0.0, pos * fps)
            i = min(len(vals) - 1, int(x))
            j = min(len(vals) - 1, i + 1)
            frac = x - int(x)
            raw = vals[i] + (vals[j] - vals[i]) * frac
            level = min(1.0, (max(0.0, raw) ** 0.8) * 0.98)
        return pos, playing, level

    def set_volume(self, value: float) -> None:
        self.audio.setVolume(value)
        self.config["volume"] = round(value, 3)
        save_config(self.config)

    # ---------- library ----------
    def reload_library(self) -> None:
        self.songs = library.load_songs()
        if self.index >= len(self.songs):
            self.index = max(0, len(self.songs) - 1)
        self.library_win.refresh()

    def import_file(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self.library_win, "选择歌曲 / MV 文件", "",
            "音视频 (*.mp3 *.m4a *.flac *.wav *.mp4 *.mkv *.webm *.mov *.avi *.ts);;所有文件 (*.*)",
        )
        if paths:
            self._run_import("file", paths)

    def import_url(self) -> None:
        url, ok = QInputDialog.getText(
            self.library_win, "导入视频链接",
            "粘贴 B 站 / YouTube 等视频页面网址：\n（会用 yt-dlp 下载音频并自动找歌词）",
        )
        if ok and url.strip():
            self._run_import("url", [url.strip()])

    def _run_import(self, kind: str, items: list[str]) -> None:
        self.library_win.set_busy(True, "准备导入 …")
        self._worker = ImportWorker(kind, items)
        self._worker.log.connect(lambda line: self.library_win.set_busy(True, line))
        self._worker.failed.connect(self._on_import_failed)
        self._worker.done.connect(self._on_import_done)
        self._worker.start()

    def _on_import_done(self, added: list[dict]) -> None:
        self.library_win.set_busy(False, f"已导入 {len(added)} 首")
        self.reload_library()
        if added:
            # find the new song by folder and play it
            target = added[-1].get("folder")
            for i, s in enumerate(self.songs):
                if s.get("folder") == target:
                    self.play_index(i)
                    break

    def _on_import_failed(self, message: str) -> None:
        self.library_win.set_busy(False, "导入失败")
        QMessageBox.warning(self.library_win, "导入失败", message)

    # ---------- menu / windows ----------
    def make_menu(self, parent: QWidget):
        from PySide6.QtWidgets import QMenu
        menu = QMenu(parent)
        menu.addAction("播放 / 暂停").triggered.connect(self.toggle_play)
        menu.addAction("上一首").triggered.connect(self.prev_song)
        menu.addAction("下一首").triggered.connect(self.next_song)
        menu.addSeparator()
        menu.addAction("打开歌单").triggered.connect(self.show_library)
        menu.addAction("导入歌曲 / 视频…").triggered.connect(self.import_file)
        menu.addAction("导入视频链接…").triggered.connect(self.import_url)
        menu.addAction("退出").triggered.connect(self.quit_app)
        return menu

    def quit_app(self) -> None:
        """Stop audio then exit.

        QtMultimedia's FFmpeg backend can block app.quit() after playback/voice
        switching; exit the process ourselves after a short grace period.
        """
        if getattr(self, "_quitting", False):
            return
        self._quitting = True
        try:
            self.player.stop()
        except Exception:
            pass
        QApplication.processEvents()
        QTimer.singleShot(350, self._force_exit)

    @staticmethod
    def _force_exit() -> None:
        try:
            sys.stdout.flush()
            sys.stderr.flush()
        except Exception:
            pass
        os._exit(0)

    def show_library(self) -> None:
        self.library_win.show()
        self.library_win.raise_()
        self.library_win.activateWindow()


class ImportWorker(QThread):
    log = Signal(str)
    done = Signal(list)
    failed = Signal(str)

    def __init__(self, kind: str, items: list[str], parent=None) -> None:
        super().__init__(parent)
        self.kind = kind
        self.items = items

    def run(self) -> None:
        added: list[dict] = []
        try:
            for item in self.items:
                if self.kind == "url":
                    added.append(library.add_from_url(item, log=self.log.emit))
                elif self.kind == "search":
                    added.append(library.search_and_add(item, log=self.log.emit))
                else:
                    added.append(library.add_song_from_file(item, log=self.log.emit))
            self.done.emit(added)
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))


class VoiceWorker(QThread):
    log = Signal(str)
    done = Signal(str)
    failed = Signal(str)

    def __init__(self, song: dict, voice_id: str, parent=None) -> None:
        super().__init__(parent)
        self.song = song
        self.voice_id = voice_id

    def run(self) -> None:
        try:
            path = voice.ensure_converted(self.song, self.voice_id, log=self.log.emit)
            self.done.emit(path)
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))


STYLE = """
QWidget { background: #151a2e; color: #e9edff; font-family: "Microsoft YaHei UI"; font-size: 13px; }
QFrame#card { background: #1b2138; border: 1px solid #2a3358; border-radius: 16px; }
QLabel#title { font-size: 17px; font-weight: 700; color: #ffd9f0; background: transparent; }
QLabel#now { color: #bfc9ff; background: transparent; }
QLabel#status { color: #8f9bc7; background: transparent; font-size: 12px; }
QListWidget { background: #161b30; border: 1px solid #2a3358; border-radius: 12px; padding: 6px; outline: none; }
QListWidget::item { padding: 8px 10px; border-radius: 8px; color: #dfe6ff; }
QListWidget::item:selected { background: #3a2f66; color: #ffe0f4; }
QListWidget::item:hover { background: #232b4d; }
QPushButton { background: #2a3358; border: 1px solid #404d8a; border-radius: 10px; padding: 7px 12px; color: #eef2ff; }
QPushButton:hover { background: #36427c; }
QPushButton:pressed { background: #222b4d; }
QPushButton:disabled { color: #6b76a3; background: #1c2238; }
QSlider::groove:horizontal { height: 4px; background: #2a3358; border-radius: 2px; }
QSlider::handle:horizontal { width: 14px; margin: -5px 0; border-radius: 7px; background: #ff9ecb; }
"""


class LibraryWindow(QWidget):
    def __init__(self, app: "PlayerApp") -> None:
        super().__init__(None)
        self.app = app
        self.setWindowTitle("咕咕嘎嘎 · 歌单")
        self.resize(470, 620)
        self.setStyleSheet(STYLE)

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        header = QHBoxLayout()
        title = QLabel("咕咕嘎嘎 · 歌单")
        title.setObjectName("title")
        header.addWidget(title)
        header.addStretch(1)
        root.addLayout(header)

        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(14, 12, 14, 12)
        card_layout.setSpacing(8)
        self.now_label = QLabel("未在播放")
        self.now_label.setObjectName("now")
        self.now_label.setWordWrap(True)
        card_layout.addWidget(self.now_label)

        controls = QHBoxLayout()
        controls.setSpacing(8)
        self.btn_prev = QPushButton("⏮")
        self.btn_play = QPushButton("▶ 播放")
        self.btn_next = QPushButton("⏭")
        for b in (self.btn_prev, self.btn_play, self.btn_next):
            controls.addWidget(b)
        controls.addStretch(1)
        self.time_label = QLabel("0:00 / 0:00")
        self.time_label.setObjectName("status")
        controls.addWidget(self.time_label)
        card_layout.addLayout(controls)

        vol_row = QHBoxLayout()
        vol_label = QLabel("音量")
        vol_label.setObjectName("status")
        vol_row.addWidget(vol_label)
        self.vol = QSlider(Qt.Orientation.Horizontal)
        self.vol.setRange(0, 100)
        self.vol.setValue(int(app.audio.volume() * 100))
        vol_row.addWidget(self.vol, 1)
        card_layout.addLayout(vol_row)

        voice_row = QHBoxLayout()
        voice_label = QLabel("歌手音色")
        voice_label.setObjectName("status")
        voice_row.addWidget(voice_label)
        self.voice_combo = QComboBox()
        for v in app.voices:
            self.voice_combo.addItem(v["name"], v["id"])
        idx = self.voice_combo.findData(app.voice_id)
        if idx >= 0:
            self.voice_combo.setCurrentIndex(idx)
        voice_row.addWidget(self.voice_combo, 1)
        card_layout.addLayout(voice_row)

        lrc_row = QHBoxLayout()
        lrc_label = QLabel("歌词提前/延后")
        lrc_label.setObjectName("status")
        lrc_row.addWidget(lrc_label)
        self.btn_lrc_minus = QPushButton("−0.5s")
        self.btn_lrc_reset = QPushButton("归零")
        self.btn_lrc_plus = QPushButton("+0.5s")
        self.lrc_label = QLabel("0.0s")
        self.lrc_label.setObjectName("status")
        for w in (self.btn_lrc_minus, self.lrc_label, self.btn_lrc_plus, self.btn_lrc_reset):
            lrc_row.addWidget(w)
        lrc_row.addStretch(1)
        card_layout.addLayout(lrc_row)
        root.addWidget(card)

        search_row = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("搜歌：歌名 或 歌名 歌手，回车从 B 站找音频导入")
        self.btn_search = QPushButton("搜索导入")
        search_row.addWidget(self.search_edit, 1)
        search_row.addWidget(self.btn_search)
        root.addLayout(search_row)

        self.list = QListWidget()
        self.list.setSpacing(2)
        root.addWidget(self.list, 1)

        row = QHBoxLayout()
        self.btn_import_file = QPushButton("导入文件 / MV…")
        self.btn_import_url = QPushButton("导入视频链接…")
        self.btn_open_dir = QPushButton("曲库文件夹")
        row.addWidget(self.btn_import_file)
        row.addWidget(self.btn_import_url)
        row.addStretch(1)
        row.addWidget(self.btn_open_dir)
        root.addLayout(row)

        self.status_label = QLabel("双击角色也能打开这个窗口；右键角色可播放/暂停、切歌、退出。")
        self.status_label.setObjectName("status")
        self.status_label.setWordWrap(True)
        root.addWidget(self.status_label)

        # wiring
        self.btn_play.clicked.connect(app.toggle_play)
        self.btn_prev.clicked.connect(app.prev_song)
        self.btn_next.clicked.connect(app.next_song)
        self.vol.valueChanged.connect(lambda v: app.set_volume(v / 100.0))
        self.btn_import_file.clicked.connect(app.import_file)
        self.btn_import_url.clicked.connect(app.import_url)
        self.btn_open_dir.clicked.connect(self._open_dir)
        self.list.itemClicked.connect(self._on_item_clicked)
        self.voice_combo.currentIndexChanged.connect(self._on_voice_changed)
        self.btn_search.clicked.connect(self._do_search)
        self.search_edit.returnPressed.connect(self._do_search)
        self.btn_lrc_minus.clicked.connect(lambda: app.adjust_lrc_offset(-0.5))
        self.btn_lrc_plus.clicked.connect(lambda: app.adjust_lrc_offset(0.5))
        self.btn_lrc_reset.clicked.connect(lambda: app.adjust_lrc_offset(0.0, reset=True))
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(250)
        self.refresh()

    def _open_dir(self) -> None:
        library.LIB_DIR.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(str(library.LIB_DIR))  # noqa: S606
        except Exception:
            pass

    def _on_item_clicked(self, item: QListWidgetItem) -> None:
        self.app.play_index(self.list.row(item))

    def _on_voice_changed(self, index: int) -> None:
        voice_id = self.voice_combo.itemData(index)
        if voice_id and voice_id != self.app.voice_id:
            self.app.set_voice(voice_id)

    def _do_search(self) -> None:
        query = self.search_edit.text().strip()
        if not query:
            return
        self.app._run_import("search", [query])

    def refresh(self) -> None:
        self.list.clear()
        for i, song in enumerate(self.app.songs):
            title = song.get("title") or "未命名"
            artist = song.get("artist") or ""
            dur = fmt_time(song.get("duration") or 0)
            text = f"♪ {title}\n    {artist}  ·  {dur}" if artist else f"♪ {title}\n    {dur}"
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, song.get("folder"))
            self.list.addItem(item)
        if 0 <= self.app.index < self.list.count():
            self.list.setCurrentRow(self.app.index)
        self.on_song_changed()

    def on_song_changed(self) -> None:
        idx = self.voice_combo.findData(self.app.voice_id)
        if idx >= 0 and idx != self.voice_combo.currentIndex():
            self.voice_combo.blockSignals(True)
            self.voice_combo.setCurrentIndex(idx)
            self.voice_combo.blockSignals(False)
        song = self.app.current_song()
        if song is None:
            self.now_label.setText("曲库是空的：点下面的「导入文件 / MV…」「导入视频链接…」或上面的搜索框")
            self.btn_play.setText("▶ 播放")
            return
        title = song.get("title") or "未命名"
        artist = song.get("artist") or ""
        v = voice.voice_by_id(self.app.voice_id) or {"name": ""}
        suffix = f"（{v.get('name')} 音色）" if self.app.voice_id != "original" else ""
        self.now_label.setText(f"正在播放：{title}" + (f" — {artist}" if artist else "") + suffix)
        playing = self.app.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState
        self.btn_play.setText("⏸ 暂停" if playing else "▶ 播放")
        if 0 <= self.app.index < self.list.count() and self.list.currentRow() != self.app.index:
            self.list.setCurrentRow(self.app.index)
        off = float(song.get("lrc_offset") or 0.0)
        self.lrc_label.setText(f"{off:+.1f}s" if off else "0.0s")

    def _tick(self) -> None:
        song = self.app.current_song()
        if song is None:
            return
        pos = self.app.player.position() / 1000.0
        self.time_label.setText(f"{fmt_time(pos)} / {fmt_time(song.get('duration') or 0)}")

    def set_busy(self, busy: bool, message: str) -> None:
        self.status_label.setText(message)
        for btn in (self.btn_import_file, self.btn_import_url, self.btn_play, self.btn_prev,
                    self.btn_next, self.btn_search, self.btn_open_dir,
                    self.btn_lrc_minus, self.btn_lrc_plus, self.btn_lrc_reset):
            btn.setEnabled(not busy)
        self.voice_combo.setEnabled(not busy)
        self.search_edit.setEnabled(not busy)
        self.list.setEnabled(not busy)

    def closeEvent(self, event) -> None:  # noqa: N802
        # closing the playlist keeps the pet running; quit from the pet menu
        event.ignore()
        self.hide()


def make_icon():
    from PySide6.QtGui import QIcon, QPixmap

    for name in ("tomori_head.png", "base.png", "eyes_open_mouth_closed.png"):
        sprite_path = HERE / "assets" / "tomori" / name
        if sprite_path.is_file():
            pm = QPixmap(str(sprite_path))
            if not pm.isNull():
                return QIcon(pm.scaledToHeight(128, Qt.TransformationMode.SmoothTransformation))
    from stage import draw_penguin

    pm = QPixmap(128, 128)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    draw_penguin(painter, 64, 120, 0.0, 0.15, 0.0, 0.5)
    painter.end()
    return QIcon(pm)


def main() -> int:
    app = QApplication(sys.argv)
    QApplication.setApplicationDisplayName("咕咕嘎嘎")
    try:
        app.setWindowIcon(make_icon())
    except Exception:
        pass
    _ = PlayerApp()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
