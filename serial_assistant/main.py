# -*- coding: utf-8 -*-
"""AEAI 简易串口助手（PyQt5 + pyserial）。

功能：
  - 串口枚举 / 刷新，波特率 9600~921600（固定 8N1）
  - 文本或 HEX 发送、文本或 HEX 显示接收、发送回显
  - 行尾选择（CRLF / LF / CR / 无）、发送历史（↑↓）
  - 清空 / 保存日志
  - HC-05 AT 模式快捷指令（单独按 AT 指令自动加 CRLF，不受行尾下拉影响）

直接运行：  python main.py
也可以双击同目录的「启动串口助手.bat」。
"""

import codecs
import datetime
import re
import sys
from pathlib import Path

import serial
import serial.tools.list_ports
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor, QFont, QIcon, QTextCharFormat, QTextCursor
from PyQt5.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFileDialog, QGridLayout, QGroupBox,
    QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit,
    QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)


APP_TITLE = "AEAI 串口助手"
BAUD_CHOICES = ["9600", "19200", "38400", "57600", "115200", "230400", "460800", "921600"]
DEFAULT_BAUD = "38400"          # HC-05 按住按键上电的 AT 模式通常 38400；改过 AT+UART 后也可试 115200；地面站数据模式用 115200
MAX_HISTORY = 30
POLL_MS = 15

# 行尾：显示名、实际字节
EOL_CHOICES = [
    ("CRLF (\\r\\n)", b"\r\n"),
    ("LF (\\n)", b"\n"),
    ("CR (\\r)", b"\r"),
    ("无行尾", b""),
]

# HC-05 AT 模式快捷指令（点击后发送「指令 + CRLF」）
AT_COMMANDS = [
    ("AT", "AT"),
    ("版本", "AT+VERSION?"),
    ("设为从机", "AT+ROLE=0"),
    ("查角色", "AT+ROLE?"),
    ("数据波特率 115200", "AT+UART=115200,0,0"),
    ("查波特率", "AT+UART?"),
    ("配对码 1234", "AT+PSWD=1234"),
    ("查配对码", "AT+PSWD?"),
    ("改名 AEAI_CAR", "AT+NAME=AEAI_CAR"),
    ("查名称", "AT+NAME?"),
    ("查地址", "AT+ADDR?"),
    ("重启", "AT+RESET"),
]

RX_COLOR = "#e2e8f0"
TX_COLOR = "#60a5fa"
MARKER_COLOR = "#94a3b8"

APP_QSS = """
QMainWindow, QWidget#central { background: #f3f4f6; }
QWidget { font-family: "Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI", sans-serif; font-size: 10pt; color: #0f172a; }
QGroupBox {
    background: #ffffff;
    border: 1px solid #d5dbe3;
    border-radius: 6px;
    margin-top: 13px;
    padding: 8px 8px 6px 8px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 10px;
    padding: 0 4px;
    color: #475569;
    font-weight: 600;
}
QPushButton {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 4px;
    padding: 5px 12px;
    min-height: 18px;
}
QPushButton:hover { background: #f1f5f9; }
QPushButton:pressed { background: #e2e8f0; }
QPushButton:disabled { color: #94a3b8; background: #f1f5f9; border-color: #e2e8f0; }
QPushButton#btnOpen {
    background: #2563eb; color: #ffffff; border: 1px solid #2563eb; font-weight: 600;
}
QPushButton#btnOpen:hover { background: #1d4ed8; }
QPushButton#btnOpen:disabled { background: #93c5fd; border-color: #93c5fd; color: #ffffff; }
QPushButton#btnSend {
    background: #0f766e; color: #ffffff; border: 1px solid #0f766e; font-weight: 600; padding: 5px 22px;
}
QPushButton#btnSend:hover { background: #115e59; }
QPushButton#atBtn {
    background: #eff6ff; color: #1e3a8a; border: 1px solid #bfdbfe; padding: 4px 4px;
}
QPushButton#atBtn:hover { background: #dbeafe; }
QComboBox, QLineEdit {
    background: #ffffff; border: 1px solid #cbd5e1; border-radius: 4px;
    padding: 4px 6px; min-height: 20px;
    selection-background-color: #2563eb; selection-color: #ffffff;
}
QComboBox:disabled { color: #475569; background: #f8fafc; }
QComboBox::drop-down { border: none; width: 20px; }
QCheckBox { spacing: 5px; }
QLabel#lblState { font-weight: 600; }
QLabel#lblTip { color: #64748b; }
QLabel#lblCounters { color: #475569; }
QPlainTextEdit#rxView {
    background: #0b1220; color: #e2e8f0;
    border: 1px solid #1e293b; border-radius: 5px;
    font-family: Consolas, "Cascadia Mono", "Microsoft YaHei UI", monospace;
    font-size: 11pt; padding: 5px;
    selection-background-color: #334155; selection-color: #ffffff;
}
QStatusBar { color: #475569; }
"""


