#ifndef __MPU6050_H
#define __MPU6050_H

#include "stm32f10x.h"
#include <stdint.h>

uint8_t mpu6050_init(void);        /* 返回 0 成功 */
void    mpu6050_calibrate(void);   /* 上电静置时调用，标定陀螺零偏 */
void    mpu6050_update(float dt);  /* dt 秒，更新航向角积分 */
float   mpu6050_get_yaw(void);     /* 航向角（度，逆时针为正，上电为 0） */
void    mpu6050_reset_yaw(void);   /* 把当前航向清零 */
float   mpu6050_get_gyro_z_dps(void);

#endif
