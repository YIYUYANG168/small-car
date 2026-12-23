#include "protocol.h"

uint16_t crc16_update(uint16_t crc, uint8_t b)
{
    uint8_t i;
    crc ^= b;
    for (i = 0; i < 8; i++) {
        if (crc & 1) crc = (uint16_t)((crc >> 1) ^ 0xA001);
        else         crc = (uint16_t)(crc >> 1);
    }
    return crc;
}

uint16_t crc16_calc(const uint8_t *data, uint16_t len)
{
    uint16_t crc = 0xFFFF;
    uint16_t i;
    for (i = 0; i < len; i++) crc = crc16_update(crc, data[i]);
    return crc;
}

uint16_t proto_encode(uint8_t type, uint8_t seq,
                      const uint8_t *payload, uint8_t len,
                      uint8_t *out)
{
    uint8_t i;
    uint16_t crc;
    if (len > PROTO_MAX_PAYLOAD) len = PROTO_MAX_PAYLOAD;

    out[0] = PROTO_H0;
    out[1] = PROTO_H1;
    out[2] = len;
    out[3] = type;
    out[4] = seq;
    for (i = 0; i < len; i++) out[5 + i] = payload[i];

    crc = crc16_calc(&out[2], (uint16_t)(3 + len));
    out[5 + len]     = (uint8_t)(crc & 0xFF);
    out[5 + len + 1] = (uint8_t)((crc >> 8) & 0xFF);
    return (uint16_t)(7 + len);
}

/* ---------------- 接收状态机 ---------------- */
static uint8_t s_state = 0;   /* 0:等AA 1:等55 2:等LEN 3:等TYPE 4:等SEQ 5:等PAYLOAD 6:等CRC  */
static uint8_t s_len, s_type, s_seq, s_idx;
static uint16_t s_crc;
static uint8_t  s_crc_buf[2];
static uint8_t  s_payload[PROTO_MAX_PAYLOAD];

int proto_feed(uint8_t b, Frame *out)
{
    switch (s_state) {
    case 0:
        if (b == PROTO_H0) s_state = 1;
        break;
    case 1:
        s_state = (b == PROTO_H1) ? 2 : (b == PROTO_H0 ? 1 : 0);
        break;
    case 2:
        if (b > PROTO_MAX_PAYLOAD) { s_state = 0; break; }
        s_len = b;
        s_crc = crc16_update(0xFFFF, b);
        s_state = 3;
        break;
    case 3:
        s_type = b;
        s_crc = crc16_update(s_crc, b);
        s_state = 4;
        break;
    case 4:
        s_seq = b;
        s_crc = crc16_update(s_crc, b);
        s_idx = 0;
        s_state = (s_len > 0) ? 5 : 6;
        break;
    case 5:
        s_payload[s_idx++] = b;
        s_crc = crc16_update(s_crc, b);
        if (s_idx >= s_len) s_state = 6;
        break;
    case 6:
        s_crc_buf[0] = b;
        s_state = 7;
        break;
    case 7:
        s_crc_buf[1] = b;
        s_state = 0;
        if ((((uint16_t)s_crc_buf[1] << 8) | s_crc_buf[0]) == s_crc) {
            uint8_t i;
            out->type = s_type;
            out->seq  = s_seq;
            out->len  = s_len;
            for (i = 0; i < s_len; i++) out->payload[i] = s_payload[i];
            return 1;
        }
        break;
    default:
        s_state = 0;
        break;
    }
    return 0;
}

void put_i16(uint8_t *p, int16_t v)
{
    p[0] = (uint8_t)(v & 0xFF);
    p[1] = (uint8_t)((v >> 8) & 0xFF);
}

void put_i32(uint8_t *p, int32_t v)
{
    p[0] = (uint8_t)(v & 0xFF);
    p[1] = (uint8_t)((v >> 8) & 0xFF);
    p[2] = (uint8_t)((v >> 16) & 0xFF);
    p[3] = (uint8_t)((v >> 24) & 0xFF);
}

int16_t get_i16(const uint8_t *p)
{
    return (int16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

int32_t get_i32(const uint8_t *p)
{
    return (int32_t)((uint32_t)p[0]
                   | ((uint32_t)p[1] << 8)
                   | ((uint32_t)p[2] << 16)
                   | ((uint32_t)p[3] << 24));
}
