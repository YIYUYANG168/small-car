#ifndef __COMM_H
#define __COMM_H

#include "protocol.h"

void comm_init(void);
void comm_send(uint8_t type, uint8_t seq, const uint8_t *payload, uint8_t len);
uint8_t comm_seq_next(void);
/* 主循环轮询，取出一帧（返回 1 表示取到） */
int  comm_poll(Frame *out);

#endif