def parse_hex(text):
    """把 'AA 55 0D 0A' / 'AA550D0A' / '0xAA,0x55' 解析为 bytes；不合法抛 ValueError。"""
    s = re.sub(r"0[xX]", "", text or "")
    s = re.sub(r"[\s,;:_-]+", "", s)
    if not s:
        raise ValueError("请输入要发送的 HEX 数据，例如：AA 55 01 02")
    if len(s) % 2 != 0:
        raise ValueError("HEX 数据字节数必须是偶数（每个字节两位十六进制）")
    if not re.fullmatch(r"[0-9a-fA-F]+", s):
        raise ValueError("HEX 数据里只能包含 0-9、A-F，例如：AA 55 01 02")
    return bytes.fromhex(s)


def build_payload(text, hex_mode, line_ending=b""):
    """文本模式：UTF-8 编码并追加行尾；HEX 模式：按 HEX 解析，不再追加行尾。"""
    if hex_mode:
        return parse_hex(text)
    return (text or "").encode("utf-8") + line_ending


def format_hex_line(data):
    """把字节显示为空格分隔的两位十六进制（用于发送回显）。"""
    return " ".join(f"{b:02X}" for b in data)


class HistoryLineEdit(QLineEdit):
    """带 ↑↓ 历史记录的发送输入框。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._history = []
        self._pos = -1

    def remember(self, text):
        if text and (not self._history or self._history[-1] != text):
            self._history.append(text)
            if len(self._history) > MAX_HISTORY:
                self._history.pop(0)
        self._pos = -1

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Up:
            if self._history:
                if self._pos == -1:
                    self._pos = len(self._history) - 1
                elif self._pos > 0:
                    self._pos -= 1
                self.setText(self._history[self._pos])
                self.setCursorPosition(len(self.text()))
            return
        if event.key() == Qt.Key_Down:
            if self._pos != -1:
                if self._pos < len(self._history) - 1:
                    self._pos += 1
                    self.setText(self._history[self._pos])
                    self.setCursorPosition(len(self.text()))
                else:
                    self._pos = -1
                    self.clear()
            return
        super().keyPressEvent(event)


class SerialAssistantWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self._ser = None
        self._rx_count = 0
        self._tx_count = 0
        self._decoder = codecs.getincrementaldecoder("utf-8")("replace")
        self._at_line_start = True      # 日志光标是否在行首
        self._hex_col = 0               # HEX 显示时当前行已有的字节数

        self.setWindowTitle(APP_TITLE)
        self.resize(1000, 720)
        self.setMinimumSize(860, 600)
        icon_path = Path(__file__).with_name("app.ico")
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(12, 10, 12, 8)
        root.setSpacing(7)

        # ---------- 顶部：串口选择 / 波特率 / 打开 ----------
        top = QHBoxLayout()
        top.setSpacing(6)
        top.addWidget(QLabel("串口"))
        self.port_combo = QComboBox()
        self.port_combo.setMinimumWidth(290)
        self.port_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.port_combo.setToolTip("COM3 = CH340 USB 串口；蓝牙配对后会出现新的 COM 口（Outgoing / 出站）")
        top.addWidget(self.port_combo)
        self.btn_refresh = QPushButton("刷新")
        self.btn_refresh.setToolTip("重新扫描串口（配对蓝牙后点一下）")
        self.btn_refresh.clicked.connect(self.refresh_ports)
        top.addWidget(self.btn_refresh)

        top.addSpacing(10)
        top.addWidget(QLabel("波特率"))
        self.baud_combo = QComboBox()
        self.baud_combo.addItems(BAUD_CHOICES)
        self.baud_combo.setCurrentText(DEFAULT_BAUD)
        self.baud_combo.setMinimumWidth(95)
        self.baud_combo.setToolTip("HC-05 全功能 AT：按住按键上电并保持按住，通常 38400；若改过 AT+UART 后没回应可试 115200；数据模式/地面站 115200；CH340 默认 9600")
        top.addWidget(self.baud_combo)

        self.btn_open = QPushButton("打开串口")
        self.btn_open.setObjectName("btnOpen")
        self.btn_open.setMinimumWidth(104)
        self.btn_open.clicked.connect(self.toggle_serial)
        top.addWidget(self.btn_open)

        self.lbl_state = QLabel("未连接")
        self.lbl_state.setObjectName("lblState")
        self.lbl_state.setMinimumWidth(190)
        self.lbl_state.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        top.addWidget(self.lbl_state)
        root.addLayout(top)

        # ---------- 接收区 ----------
        self.rx_group = QGroupBox("接收区")
        rx_lay = QVBoxLayout(self.rx_group)
        rx_lay.setContentsMargins(8, 8, 8, 6)
        rx_lay.setSpacing(6)
        self.rx_view = QPlainTextEdit()
        self.rx_view.setObjectName("rxView")
        self.rx_view.setReadOnly(True)
        self.rx_view.setUndoRedoEnabled(False)
        self.rx_view.setMaximumBlockCount(5000)
        self.rx_view.setLineWrapMode(QPlainTextEdit.WidgetWidth)
        self.rx_view.setPlaceholderText("这里显示接收到的数据…\n\n提示：用 HC-05 的 AT 模式时，选 CH340 的 COM 口 + 38400，按住模块按键上电（慢闪）并保持按住，点下方快捷按钮发送 AT。")
        terminal_font = QFont("Consolas", 11)
        terminal_font.setStyleHint(QFont.Monospace)
        self.rx_view.setFont(terminal_font)
        rx_lay.addWidget(self.rx_view, 1)

        rx_ctrl = QHBoxLayout()
        rx_ctrl.setSpacing(10)
        self.hex_display_chk = QCheckBox("HEX 显示")
        self.hex_display_chk.setToolTip("接收数据以十六进制显示")
        rx_ctrl.addWidget(self.hex_display_chk)
        self.echo_chk = QCheckBox("回显发送 (TX)")
        self.echo_chk.setChecked(True)
        self.echo_chk.setToolTip("发送时在日志里用蓝色显示 >>> 内容，便于对照 AT 指令的回复")
        rx_ctrl.addWidget(self.echo_chk)
        self.autoscroll_chk = QCheckBox("自动滚动")
        self.autoscroll_chk.setChecked(True)
        rx_ctrl.addWidget(self.autoscroll_chk)
        rx_ctrl.addStretch(1)

        rx_ctrl.addWidget(QLabel("行尾"))
        self.eol_combo = QComboBox()
        for label, data in EOL_CHOICES:
            self.eol_combo.addItem(label, data)
        self.eol_combo.setCurrentIndex(0)       # CRLF
        self.eol_combo.setMinimumWidth(118)
        self.eol_combo.setToolTip("文本发送时自动追加的结尾（HC-05 AT 指令必须是 CRLF）")
        rx_ctrl.addWidget(self.eol_combo)
        self.btn_clear = QPushButton("清空")
        self.btn_clear.setToolTip("清空接收区并清零收发计数")
        self.btn_clear.clicked.connect(self.clear_log)
        rx_ctrl.addWidget(self.btn_clear)
        self.btn_save = QPushButton("保存日志…")
        self.btn_save.clicked.connect(self.save_log)
        rx_ctrl.addWidget(self.btn_save)
        rx_lay.addLayout(rx_ctrl)
        root.addWidget(self.rx_group, 1)

        # ---------- 发送区 ----------
        send_group = QGroupBox("发送")
        send_lay = QVBoxLayout(send_group)
        send_lay.setContentsMargins(8, 8, 8, 6)
        send_lay.setSpacing(5)
        send_row = QHBoxLayout()
        send_row.setSpacing(6)
        self.send_edit = HistoryLineEdit()
        self.send_edit.setPlaceholderText("输入要发送的文本，按 Enter 或点「发送」（↑↓ 可翻历史记录）")
        self.send_edit.returnPressed.connect(self.send_current)
        send_row.addWidget(self.send_edit, 1)
        self.hex_send_chk = QCheckBox("HEX 发送")
        self.hex_send_chk.setToolTip("输入 AA 55 01 02 或 AA550102 这样的十六进制（HEX 发送不追加行尾）")
        send_row.addWidget(self.hex_send_chk)
        self.btn_send = QPushButton("发送")
        self.btn_send.setObjectName("btnSend")
        self.btn_send.clicked.connect(self.send_current)
        send_row.addWidget(self.btn_send)
        send_lay.addLayout(send_row)
        root.addWidget(send_group)

        # ---------- HC-05 AT 快捷指令 ----------
        at_group = QGroupBox("HC-05 AT 快捷指令（全功能 AT：按住按键上电并保持按住，灯慢闪约 2 秒一次，串口选 CH340、38400 8N1）")
        at_lay = QVBoxLayout(at_group)
        at_lay.setContentsMargins(8, 8, 8, 6)
        at_lay.setSpacing(5)
        grid = QGridLayout()
        grid.setHorizontalSpacing(6)
        grid.setVerticalSpacing(5)
        self.at_buttons = []
        for i, (desc, cmd) in enumerate(AT_COMMANDS):
            btn = QPushButton(f"{desc}  [{cmd}]" if cmd != "AT" else "AT  [测试]")
            btn.setObjectName("atBtn")
            btn.setToolTip(f"发送：{cmd} + CRLF（固定回车换行，不受行尾下拉影响）")
            btn.clicked.connect(lambda checked=False, c=cmd: self.send_at_command(c))
            grid.addWidget(btn, i // 4, i % 4)
            self.at_buttons.append(btn)
        for col in range(4):
            grid.setColumnStretch(col, 1)
        at_lay.addLayout(grid)
        tip = QLabel(
            "用法：① 按住 HC-05 按键上电，灯慢闪（约 2 秒一次）后继续保持按住不要松 → 打开 CH340 串口 38400 → 点「AT [测试]」应回 OK。"
            " ② 保持按住点「查波特率 [AT+UART?]」应回 +UART:115200,0,0 和 OK；若回 38400/9600 就点「数据波特率 115200」，回 OK 后再查（改完若无回应，保持按住把助手切到 115200 再查一次）。"
            " ③ 若 AT 回 OK 但查波特率不回应：多半是按键松开了（进入“精简 AT 模式”，只有少量指令可用）→ 重新按住按键上电并全程按住再测；若改波特率/角色后灯快闪或没回应，也重新按住按键上电。"
            " ④ 配对码 1234 / 设为从机等逐条确认；全部正确后松开按键、断电重上电进入数据模式（快闪），电脑蓝牙配对后用 115200 连地面站。"
        )
        tip.setObjectName("lblTip")
        tip.setWordWrap(True)
        at_lay.addWidget(tip)
        root.addWidget(at_group)

        # ---------- 底部计数 / 状态 ----------
        bottom = QHBoxLayout()
        self.lbl_counters = QLabel("RX 接收: 0 字节    TX 发送: 0 字节    格式: 8N1")
        self.lbl_counters.setObjectName("lblCounters")
        bottom.addWidget(self.lbl_counters)
        bottom.addStretch(1)
        root.addLayout(bottom)
        self.statusBar().showMessage("就绪：先点「刷新」选串口，再点「打开串口」。")

        # ---------- 定时轮询 + 信号 ----------
        self._timer = QTimer(self)
        self._timer.setInterval(POLL_MS)
        self._timer.timeout.connect(self._poll_rx)
        self.hex_display_chk.toggled.connect(self._on_display_mode_toggled)

        self.refresh_ports()

    # ------------------------------------------------------------------ 串口列表
    def refresh_ports(self):
        if self._ser is not None:
            return
        previous = self.port_combo.currentData()
        try:
            ports = list(serial.tools.list_ports.comports())
        except Exception as exc:     # 极少数驱动枚举异常，不让窗口崩掉
            ports = []
            self.statusBar().showMessage(f"枚举串口失败：{exc}", 5000)
        self.port_combo.blockSignals(True)
        self.port_combo.clear()
        for p in ports:
            desc = (p.description or "").strip()
            if p.device and desc.endswith(f"({p.device})"):
                desc = desc[: -len(f"({p.device})")].rstrip()
            if desc and desc.lower() != (p.device or "").lower() and desc != "n/a":
                label = f"{p.device} — {desc}"
            else:
                label = p.device
            self.port_combo.addItem(label, p.device)
        if not ports:
            self.port_combo.addItem("未发现串口（插入设备后点「刷新」）", None)
        elif previous:
            idx = self.port_combo.findData(previous)
            if idx >= 0:
                self.port_combo.setCurrentIndex(idx)
        self.port_combo.blockSignals(False)
        self._update_state_label()

    # ------------------------------------------------------------------ 打开 / 关闭
    def toggle_serial(self):
        if self._ser is None:
            self.open_serial()
        else:
            self.close_serial()

    def open_serial(self):
        port = self.port_combo.currentData()
        if not port:
            QMessageBox.information(
                self, "没有可用串口",
                "没有找到串口。\n请插好 CH340 / ST-Link / 蓝牙模块后点「刷新」。"
            )
            return False
        try:
            baud = int(self.baud_combo.currentText())
        except ValueError:
            QMessageBox.warning(self, "波特率错误", "波特率必须是整数。")
            return False
        try:
            ser = serial.serial_for_url(
                port, baudrate=baud, bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE, stopbits=serial.STOPBITS_ONE,
                timeout=0, write_timeout=1,
            )
        except (serial.SerialException, OSError, ValueError) as exc:
            QMessageBox.warning(
                self, "打开串口失败",
                f"无法打开 {port}：\n{exc}\n\n"
                "常见原因：串口被别的程序占用（串口助手/地面站/烧录软件）、设备已拔出、选错了端口。"
            )
            return False
        self._ser = ser
        self._decoder = codecs.getincrementaldecoder("utf-8")("replace")
        self._hex_col = 0
        self._timer.start()
        self._set_connected_ui(True)
        self.statusBar().showMessage(f"已打开 {port} @ {baud} 8N1 —— 发送框可直接输入，Enter 发送", 6000)
        self.send_edit.setFocus()
        return True

    def close_serial(self, message=None, show_error=False):
        self._timer.stop()
        ser = self._ser
        self._ser = None
        if ser is not None:
            try:
                ser.close()
            except Exception:
                pass
        self._set_connected_ui(False)
        if message:
            self.statusBar().showMessage(message, 7000)
        if show_error:
            QMessageBox.warning(self, "串口已断开", message or "串口已断开")

    def _set_connected_ui(self, connected):
        self.btn_open.setText("关闭串口" if connected else "打开串口")
        self.port_combo.setEnabled(not connected)
        self.baud_combo.setEnabled(not connected)
        self.btn_refresh.setEnabled(not connected)
        self._update_state_label()

    def _update_state_label(self):
        if self._ser is not None:
            try:
                port = self._ser.port or self.port_combo.currentData() or ""
                if "://" in port:
                    port = self.port_combo.currentData() or port
                baud = self._ser.baudrate
            except Exception:
                port, baud = self.port_combo.currentData() or "", self.baud_combo.currentText()
            self.lbl_state.setText(f"● 已连接 {port} @ {baud}")
            self.lbl_state.setStyleSheet("color: #15803d;")
        else:
            self.lbl_state.setText("未连接")
            self.lbl_state.setStyleSheet("color: #64748b;")

    # ------------------------------------------------------------------ 接收
    def _append_chunk(self, text, color=RX_COLOR):
        if not text:
            return
        sb = self.rx_view.verticalScrollBar()
        cursor = QTextCursor(self.rx_view.document())
        cursor.movePosition(QTextCursor.End)
        fmt = QTextCharFormat()
        if color:
            fmt.setForeground(QColor(color))
        cursor.insertText(text, fmt)
        if self.autoscroll_chk.isChecked():
            sb.setValue(sb.maximum())
        self._at_line_start = text.endswith("\n")

    def _poll_rx(self):
        if self._ser is None:
            return
        try:
            waiting = self._ser.in_waiting
            if waiting:
                data = self._ser.read(waiting)
                if data:
                    self._handle_rx(data)
        except (serial.SerialException, OSError) as exc:
            msg = f"串口读取失败（设备可能已拔出）：{exc}"
            self.close_serial(message=msg, show_error=True)

    def _handle_rx(self, data):
        if not data:
            return
        if self.hex_display_chk.isChecked():
            parts = []
            for b in data:
                parts.append(f"{b:02X} ")
                self._hex_col += 1
                if self._hex_col >= 16:
                    parts.append("\n")
                    self._hex_col = 0
            self._append_chunk("".join(parts), RX_COLOR)
        else:
            text = self._decoder.decode(data, final=False)
            if text:
                self._append_chunk(text, RX_COLOR)
        self._rx_count += len(data)
        self._update_counters()

    def _on_display_mode_toggled(self, checked):
        # 流式解码器/HEX 列计数在切换时归零，并插入一行分隔提示，避免半截字节乱码
        self._decoder.reset()
        if not self._at_line_start:
            self._append_chunk("\n", MARKER_COLOR)
        self._hex_col = 0
        marker = "----- 已切换为 HEX 显示（后续新收到的数据）-----\n" if checked else "----- 已切换为文本显示（后续新收到的数据）-----\n"
        self._append_chunk(marker, MARKER_COLOR)

    def _update_counters(self):
        self.lbl_counters.setText(
            f"RX 接收: {self._rx_count} 字节    TX 发送: {self._tx_count} 字节    格式: 8N1"
        )

    # ------------------------------------------------------------------ 发送
    def _write_bytes(self, data):
        """写串口并更新计数；返回 True/False。调用前应确认 _ser 不为 None。"""
        try:
            self._ser.write(data)
        except (serial.SerialException, OSError, serial.SerialTimeoutException) as exc:
            msg = f"串口发送失败（设备可能已拔出）：{exc}"
            self.close_serial(message=msg, show_error=True)
            return False
        self._tx_count += len(data)
        self._update_counters()
        return True

    def _echo_tx(self, data):
        if not self.echo_chk.isChecked():
            return
        if not self._at_line_start:
            self._append_chunk("\n", TX_COLOR)
        self._hex_col = 0
        if self.hex_display_chk.isChecked():
            line = ">>> " + format_hex_line(data)
        else:
            shown = data.decode("utf-8", errors="replace")
            shown = shown.replace("\\", "\\\\").replace("\r", "\\r").replace("\n", "\\n")
            line = ">>> " + shown
        self._append_chunk(line + "\n", TX_COLOR)

    def send_current(self):
        if self._ser is None:
            self.statusBar().showMessage("串口未打开：请先点「打开串口」", 3000)
            return False
        text = self.send_edit.text()
        if not text:
            self.statusBar().showMessage("请输入要发送的内容", 2500)
            self.send_edit.setFocus()
            return False
        hex_mode = self.hex_send_chk.isChecked()
        try:
            data = build_payload(text, hex_mode, self.eol_combo.currentData() or b"")
        except ValueError as exc:
            QMessageBox.warning(self, "发送内容格式错误", str(exc))
            return False
        if not data:
            self.statusBar().showMessage("发送内容为空（当前行尾为「无行尾」）", 2500)
            return False
        self.send_edit.remember(text)
        ok = self._write_bytes(data)
        if ok:
            self._echo_tx(data)
            self.statusBar().showMessage(
                f"已发送 {len(data)} 字节" + ("（HEX）" if hex_mode else ""), 2000
            )
        self.send_edit.clear()
        self.send_edit.setFocus()
        return ok

    def send_at_command(self, cmd):
        if self._ser is None:
            QMessageBox.information(
                self, "串口未打开",
                "请先选好串口（HC-05 AT 模式用 CH340 的 COM 口）并点「打开串口」。\n"
                "AT 模式下串口参数通常为 38400 8N1（全功能 AT 需要按住按键并保持按住）。"
            )
            return False
        data = (cmd + "\r\n").encode("ascii")
        ok = self._write_bytes(data)
        if ok:
            self._echo_tx(data)
            if cmd.startswith("AT+UART="):
                self.statusBar().showMessage(
                    "已发送 AT+UART：若之后 38400 查波特率无回应，保持按键按住并把助手切到 115200 再点「查波特率」；或松开按键重新按住按键上电再测（部分固件 AT 口也跟随数据波特率）", 12000
                )
            elif cmd.startswith("AT+ROLE="):
                self.statusBar().showMessage(
                    "已发送 AT+ROLE：设完可用「查角色」确认；若模块重启/查不到（灯快闪），请重新按住按键上电并保持按住，在 38400 发 AT+ROLE? 查询", 12000
                )
            elif cmd == "AT+RESET":
                self.statusBar().showMessage(
                    "已发送 AT+RESET：断电重上电（不按按键）进入数据模式，再用电脑蓝牙配对", 10000
                )
            else:
                self.statusBar().showMessage(f"已发送：{cmd} + CRLF", 3000)
        return ok

    # ------------------------------------------------------------------ 清空 / 保存
    def clear_log(self):
        self.rx_view.clear()
        self._rx_count = 0
        self._tx_count = 0
        self._decoder = codecs.getincrementaldecoder("utf-8")("replace")
        self._at_line_start = True
        self._hex_col = 0
        self._update_counters()
        self.statusBar().showMessage("已清空接收区与收发计数", 2500)

    def save_log(self):
        default_name = f"serial_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        path, _ = QFileDialog.getSaveFileName(
            self, "保存日志", str(Path.cwd() / default_name),
            "文本文件 (*.txt);;所有文件 (*)",
        )
        if not path:
            return
        try:
            Path(path).write_text(self.rx_view.toPlainText(), encoding="utf-8")
        except OSError as exc:
            QMessageBox.warning(self, "保存失败", f"无法写入：\n{exc}")
            return
        self.statusBar().showMessage(f"日志已保存：{path}", 6000)

    def closeEvent(self, event):
        self._timer.stop()
        if self._ser is not None:
            try:
                self._ser.close()
            except Exception:
                pass
            self._ser = None
        super().closeEvent(event)


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_TITLE)
    app.setStyle("Fusion")
    app.setStyleSheet(APP_QSS)
    win = SerialAssistantWindow()
    win.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
