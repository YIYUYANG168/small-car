#ifndef __CTRL_H
#define __CTRL_H

#include <stdint.h>

void ctrl_init(void);
void ctrl_set_goto(float x_mm, float y_mm, float vmax_mm_s);
/* vmax_mm_s：全局限速（mm/s），限制到 50..VEL_MAX；GOTO 与手动模式的单轮目标线速度峰值都不超过它 */
void ctrl_set_velocity(float v_mm_s, float w_rad_s, float vmax_mm_s);
void ctrl_stop(void);
void ctrl_update(float dt);
uint8_t ctrl_get_status(void);   /* 0=IDLE 1=GOTO 2=VELOCITY */

#endif
