"""自检 2：原声播放 → 切到小黄人变声（DSP，秒级）→ 切回原声 → 渲染窗口图。"""
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication

import pet_app

T0 = time.perf_counter()


def log(tag, *args):
    print(f"[{time.perf_counter() - T0:5.2f}s] [{tag}]", *args, flush=True)


def render_widget(widget, path: str) -> None:
    pm = QPixmap(widget.size())
    pm.fill(Qt.GlobalColor.transparent)
    widget.render(pm)
    pm.save(path)


def main() -> int:
    app = QApplication(sys.argv)
    pa = pet_app.PlayerApp()
    pa.voice_id = "original"
    log("loaded", "voice", pa.voice_id, "index", pa.index)

    def step_report(tag):
        song = pa.current_song()
        log(tag, f"playing={pa.player.playbackState()} pos={pa.player.position()} voice={pa.voice_id} "
                 f"audio={Path(pa.current_audio).name if pa.current_audio else ''} "
                 f"title={song.get('title') if song else None}")

    def start():
        pa.play_index(0)
        log("start", "play_index(0)")

    def step_voice():
        pa.set_voice("minion")

    def after_voice():
        step_report("after-voice")
        render_widget(pa.overlay, str(HERE / "shot_pet2.png"))
        render_widget(pa.library_win, str(HERE / "shot_library2.png"))
        log("shots saved")

    def back():
        pa.set_voice("original")

    def finish():
        log("finish", "quit_app()")
        pa.quit_app()

    def quit_now():
        log("fallback quit")
        app.quit()

    QTimer.singleShot(600, start)
    QTimer.singleShot(1800, lambda: step_report("original"))
    QTimer.singleShot(2400, step_voice)
    QTimer.singleShot(6200, after_voice)
    QTimer.singleShot(7000, back)
    QTimer.singleShot(8800, lambda: step_report("back-original"))
    QTimer.singleShot(9600, finish)
    QTimer.singleShot(14000, lambda: (log("FORCE EXIT"), __import__("os")._exit(0)))
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
