# -*- coding: utf-8 -*-
"""地面站配置"""

# 串口默认值（可在界面下拉框重新选择）
# 本机已配对的 HC-05：Windows 生成的蓝牙“传出/出站（Outgoing）”SPP 串口 = COM7。
# 注意：COM6 是 CH340 USB 串口（烧录/AT 配置用），COM8 是蓝牙“传入”口，地面站都不要选。
# 换电脑或重新配对后 COM 号可能变化，打开界面看一下带“蓝牙链接上的标准串行”的传出端口，重新选即可。
SERIAL_PORT = "COM7"
BAUDRATE = 115200          # 与固件 comm.c 的 USART1 以及 HC-05 的 AT+UART=115200,0,0 一致

# 雷达显示范围（mm），需与小车坐标系一致
RADAR_RANGE_MM = 3000.0

# 最大线速度（mm/s），与固件 robot.h 的 VEL_MAX_MM_S 保持一致
VEL_MAX_MM_S = 800

# 两驱动轮接地点间距（mm），与固件 robot.h 的 TRACK_WIDTH_MM 保持一致。
# 地面站用“全局限速 / (轮距/2)”把最大线速度换算成允许的最大转向角速度 w。
TRACK_WIDTH_MM = 140.0
