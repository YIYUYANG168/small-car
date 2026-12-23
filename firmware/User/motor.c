#include "motor.h"
#include "robot.h"

/* 电机驱动：TB6612FNG 双路 H 桥（每路 1.2A 连续 / 3.2A 峰值，VM 2.5~13.5V）
 * 左路: PWMA=PA6(TIM3_CH1), AIN1=PA4, AIN2=PA5, 输出 AO1/AO2
 * 右路: PWMB=PA7(TIM3_CH2), BIN1=PB0, BIN2=PB1, 输出 BO1/BO2
 * STBY=PB12（高电平使能）。控制逻辑与原 L298N 接法一致：
 *   AIN1=1,AIN2=0 正转；AIN1=0,AIN2=1 反转；两者都为 0 停止（滑行）。
 */
void motor_init(void)
{
    GPIO_InitTypeDef  g;
    TIM_TimeBaseInitTypeDef tb;
    TIM_OCInitTypeDef oc;

    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOA | RCC_APB2Periph_GPIOB | RCC_APB2Periph_AFIO, ENABLE);
    RCC_APB1PeriphClockCmd(RCC_APB1Periph_TIM3, ENABLE);

    /* 方向控制引脚：推挽输出 */
    g.GPIO_Mode  = GPIO_Mode_Out_PP;
    g.GPIO_Speed = GPIO_Speed_50MHz;

    g.GPIO_Pin = ML_IN1_PIN; GPIO_Init(ML_IN1_PORT, &g);
    g.GPIO_Pin = ML_IN2_PIN; GPIO_Init(ML_IN2_PORT, &g);
    g.GPIO_Pin = MR_IN3_PIN; GPIO_Init(MR_IN3_PORT, &g);
    g.GPIO_Pin = MR_IN4_PIN; GPIO_Init(MR_IN4_PORT, &g);

    /* TB6612 STBY：先保持低（待机），PWM 就绪后再拉高使能 */
    g.GPIO_Mode = GPIO_Mode_Out_PP;
    g.GPIO_Pin  = TB_STBY_PIN; GPIO_Init(TB_STBY_PORT, &g);
    GPIO_ResetBits(TB_STBY_PORT, TB_STBY_PIN);

    /* PWM 引脚：复用推挽输出 PA6/PA7 */
    g.GPIO_Mode = GPIO_Mode_AF_PP;
    g.GPIO_Pin  = ML_ENA_PIN; GPIO_Init(ML_ENA_PORT, &g);
    g.GPIO_Pin  = MR_ENB_PIN; GPIO_Init(MR_ENB_PORT, &g);

    /* TIM3 PWM：72MHz / 7200 = 10kHz */
    tb.TIM_Prescaler         = 0;
    tb.TIM_CounterMode       = TIM_CounterMode_Up;
    tb.TIM_Period            = PWM_MAX;
    tb.TIM_ClockDivision     = 0;
    tb.TIM_RepetitionCounter = 0;
    TIM_TimeBaseInit(TIM3, &tb);

    TIM_OCStructInit(&oc);
    oc.TIM_OCMode      = TIM_OCMode_PWM1;
    oc.TIM_OutputState = TIM_OutputState_Enable;
    oc.TIM_Pulse       = 0;
    oc.TIM_OCPolarity  = TIM_OCPolarity_High;

    TIM_OC1Init(TIM3, &oc); /* CH1 -> PA6 (PWMA) */
    TIM_OC2Init(TIM3, &oc); /* CH2 -> PA7 (PWMB) */
    TIM_OC1PreloadConfig(TIM3, TIM_OCPreload_Enable);
    TIM_OC2PreloadConfig(TIM3, TIM_OCPreload_Enable);
    TIM_ARRPreloadConfig(TIM3, ENABLE);
    TIM_Cmd(TIM3, ENABLE);

    motor_stop();
    GPIO_SetBits(TB_STBY_PORT, TB_STBY_PIN);   /* STBY=1：退出待机，开始响应 PWM */
}

static void set_dir(GPIO_TypeDef *p1, uint16_t pin1, GPIO_TypeDef *p2, uint16_t pin2, int8_t dir)
{
    if (dir > 0) {           /* 正转 */
        GPIO_SetBits(p1, pin1);
        GPIO_ResetBits(p2, pin2);
    } else if (dir < 0) {    /* 反转 */
        GPIO_ResetBits(p1, pin1);
        GPIO_SetBits(p2, pin2);
    } else {                 /* 停/滑行 */
        GPIO_ResetBits(p1, pin1);
        GPIO_ResetBits(p2, pin2);
    }
}

void motor_set(int16_t left_pwm, int16_t right_pwm)
{
    int8_t  dl = (left_pwm  > 0) ? 1 : ((left_pwm  < 0) ? -1 : 0);
    int8_t  dr = (right_pwm > 0) ? 1 : ((right_pwm < 0) ? -1 : 0);
    uint16_t pl = (uint16_t)((left_pwm  < 0) ? -left_pwm  : left_pwm);
    uint16_t pr = (uint16_t)((right_pwm < 0) ? -right_pwm : right_pwm);

    if (pl > PWM_MAX) pl = PWM_MAX;
    if (pr > PWM_MAX) pr = PWM_MAX;

    set_dir(ML_IN1_PORT, ML_IN1_PIN, ML_IN2_PORT, ML_IN2_PIN, dl);
    set_dir(MR_IN3_PORT, MR_IN3_PIN, MR_IN4_PORT, MR_IN4_PIN, dr);

    TIM_SetCompare1(TIM3, pl);
    TIM_SetCompare2(TIM3, pr);
}

void motor_stop(void)
{
    motor_set(0, 0);
}
