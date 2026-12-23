#ifndef __ODOM_H
#define __ODOM_H

#include <stdint.h>

typedef struct {
    float x_mm;         /* 位置 X (mm)，原点为上电位置 */
    float y_mm;         /* 位置 Y (mm) */
    float v_mm_s;       /* 合成线速度 */
    float wheel_l_mm_s; /* 左轮线速度 */
    float wheel_r_mm_s; /* 右轮线速度 */
    float theta_odom_deg; /* 由左右轮推算的航向（参考用） */
} OdomState;

void     odom_init(void);
void     odom_reset(void);
void     odom_update(float dt, float heading_deg);

const OdomState *odom_get(void);

#endif
