# -*- coding: utf-8 -*-
"""离屏渲染地面站主界面并喂入一段模拟遥测，生成 docs/groundstation_preview.png（仅用于预览/自检）。"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GS = os.path.dirname(HERE)
ROOT = os.path.dirname(GS)
sys.path.insert(0, GS)

from PyQt5.QtWidgets import QApplication  # noqa: E402
from main import MainWindow  # noqa: E402


def main():
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()

    app.processEvents()
    # 一段“直线 -> 左转 90° 圆弧”的模拟遥测
    for i in range(0, 61):
        x = 10.0 * i
        w.on_telemetry(dict(x=x, y=0.0, yaw=0.0, v=200, vL=200, vR=200, status=1))
    for i in range(1, 61):
        a = math.radians(-90.0 + 90.0 * i / 60.0)
        x = 600.0 + 250.0 * math.cos(a)
        y = 250.0 + 250.0 * math.sin(a)
        yaw = 90.0 * i / 60.0  # 切线方向：圆弧起点朝 +x，终点朝 +y
        w.on_telemetry(dict(x=x, y=y, yaw=yaw, v=200, vL=176, vR=224, status=1))
    w.radar.target = (850.0, 450.0)
    w.radar.update()
    w.spin_vmax.setValue(300)
    app.processEvents()

    out = os.path.join(ROOT, "docs", "groundstation_preview.png")
    ok = w.grab().save(out, "PNG")
    print("saved", out, "ok=", ok)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
