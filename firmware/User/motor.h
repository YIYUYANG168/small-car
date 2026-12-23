#ifndef __MOTOR_H
#define __MOTOR_H

#include "stm32f10x.h"

void motor_init(void);
/* pwm 范围：-PWM_MAX .. +PWM_MAX，正负代表方向 */
void motor_set(int16_t left_pwm, int16_t right_pwm);
void motor_stop(void);

#endif
