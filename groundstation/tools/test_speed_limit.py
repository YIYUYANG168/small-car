# -*- coding: utf-8 -*-
"""无硬件自检：最大速度上限是否同时作用于 GOTO 与手动速度指令。"""
import math
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if os.name == "nt":
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")

HERE = os.path.dirname(os.path.abspath(__file__))
GS = os.path.dirname(HERE)
sys.path.insert(0, GS)

from PyQt5.QtWidgets import QApplication  # noqa: E402
from main import MainWindow  # noqa: E402
import config  # noqa: E402


class DummyWorker:
    def __init__(self):
        self.calls = []

    def send_velocity(self, v, w, vmax):
        self.calls.append(("vel", v, w, vmax))

    def send_goto(self, x, y, vmax):
        self.calls.append(("goto", x, y, vmax))

    def send_stop(self):
        self.calls.append(("stop",))

    def send_reset(self):
        self.calls.append(("reset",))


def main():
    app = QApplication(sys.argv)
    w = MainWindow()
    # 初始默认：上限 300，手动 v 默认 200；w 上限 = (300-200)/(70mm) 换算的 deg/s
    assert w.spin_vmax.value() == 300
    assert w.spin_v.value() == 200
    assert w.spin_v.maximum() == 300 and w.spin_v.minimum() == -300
    assert w.spin_w.maximum() == int(math.degrees((300 - 200) / (config.TRACK_WIDTH_MM / 2)))
    assert w.spin_w.maximum() > 0

    # 把全局限速拉到 100：手动 v 自动被压到 100；v=100 时满速前进不允许再叠加转向
    w.spin_vmax.setValue(100)
    assert w.spin_v.maximum() == 100 and w.spin_v.minimum() == -100
    assert w.spin_v.value() == 100
    assert w.spin_w.maximum() == 0 and w.spin_w.value() == 0

    # v=50 时 w 上限按 |v|+|w|·(轮距/2) ≤ 100 换算
    w.spin_v.setValue(50)
    wlim = int(math.degrees((100 - 50) / (config.TRACK_WIDTH_MM / 2)))
    assert w.spin_w.maximum() == wlim, (w.spin_w.maximum(), wlim)
    w.spin_w.setValue(9999)
    assert w.spin_w.value() == wlim

    w.worker = DummyWorker()
    w.on_velocity()
    assert w.worker.calls[-1] == ("vel", 50, wlim, 100), w.worker.calls[-1]
    # 手动 v 为负时同样受限
    w.spin_v.setValue(-50)
    w.spin_w.setValue(-9999)
    w.on_velocity()
    assert w.worker.calls[-1] == ("vel", -50, -wlim, 100), w.worker.calls[-1]

    # 全局限速恢复 300；点击地图 GOTO 仍用上限作巡航速度
    w.spin_vmax.setValue(300)
    assert w.spin_v.maximum() == 300
    expected_w = int(math.degrees((300 - abs(w.spin_v.value())) / (config.TRACK_WIDTH_MM / 2)))
    assert w.spin_w.maximum() == expected_w, (w.spin_w.maximum(), expected_w)
    w.spin_v.setValue(200)
    w.on_target_clicked(1000, 500)
    assert w.worker.calls[-1] == ("goto", 1000, 500, 300), w.worker.calls[-1]

    # 检查实际轮目标：v=200, w 取上限时两个轮子的目标速度绝对值均 <= 300 mm/s
    wlim_rad = math.radians(w.spin_w.maximum())
    half = config.TRACK_WIDTH_MM / 2
    for v, wdeg in ((200, w.spin_w.maximum()), (0, w.spin_w.maximum()), (-200, w.spin_w.maximum())):
        wr = math.radians(wdeg)
        assert abs(v - wr * half) <= 300.001 and abs(v + wr * half) <= 300.001

    print("SPEED_LIMIT_TEST_OK", "wlimit(v=50,vmax=100)=", wlim, "dps",
          "| default wmax=", w.spin_w.maximum())
    return 0


if __name__ == "__main__":
    sys.exit(main())
