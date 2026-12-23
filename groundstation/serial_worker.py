# -*- coding: utf-8 -*-
"""串口收发线程：PyQt QThread + pyserial。"""
import threading
import struct

import serial
from PyQt5.QtCore import QThread, pyqtSignal

import protocol


class SerialWorker(QThread):
    telemetry = pyqtSignal(dict)
    ack = pyqtSignal(dict)
    status = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, port: str, baud: int = 115200, parent=None):
        super().__init__(parent)
        self._port = port
        self._baud = baud
        self._ser = None
        self._run = False
        self._lock = threading.Lock()
        self._decoder = protocol.FrameDecoder()
        self._seq = 0

    def open(self):
        self._ser = serial.Serial(self._port, self._baud, timeout=0.1)
        self.status.emit(f"已连接 {self._port}")

    def start(self, *args, **kwargs):
        # 先置运行标志再启动线程，否则 run() 里的 while self._run 会立刻退出
        self._run = True
        self._decoder = protocol.FrameDecoder()
        super().start(*args, **kwargs)

    def run(self):
        try:
            self.open()
        except Exception as e:
            self.error.emit(f"打开串口失败: {e}")
            return
        try:
            while self._run:
                try:
                    data = self._ser.read(128)
                except Exception as e:
                    self.error.emit(str(e))
                    break
                if data:
                    for fr in self._decoder.feed(data):
                        self._handle_frame(fr)
        finally:
            self._close()

    def _handle_frame(self, fr):
        t = fr["type"]
        if t == protocol.TYPE_TELEMETRY:
            try:
                self.telemetry.emit(protocol.decode_telemetry(fr["payload"]))
            except Exception:
                pass
        elif t == protocol.TYPE_ACK:
            p = fr["payload"]
            if len(p) >= 3:
                self.ack.emit({"type": p[0], "seq": p[1], "status": p[2]})

    def send_frame(self, ftype: int, payload: bytes = b"") -> bool:
        with self._lock:
            if self._ser is None or not self._ser.is_open:
                return False
            seq = self._seq & 0xFF
            self._seq = (self._seq + 1) & 0xFF
            try:
                self._ser.write(protocol.encode_frame(ftype, seq, payload))
                return True
            except Exception as e:
                self.error.emit(str(e))
                return False

    def send_goto(self, x_mm, y_mm, vmax_mm_s) -> bool:
        return self.send_frame(protocol.TYPE_GOTO,
                               protocol.encode_goto(x_mm, y_mm, vmax_mm_s))

    def send_velocity(self, v_mm_s, w_deg_s, vmax_mm_s=None) -> bool:
        return self.send_frame(protocol.TYPE_VELOCITY,
                               protocol.encode_velocity(v_mm_s, w_deg_s, vmax_mm_s))

    def send_stop(self) -> bool:
        return self.send_frame(protocol.TYPE_STOP)

    def send_reset(self) -> bool:
        return self.send_frame(protocol.TYPE_RESET)

    def stop(self):
        self._run = False
        self.wait(1200)
        self._close()

    def _close(self):
        if self._ser is not None:
            try:
                self._ser.close()
            except Exception:
                pass
            self._ser = None
            self.status.emit("已断开")
