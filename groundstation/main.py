# -*- coding: utf-8 -*-
"""地面站主界面：雷达显示 + 遥测 + 遥控指令 + CSV 录制。"""
import csv
import math
import os
import sys
import time

from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QComboBox, QSpinBox, QFileDialog, QMessageBox,
)
import serial.tools.list_ports

import config
from radar import RadarWidget
from serial_worker import SerialWorker


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AEAI 无人机考核 · 地面站")
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))
        self.resize(1040, 720)

        self.worker = None
        self._rec_file = None
        self._rec_writer = None

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)

        self.radar = RadarWidget(range_mm=config.RADAR_RANGE_MM)
        self.radar.targetClicked.connect(self.on_target_clicked)
        root.addWidget(self.radar, stretch=1)

        panel = QVBoxLayout()
        root.addLayout(panel)

        # 串口连接
        panel.addWidget(QLabel("串口（HC-05 蓝牙出站口 · 115200 8N1）"))
        self.port_combo = QComboBox()
        self.refresh_ports()
        self.port_combo.setToolTip(
            "HC-05 配对后由 Windows 生成的蓝牙“传出/Outgoing”串口，本机为 COM7。\n"
            "COM6 是 CH340 USB 串口，COM8 是蓝牙传入口，都不是地面站要用的口。\n"
            "换电脑/重新配对后点「刷新」重新选择，默认口在 config.py 的 SERIAL_PORT。"
        )
        panel.addWidget(self.port_combo)

        self.btn_connect = QPushButton("连接")
        self.btn_connect.clicked.connect(self.toggle_connect)
        panel.addWidget(self.btn_connect)

        self.lbl_status = QLabel("未连接")
        panel.addWidget(self.lbl_status)

        # 遥测显示
        panel.addWidget(QLabel("遥测"))
        self.lbl_x = QLabel("x: --")
        self.lbl_y = QLabel("y: --")
        self.lbl_yaw = QLabel("yaw: --")
        self.lbl_v = QLabel("v: --")
        self.lbl_vl = QLabel("vL: --")
        self.lbl_vr = QLabel("vR: --")
        self.lbl_state = QLabel("状态: --")
        for w in (self.lbl_x, self.lbl_y, self.lbl_yaw, self.lbl_v,
                  self.lbl_vl, self.lbl_vr, self.lbl_state):
            f = w.font()
            f.setPointSize(11)
            w.setFont(f)
            panel.addWidget(w)

        # 控制
        panel.addWidget(QLabel("最大速度上限 (mm/s)（全局限速）"))
        self.spin_vmax = QSpinBox()
        self.spin_vmax.setRange(50, config.VEL_MAX_MM_S)
        self.spin_vmax.setValue(300)
        self.spin_vmax.setToolTip(
            "全局限速（下次发送指令生效）：\n"
            "1) 点击地图发送 GOTO 时，作为巡航速度 vmax；\n"
            "2) 手动速度指令也受它限制：|v| ≤ 上限，且\n"
            "   |v| + |w|·(轮距/2) ≤ 上限，两个轮的目标线速度\n"
            "   都不超过上限。改上限或手动 v 后 w 的可调范围会自动更新。\n"
            "   固件收到指令后还会再限幅一次。"
        )
        panel.addWidget(self.spin_vmax)

        self.btn_stop = QPushButton("急停")
        self.btn_stop.clicked.connect(self.on_stop)
        panel.addWidget(self.btn_stop)

        self.btn_reset = QPushButton("复位里程计/航向")
        self.btn_reset.clicked.connect(self.on_reset)
        panel.addWidget(self.btn_reset)

        self.btn_clear = QPushButton("清除轨迹")
        self.btn_clear.clicked.connect(self.radar.clear_trail)
        panel.addWidget(self.btn_clear)

        # 手动速度指令
        panel.addWidget(QLabel("手动 v(mm/s) / w(deg/s)"))
        row = QHBoxLayout()
        self.spin_v = QSpinBox()
        self.spin_v.setRange(-self.spin_vmax.value(), self.spin_vmax.value())
        self.spin_v.setValue(200)
        self.spin_v.setToolTip("手动线速度 mm/s；范围随“最大速度上限”变化。\n改 v 后 w 的可调范围同步更新。")
        self.spin_w = QSpinBox()
        self.spin_w.setRange(-self._w_limit_dps(self.spin_vmax.value(), self.spin_v.value()),
                             self._w_limit_dps(self.spin_vmax.value(), self.spin_v.value()))
        self.spin_w.setValue(0)
        self.spin_w.setToolTip(
            "手动角速度 deg/s；范围按全局限速与当前 v 换算：\n"
            "|v| + |w|·(轮距/2) ≤ 上限，\n"
            "保证两个轮的目标线速度都不超过上限"
        )
        row.addWidget(self.spin_v)
        row.addWidget(self.spin_w)
        panel.addLayout(row)
        self.spin_v.valueChanged.connect(self._on_v_changed)
        self.spin_vmax.valueChanged.connect(self._on_vmax_changed)
        self.btn_vel = QPushButton("发送速度指令")
        self.btn_vel.clicked.connect(self.on_velocity)
        panel.addWidget(self.btn_vel)

        # CSV 录制
        self.btn_rec = QPushButton("开始录制CSV")
        self.btn_rec.clicked.connect(self.toggle_recording)
        panel.addWidget(self.btn_rec)

        panel.addStretch()

    # ---- 串口 ----
    def refresh_ports(self):
        previous = self.port_combo.currentData() if hasattr(self, "port_combo") else None
        self.port_combo.clear()
        ports = list(serial.tools.list_ports.comports())
        # 把 config.py 里配置的默认口（本机 COM7 = HC-05 蓝牙出站口）排到最前面并默认选中；其余口保留供切换。
        ports.sort(key=lambda p: 0 if p.device == config.SERIAL_PORT else 1)
        for p in ports:
            desc = getattr(p, "description", "") or ""
            label = f"{p.device} — {desc}" if desc else p.device
            self.port_combo.addItem(label, p.device)
        if not ports:
            self.port_combo.addItem(f"{config.SERIAL_PORT}（未检测到串口，请检查蓝牙/驱动后刷新）", config.SERIAL_PORT)
        target = previous or config.SERIAL_PORT
        idx = self.port_combo.findData(target)
        if idx < 0:
            idx = self.port_combo.findData(config.SERIAL_PORT)
        if idx >= 0:
            self.port_combo.setCurrentIndex(idx)

    def toggle_connect(self):
        if self.worker is not None:
            self.worker.stop()
            self.worker = None
            self.btn_connect.setText("连接")
            self.lbl_status.setText("未连接")
            return
        port = self.port_combo.currentData() or self.port_combo.currentText()
        if not port:
            return
        self.worker = SerialWorker(port, config.BAUDRATE)
        self.worker.telemetry.connect(self.on_telemetry)
        self.worker.status.connect(self.lbl_status.setText)
        self.worker.error.connect(self.on_error)
        self.worker.start()
        self.btn_connect.setText("断开")

    def on_error(self, msg):
        self.lbl_status.setText("错误: " + msg)

    def on_telemetry(self, d):
        self.radar.update_state(d["x"], d["y"], d["yaw"])
        self.lbl_x.setText(f"x: {d['x']} mm")
        self.lbl_y.setText(f"y: {d['y']} mm")
        self.lbl_yaw.setText(f"yaw: {d['yaw']:.2f}°")
        self.lbl_v.setText(f"v: {d['v']} mm/s")
        self.lbl_vl.setText(f"vL: {d['vL']} mm/s")
        self.lbl_vr.setText(f"vR: {d['vR']} mm/s")
        st = {0: "IDLE", 1: "GOTO", 2: "VELOCITY"}.get(d["status"], str(d["status"]))
        self.lbl_state.setText(f"状态: {st}")
        if self._rec_writer is not None:
            self._rec_writer.writerow([
                time.time(), d["x"], d["y"], d["yaw"],
                d["v"], d["vL"], d["vR"], d["status"],
            ])
            self._rec_file.flush()

    # ---- 指令 ----
    def _need_conn(self) -> bool:
        if self.worker is None:
            QMessageBox.information(self, "提示", "请先连接串口")
            return False
        return True

    def on_target_clicked(self, x, y):
        if self._need_conn():
            self.worker.send_goto(x, y, self.spin_vmax.value())

    def on_stop(self):
        if self._need_conn():
            self.worker.send_stop()

    def on_reset(self):
        if self._need_conn():
            self.worker.send_reset()
            self.radar.clear_trail()

    @staticmethod
    def _w_limit_dps(vmax: int, v: int = 0) -> int:
        """全局限速换算出的最大角速度（deg/s）。

        差速运动单轮目标速度 = v ± w·轮距/2，因此
        max(|vL|, |vR|) = |v| + |w|·轮距/2 ≤ vmax。
        """
        remaining = max(0.0, float(vmax) - abs(float(v)))
        w_rad = remaining / (config.TRACK_WIDTH_MM * 0.5)
        return int(math.degrees(w_rad))

    def _sync_w_limit(self):
        wlim = self._w_limit_dps(self.spin_vmax.value(), self.spin_v.value())
        self.spin_w.setRange(-wlim, wlim)

    def _on_v_changed(self, _v: int):
        self._sync_w_limit()

    def _on_vmax_changed(self, vmax: int):
        """上限变化后同步收紧/放宽手动速度控件的可调范围。"""
        self.spin_v.setRange(-vmax, vmax)
        self._sync_w_limit()

    def on_velocity(self):
        if not self._need_conn():
            return
        vmax = self.spin_vmax.value()
        v = max(-vmax, min(vmax, self.spin_v.value()))
        wlim = self._w_limit_dps(vmax, v)
        w = max(-wlim, min(wlim, self.spin_w.value()))
        if v != self.spin_v.value():
            self.spin_v.setValue(v)
        if w != self.spin_w.value():
            self.spin_w.setValue(w)
        self.worker.send_velocity(v, w, vmax)

    # ---- CSV 录制 ----
    def toggle_recording(self):
        if self._rec_file is not None:
            self._rec_file.close()
            self._rec_file = None
            self._rec_writer = None
            self.btn_rec.setText("开始录制CSV")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "保存遥测CSV", "telemetry.csv", "CSV Files (*.csv)")
        if not path:
            return
        self._rec_file = open(path, "w", newline="", encoding="utf-8")
        self._rec_writer = csv.writer(self._rec_file)
        self._rec_writer.writerow([
            "time", "x_mm", "y_mm", "yaw_deg",
            "v_mm_s", "vL_mm_s", "vR_mm_s", "status",
        ])
        self.btn_rec.setText("停止录制CSV")

    def closeEvent(self, event):
        if self.worker is not None:
            self.worker.stop()
            self.worker = None
        if self._rec_file is not None:
            self._rec_file.close()
        event.accept()


def main():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("AEAI.GroundStation")
        except Exception:
            pass
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
