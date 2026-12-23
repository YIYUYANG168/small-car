#ifndef __PROTOCOL_H
#define __PROTOCOL_H

#include <stdint.h>

/* 帧格式：0xAA 0x55 | LEN | TYPE | SEQ | PAYLOAD[LEN] | CRC16_L | CRC16_H
 * CRC16/MODBUS(0xFFFF 初值, 0xA001 多项式)，覆盖 LEN..PAYLOAD
 */
#define PROTO_H0              0xAA
#define PROTO_H1              0x55
#define PROTO_MAX_PAYLOAD     32

#define PROTO_TYPE_TELEMETRY  0x01   /* 小车 -> PC */
#define PROTO_TYPE_GOTO       0x02   /* PC -> 小车：目标点 */
#define PROTO_TYPE_VELOCITY   0x03   /* PC -> 小车：速度指令 */
#define PROTO_TYPE_STOP       0x04   /* PC -> 小车：急停 */
#define PROTO_TYPE_RESET      0x05   /* PC -> 小车：里程计/坐标复位 */
#define PROTO_TYPE_ACK        0x06   /* 小车 -> PC：命令应答 */

/* 遥测 payload: x(i32 mm) y(i32 mm) yaw(i16 0.01deg) v(i16 mm/s)
 *               vL(i16) vR(i16) status(u8) battery(u8) = 18 bytes
 * GOTO payload: x(i32 mm) y(i32 mm) vmax(i16 mm/s) = 10 bytes
 * VELOCITY payload: v(i16 mm/s) w(i16 0.01deg/s) [vmax(i16 mm/s)] = 4 或 6 bytes
 *                   （vmax 可选；旧固件忽略多出的 2 字节，新固件缺省用 VEL_MAX_MM_S）
 * ACK payload: ack_type(u8) ack_seq(u8) status(u8) = 3 bytes
 */

typedef struct {
    uint8_t type;
    uint8_t seq;
    uint8_t len;
    uint8_t payload[PROTO_MAX_PAYLOAD];
} Frame;

uint16_t crc16_update(uint16_t crc, uint8_t b);
uint16_t crc16_calc(const uint8_t *data, uint16_t len);

/* 打包，返回帧总长度 */
uint16_t proto_encode(uint8_t type, uint8_t seq,
                      const uint8_t *payload, uint8_t len,
                      uint8_t *out);

/* 逐字节喂入解析，解出一个有效帧返回 1，否则返回 0 */
int proto_feed(uint8_t b, Frame *out);

void    put_i16(uint8_t *p, int16_t v);
void    put_i32(uint8_t *p, int32_t v);
int16_t get_i16(const uint8_t *p);
int32_t get_i32(const uint8_t *p);

#endif
