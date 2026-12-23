# -*- coding: utf-8 -*-
"""无硬件自检：用假串口验证 SerialWorker 线程能启动、解遥测、发指令。"""
import os
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from PyQt5.QtCore import QCoreApplication  # noqa: E402
import protocol  # noqa: E402
import serial_worker  # noqa: E402


class FakeSerial:
    def __init__(self, port, baud, timeout=0.1):
        self.is_open = True
        self.rx = bytearray(self._telemetry_bytes())
        self.written = []

    @staticmethod
    def _telemetry_bytes():
        payload = struct.pack("<iihhhhBB", 1234, -560, 9050, 200, 150, 250, 1, 0)
        return protocol.encode_frame(protocol.TYPE_TELEMETRY, 7, payload)

    def read(self, n):
        if self.rx:
            data = bytes(self.rx[:n])
            del self.rx[:n]
            return data
        time.sleep(0.02)
        return b""

    def write(self, b):
        self.written.append(bytes(b))
        return len(b)

    def close(self):
        self.is_open = False


def main():
    app = QCoreApplication(sys.argv)
    serial_worker.serial.Serial = FakeSerial  # 打桩：不访问真实串口

    w = serial_worker.SerialWorker("FAKE", 115200)
    got, status = [], []
    w.telemetry.connect(got.append)
    w.status.connect(status.append)
    w.start()

    t0 = time.time()
    while not got and time.time() - t0 < 2.0:
        app.processEvents()
        time.sleep(0.01)
    assert got, "没有收到遥测（QThread 可能提前退出）"
    d = got[0]
    assert (d["x"], d["y"], d["yaw"], d["v"], d["vL"], d["vR"], d["status"]) == \
        (1234, -560, 90.5, 200, 150, 250, 1), d

    assert w.send_goto(1234, -560, 300) is True
    assert w.send_velocity(200, -45, 300) is True
    assert w.send_stop() is True
    assert w.send_reset() is True
    app.processEvents()
    sent = w._ser.written
    assert sent[0] == protocol.encode_frame(protocol.TYPE_GOTO, 0, protocol.encode_goto(1234, -560, 300))
    assert sent[1] == protocol.encode_frame(protocol.TYPE_VELOCITY, 1, protocol.encode_velocity(200, -45, 300))
    assert sent[2] == protocol.encode_frame(protocol.TYPE_STOP, 2)
    assert sent[3] == protocol.encode_frame(protocol.TYPE_RESET, 3)

    # 兼容：不传 vmax 时仍是旧的 4 字节载荷；传 vmax 时为 6 字节 v/w/vmax
    assert protocol.encode_velocity(200, -45) == struct.pack("<hh", 200, -4500)
    assert protocol.encode_velocity(200, -45, 300) == struct.pack("<hhh", 200, -4500, 300)

    w.stop()
    assert not w.isRunning()
    print("SERIAL_WORKER_TEST_OK", d, "| frames sent:", len(sent), "| status:", status)
    return 0


if __name__ == "__main__":
    sys.exit(main())
