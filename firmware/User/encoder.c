#include "encoder.h"
#include "robot.h"

/* 左编码器 TIM2 (PA0/PA1)，右编码器 TIM4 (PB6/PB7)，编码器模式 TI12 */
static void encoder_tim_init(TIM_TypeDef *tim)
{
    TIM_TimeBaseInitTypeDef tb;
    tb.TIM_Prescaler         = 0;
    tb.TIM_CounterMode       = TIM_CounterMode_Up;
    tb.TIM_Period            = 0xFFFF;
    tb.TIM_ClockDivision     = 0;
    tb.TIM_RepetitionCounter = 0;
    TIM_TimeBaseInit(tim, &tb);

    TIM_EncoderInterfaceConfig(tim, TIM_EncoderMode_TI12,
                               TIM_ICPolarity_Rising, TIM_ICPolarity_Rising);
    /* 显式打开两个捕获通道（CC1E/CC2E）。标准库的 EncoderInterfaceConfig
       只配置接口，不置这两个使能位；打开后兼容性与 HAL 的 Encoder_Start 一致。 */
    TIM_CCxCmd(tim, TIM_Channel_1, TIM_CCx_Enable);
    TIM_CCxCmd(tim, TIM_Channel_2, TIM_CCx_Enable);
    TIM_SetCounter(tim, 0);
    TIM_Cmd(tim, ENABLE);
}

void encoder_init(void)
{
    GPIO_InitTypeDef g;

    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOA | RCC_APB2Periph_GPIOB | RCC_APB2Periph_AFIO, ENABLE);
    RCC_APB1PeriphClockCmd(RCC_APB1Periph_TIM2 | RCC_APB1Periph_TIM4, ENABLE);

    /* 编码器输入：浮空输入 */
    g.GPIO_Mode  = GPIO_Mode_IPU;
    g.GPIO_Speed = GPIO_Speed_50MHz;
    g.GPIO_Pin = GPIO_Pin_0 | GPIO_Pin_1; GPIO_Init(GPIOA, &g); /* TIM2 CH1/CH2 */
    g.GPIO_Pin = GPIO_Pin_6 | GPIO_Pin_7; GPIO_Init(GPIOB, &g); /* TIM4 CH1/CH2 */

    encoder_tim_init(TIM2);
    encoder_tim_init(TIM4);
}

void encoder_reset(void)
{
    TIM_SetCounter(TIM2, 0);
    TIM_SetCounter(TIM4, 0);
}

int16_t encoder_left_delta(void)
{
    int16_t d = (int16_t)TIM_GetCounter(TIM2);
    TIM_SetCounter(TIM2, 0);
    return d;
}

int16_t encoder_right_delta(void)
{
    int16_t d = (int16_t)TIM_GetCounter(TIM4);
    TIM_SetCounter(TIM4, 0);
    return d;
}
