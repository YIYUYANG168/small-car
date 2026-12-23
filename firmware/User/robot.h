/**
 * robot.h — 全局引脚定义与整车参数
 * 目标 MCU: STM32F103RCT6 (标准外设库 SPL)
 * 详细接线见 docs/接线图.md 与 docs/wiring.svg
 */
#ifndef __ROBOT_H
#define __ROBOT_H

#include "stm32f10x.h"
#include <stdint.h>
#include <math.h>

/* ================= 接线引脚 ================= */
/* 电机 A（左轮）：TB6612 PWMA=PA6(TIM3_CH1), AIN1=PA4, AIN2=PA5 */
#define ML_ENA_PORT   GPIOA
#define ML_ENA_PIN    GPIO_Pin_6
#define ML_IN1_PORT   GPIOA
#define ML_IN1_PIN    GPIO_Pin_4
#define ML_IN2_PORT   GPIOA
#define ML_IN2_PIN    GPIO_Pin_5

/* 电机 B（右轮）：TB6612 PWMB=PA7(TIM3_CH2), BIN1=PB0, BIN2=PB1 */
#define MR_ENB_PORT   GPIOA
#define MR_ENB_PIN    GPIO_Pin_7
#define MR_IN3_PORT   GPIOB
#define MR_IN3_PIN    GPIO_Pin_0
#define MR_IN4_PORT   GPIOB
#define MR_IN4_PIN    GPIO_Pin_1

/* TB6612FNG 使能：STBY 高电平工作、低电平待机。
 * 固件用 PB12 控制：motor_init() 拉高，上电复位阶段保持低（电机不会乱转）。
 * 若模块的 STBY 已直接接 3.3V，PB12 可以不接。 */
#define TB_STBY_PORT  GPIOB
#define TB_STBY_PIN   GPIO_Pin_12

/* 编码器（定时器编码器模式）
 * 左编码器: TIM2  CH1=PA0  CH2=PA1
 * 右编码器: TIM4  CH1=PB6  CH2=PB7
 */

/* MPU6050 软件 I2C：SCL=PB10, SDA=PB11 */
#define MPU_SCL_PORT  GPIOB
#define MPU_SCL_PIN   GPIO_Pin_10
#define MPU_SDA_PORT  GPIOB
#define MPU_SDA_PIN   GPIO_Pin_11

/* 无线模块 HC-05 接 USART1：TX=PA9, RX=PA10 */
/* 调试串口 USART2：TX=PA2, RX=PA3（可选） */

/* 板载 LED：PC13 */
#define LED_PORT      GPIOC
#define LED_PIN       GPIO_Pin_13

/* ================= 机械参数（需实测标定！） ================= */
#define WHEEL_RADIUS_MM     32.5f    /* 轮半径，65mm 轮 */
#define TRACK_WIDTH_MM      140.0f   /* 两驱动轮接地点间距 */
#define ENCODER_PPR         11.0f    /* 编码器每圈脉冲（单相） */
#define GEAR_RATIO          15.0f    /* 减速比，JGB520-333rpm 约 1:15 */
#define ENCODER_QUAD        4.0f     /* 四倍频 */
#define COUNTS_PER_WHEEL_REV (ENCODER_PPR * GEAR_RATIO * ENCODER_QUAD)

#define PI_F                3.14159265f
#define DEG2RAD             (PI_F / 180.0f)
#define RAD2DEG             (180.0f / PI_F)
#define MM_PER_COUNT        (2.0f * PI_F * WHEEL_RADIUS_MM / COUNTS_PER_WHEEL_REV)

/* ================= 控制参数 ================= */
#define CTRL_PERIOD_MS      10       /* 100Hz 控制周期 */
#define TELEM_PERIOD_MS     50       /* 20Hz 遥测上报 */
#define PWM_MAX             7199     /* TIM3 ARR = 7199 -> 10kHz */
#define VEL_MAX_MM_S        800.0f   /* 最大线速度 mm/s（可调） */
#define GOTO_TOL_MM         20.0f    /* 到点判定容差 */
#define GOTO_TURN_TOL_DEG   3.0f     /* 到点转向容差 */

/* ================= 融合/滤波参数 ================= */
#define YAW_GYRO_LSB_PER_DPS 65.5f   /* ±500dps 档位 */

#endif /* __ROBOT_H */
