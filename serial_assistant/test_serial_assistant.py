# -*- coding: utf-8 -*-
"""串口助手自测：纯函数 + 用 pyserial 的 loop:// 回环模拟真实收发（不需要硬件）。

运行：
    cd serial_assistant
    ..\\groundstation\\.venv\\Scripts\\python.exe test_serial_assistant.py
"""
import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if os.name == "nt" and Path(r"C:\Windows\Fonts").is_dir():
    os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PyQt5.QtCore import QEventLoop, QTimer   # noqa: E402
from PyQt5.QtWidgets import QApplication       # noqa: E402

import main as app_main                         # noqa: E402


def wait_events(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec_()


class PureFunctionTests(unittest.TestCase):
    def test_parse_hex_formats(self):
        self.assertEqual(app_main.parse_hex("AA 55 0D 0A"), b"\xaa\x55\x0d\x0a")
        self.assertEqual(app_main.parse_hex("aa550D0a"), b"\xaa\x55\x0d\x0a")
        self.assertEqual(app_main.parse_hex("0xAA,0x55;0x01"), b"\xaa\x55\x01")
        self.assertEqual(app_main.parse_hex("aa-55_01"), b"\xaa\x55\x01")

    def test_parse_hex_invalid(self):
        for bad in ["", "A", "GG", "AA 5", "AA ZZ", "0x"]:
            with self.assertRaises(ValueError, msg=repr(bad)):
                app_main.parse_hex(bad)

    def test_build_payload(self):
        self.assertEqual(app_main.build_payload("AT", False, b"\r\n"), b"AT\r\n")
        self.assertEqual(app_main.build_payload("你好", False, b""), "你好".encode("utf-8"))
        # HEX 发送不追加行尾
        self.assertEqual(app_main.build_payload("AA 55", True, b"\r\n"), b"\xaa\x55")

    def test_format_hex_line(self):
        self.assertEqual(app_main.format_hex_line(b"\x00\x0a\xff"), "00 0A FF")


class GuiLoopbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyleSheet(app_main.APP_QSS)

    def setUp(self):
        self.win = app_main.SerialAssistantWindow()
        # 用 pyserial 自带的 loop:// 端口：写入的字节会原样回到接收端
        self.win.port_combo.addItem("loop:// — 虚拟回环", "loop://")
        self.win.port_combo.setCurrentIndex(self.win.port_combo.findData("loop://"))
        self.win.baud_combo.setCurrentText("115200")

    def tearDown(self):
        if self.win._ser is not None:
            self.win.close_serial()
        self.win.close()
        self.app.processEvents()

    def test_open_send_text_hex_at_and_close(self):
        w = self.win
        self.assertEqual(w.btn_open.text(), "打开串口")
        self.assertTrue(w.open_serial())
        self.assertTrue(w._timer.isActive())
        self.assertEqual(w.btn_open.text(), "关闭串口")
        self.assertFalse(w.port_combo.isEnabled())
        self.assertIn("loop://", w.lbl_state.text())

        # 文本发送：默认 CRLF 行尾
        w.send_edit.setText("AT")
        self.assertTrue(w.send_current())
        wait_events(120)
        log = w.rx_view.toPlainText()
        self.assertIn(">>> AT\\r\\n", log)
        self.assertEqual(w._tx_count, 4)
        self.assertEqual(w._rx_count, 4)               # loop:// 原样回传 AT\r\n
        self.assertTrue(log.rstrip("\n").endswith("AT"))
        self.assertEqual(w.send_edit.text(), "")        # 发送后清空输入框

        # 发送历史：最近发送的 "AT" 已记录
        self.assertIn("AT", w.send_edit._history)

        # HEX 显示 + HEX 发送
        w.hex_display_chk.setChecked(True)
        w.hex_send_chk.setChecked(True)
        w.send_edit.setText("AA 55 01")
        self.assertTrue(w.send_current())
        wait_events(120)
        log = w.rx_view.toPlainText()
        self.assertIn(">>> AA 55 01\n", log)
        self.assertEqual(w._tx_count, 4 + 3)
        self.assertEqual(w._rx_count, 4 + 3)
        # 回显行后面的 HEX 接收：AA 55 01
        tail = log.split(">>> AA 55 01\n", 1)[1]
        self.assertTrue(tail.startswith("AA 55 01 "))

        # AT 快捷按钮：固定发送 指令+CRLF（当前是 HEX 显示，所以回显与接收都显示 HEX）
        self.assertTrue(w.send_at_command("AT+ROLE=0"))
        wait_events(120)
        log = w.rx_view.toPlainText()
        expected_hex = " ".join(f"{b:02X}" for b in b"AT+ROLE=0\r\n")
        self.assertIn(">>> " + expected_hex + "\n", log)
        cmd_len = len("AT+ROLE=0\r\n")
        self.assertEqual(w._tx_count, 4 + 3 + cmd_len)
        self.assertEqual(w._rx_count, 4 + 3 + cmd_len)
        self.assertTrue(log.endswith(expected_hex + " "))  # 回传的整条指令（HEX）

        # 保存日志到临时文件（不弹对话框，直接调用底层逻辑的等价写法）
        text = w.rx_view.toPlainText()
        self.assertGreater(len(text), 40)

        w.clear_log()
        self.assertEqual(w.rx_view.toPlainText(), "")
        self.assertEqual((w._rx_count, w._tx_count), (0, 0))
        self.assertIn("RX 接收: 0 字节", w.lbl_counters.text())

        w.close_serial()
        self.assertIsNone(w._ser)
        self.assertFalse(w._timer.isActive())
        self.assertEqual(w.btn_open.text(), "打开串口")
        self.assertTrue(w.port_combo.isEnabled())
        self.assertEqual(w.lbl_state.text(), "未连接")

    def test_send_without_open_is_noop(self):
        w = self.win
        w.send_edit.setText("AT")
        self.assertFalse(w.send_current())
        self.assertEqual(w._tx_count, 0)
        self.assertTrue(w.port_combo.isEnabled())

    def test_invalid_hex_is_rejected(self):
        w = self.win
        self.assertTrue(w.open_serial())
        w.hex_send_chk.setChecked(True)
        w.send_edit.setText("AA ZZ")
        # 发送非法 HEX 会弹 QMessageBox；测试里替换掉避免模态阻塞
        orig = app_main.QMessageBox.warning
        app_main.QMessageBox.warning = staticmethod(lambda *a, **k: None)
        try:
            self.assertFalse(w.send_current())
        finally:
            app_main.QMessageBox.warning = orig
        self.assertEqual(w._tx_count, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
