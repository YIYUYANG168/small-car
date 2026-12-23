# -*- coding: utf-8 -*-
"""雷达式实时轨迹显示控件（QPainter 绘制，无第三方绘图依赖）。"""
import math

from PyQt5.QtCore import Qt, QPointF, pyqtSignal
from PyQt5.QtGui import QPainter, QPen, QColor, QFont, QPolygonF, QBrush
from PyQt5.QtWidgets import QWidget


class RadarWidget(QWidget):
    """以原点为中心、Y 轴向上的小地图；x/y 单位 mm，yaw 单位度。"""

    targetClicked = pyqtSignal(float, float)

    def __init__(self, range_mm: float = 3000.0, parent=None):
        super().__init__(parent)
        self.range_mm = float(range_mm)
        self.x = 0.0
        self.y = 0.0
        self.yaw = 0.0
        self.trail = []          # [(x, y), ...]
        self.target = None       # (x, y) 目标点
        self.setMinimumSize(480, 480)

    # ---- 数据接口 ----
    def update_state(self, x, y, yaw):
        self.x = float(x)
        self.y = float(y)
        self.yaw = float(yaw)
        self.trail.append((self.x, self.y))
        if len(self.trail) > 3000:
            self.trail = self.trail[-3000:]
        self.update()

    def clear_trail(self):
        self.trail = []
        self.target = None
        self.update()

    # ---- 坐标变换 ----
    def _scale(self):
        side = min(self.width(), self.height())
        radius = side * 0.5 - 30.0
        return max(radius, 1.0) / self.range_mm

    def _world_to_px(self, wx, wy):
        cx = self.width() / 2.0
        cy = self.height() / 2.0
        s = self._scale()
        return cx + wx * s, cy - wy * s

    def _px_to_world(self, px, py):
        cx = self.width() / 2.0
        cy = self.height() / 2.0
        s = self._scale()
        return (px - cx) / s, (cy - py) / s

    # ---- 绘制 ----
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(10, 22, 12))

        cx = self.width() / 2.0
        cy = self.height() / 2.0
        s = self._scale()
        R = self.range_mm * s

        # 网格环与十字线
        p.setPen(QPen(QColor(0, 120, 0), 1))
        for i in range(1, 5):
            r = R * i / 4.0
            p.drawEllipse(QPointF(cx, cy), r, r)
        p.drawLine(QPointF(cx - R, cy), QPointF(cx + R, cy))
        p.drawLine(QPointF(cx, cy - R), QPointF(cx, cy + R))

        p.setPen(QColor(0, 200, 0))
        p.setFont(QFont("Consolas", 8))
        for i in range(1, 5):
            mm = self.range_mm * i / 4.0
            p.drawText(QPointF(cx + 4, cy - R * i / 4.0 - 2), f"{mm:.0f}mm")

        # 轨迹
        if len(self.trail) > 1:
            p.setPen(QPen(QColor(0, 220, 120), 2))
            pts = [QPointF(*self._world_to_px(x, y)) for x, y in self.trail]
            for i in range(1, len(pts)):
                p.drawLine(pts[i - 1], pts[i])

        # 目标点
        if self.target is not None:
            tx, ty = self._world_to_px(*self.target)
            p.setPen(QPen(QColor(255, 80, 80), 2))
            p.drawLine(QPointF(tx - 8, ty), QPointF(tx + 8, ty))
            p.drawLine(QPointF(tx, ty - 8), QPointF(tx, ty + 8))
            p.drawEllipse(QPointF(tx, ty), 10, 10)

        # 小车（三角形，尖端指向航向）
        px, py = self._world_to_px(self.x, self.y)
        p.save()
        p.translate(px, py)
        p.rotate(-self.yaw)  # 世界 yaw 逆时针为正；屏幕坐标 y 向下，先取反
        p.setPen(QPen(QColor(255, 255, 0), 2))
        p.setBrush(QBrush(QColor(255, 255, 0, 80)))
        p.drawPolygon(QPolygonF([
            QPointF(12, 0), QPointF(-8, 7), QPointF(-8, -7),
        ]))
        p.restore()

        # 原点
        p.setPen(QPen(QColor(180, 180, 180), 1))
        p.setBrush(QBrush(QColor(180, 180, 180)))
        p.drawEllipse(QPointF(cx, cy), 2, 2)

        # 状态文字
        p.setPen(QColor(200, 200, 200))
        p.setFont(QFont("Consolas", 9))
        p.drawText(10, 20, f"x={self.x:.0f}mm  y={self.y:.0f}mm  yaw={self.yaw:.1f}deg")
        p.drawText(10, 38, "左键点击地图发送 GOTO 目标")

        p.end()

    # ---- 交互：点击地图选择目标点 ----
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            wx, wy = self._px_to_world(event.x(), event.y())
            if math.hypot(wx, wy) <= self.range_mm:
                self.target = (wx, wy)
                self.targetClicked.emit(wx, wy)
                self.update()
