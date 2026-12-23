# -*- coding: utf-8 -*-
"""通信协议：与小车固件 protocol.c 严格一致。

帧格式：0xAA 0x55 | LEN | TYPE | SEQ | PAYLOAD[LEN] | CRC16_L | CRC16_H
CRC16/MODBUS（初值 0xFFFF，多项式 0xA001），覆盖 LEN..PAYLOAD。
所有多字节整数均为小端序（little-endian）。
"""
import struct

HEADER = bytes((0xAA, 0x55))

TYPE_TELEMETRY = 0x01   # 小车 -> PC
TYPE_GOTO = 0x02        # PC -> 小车
TYPE_VELOCITY = 0x03    # PC -> 小车
TYPE_STOP = 0x04        # PC -> 小车
TYPE_RESET = 0x05       # PC -> 小车
TYPE_ACK = 0x06         # 小车 -> PC

MAX_PAYLOAD = 32


def crc16_modbus(data: bytes, crc: int = 0xFFFF) -> int:
    for b in data:
        crc ^= b
        for _ in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc & 0xFFFF


def encode_frame(ftype: int, seq: int, payload: bytes = b"") -> bytes:
    body = bytes((len(payload) & 0xFF, ftype & 0xFF, seq & 0xFF)) + payload
    crc = crc16_modbus(body)
    return HEADER + body + struct.pack("<H", crc)


def decode_telemetry(payload: bytes) -> dict:
    x, y, yaw_c, v, vl, vr, status, battery = struct.unpack("<iihhhhBB", payload)
    return {
        "x": x,
        "y": y,
        "yaw": yaw_c / 100.0,
        "v": v,
        "vL": vl,
        "vR": vr,
        "status": status,
        "battery": battery,
    }


def encode_goto(x_mm: int, y_mm: int, vmax_mm_s: int) -> bytes:
    return struct.pack("<iih", int(round(x_mm)), int(round(y_mm)), int(vmax_mm_s))


def encode_velocity(v_mm_s: int, w_deg_s: float, vmax_mm_s=None) -> bytes:
    """手动速度指令。

    带 vmax_mm_s 时为 6 字节：v(i16 mm/s) w(i16 0.01deg/s) vmax(i16 mm/s)；
    旧固件只读前 4 字节，能直接兼容。省略 vmax_mm_s 时仍发旧的 4 字节帧。
    """
    payload = struct.pack("<hh", int(round(v_mm_s)), int(round(w_deg_s * 100.0)))
    if vmax_mm_s is not None:
        payload += struct.pack("<h", int(round(vmax_mm_s)))
    return payload


class FrameDecoder:
    """逐字节流解析帧，返回已解出的帧列表。"""

    def __init__(self):
        self.buf = bytearray()

    def feed(self, data: bytes):
        self.buf.extend(data)
        frames = []
        while True:
            idx = self.buf.find(HEADER)
            if idx < 0:
                # 保留可能是半个帧头的最后一个 0xAA
                if self.buf and self.buf[-1] == 0xAA:
                    self.buf = bytearray(b"\xAA")
                else:
                    self.buf.clear()
                break
            if idx > 0:
                del self.buf[:idx]
            if len(self.buf) < 5:
                break
            length = self.buf[2]
            if length > MAX_PAYLOAD:
                del self.buf[0]
                continue
            total = 5 + length + 2
            if len(self.buf) < total:
                break
            frame = bytes(self.buf[:total])
            crc_calc = crc16_modbus(frame[2:5 + length])
            crc_recv = struct.unpack_from("<H", frame, 5 + length)[0]
            if crc_calc == crc_recv:
                frames.append({
                    "type": frame[3],
                    "seq": frame[4],
                    "payload": frame[5:5 + length],
                })
                del self.buf[:total]
            else:
                del self.buf[0]
        return frames
