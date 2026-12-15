"""自检：起窗口、播放 3 秒、打印播放状态并把窗口渲染成 PNG。"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication

import pet_app


def render_widget(widget, path: str) -> None:
    pm = QPixmap(widget.size())
    pm.fill(Qt.GlobalColor.transparent)
    widget.render(pm)
    pm.save(path)


def main() -> int:
    app = QApplication(sys.argv)
    pa = pet_app.PlayerApp()
    pa.voice_id = "original"
    pa.play_index(0)

    def report():
        st = pa.player.playbackState()
        print("state:", st, "| pos_ms:", pa.player.position(), "| dur_ms:", pa.player.duration(),
              "| err:", repr(pa.player.errorString()), "| vol:", pa.audio.volume(), flush=True)

    def shot():
        render_widget(pa.overlay, str(HERE / "shot_pet.png"))
        render_widget(pa.library_win, str(HERE / "shot_library.png"))
        print("shots saved", flush=True)

    QTimer.singleShot(2500, report)
    QTimer.singleShot(2900, shot)
    QTimer.singleShot(3500, pa.quit_app)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
