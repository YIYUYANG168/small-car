#ifndef __ENCODER_H
#define __ENCODER_H

#include "stm32f10x.h"

void     encoder_init(void);
void     encoder_reset(void);
int16_t  encoder_left_delta(void);
int16_t  encoder_right_delta(void);

#endif
