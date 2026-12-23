#include "led.h"
#include "robot.h"

void led_init(void)
{
    GPIO_InitTypeDef g;
    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOC, ENABLE);
    g.GPIO_Pin   = LED_PIN;
    g.GPIO_Mode  = GPIO_Mode_Out_PP;
    g.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(LED_PORT, &g);
    GPIO_SetBits(LED_PORT, LED_PIN); /* 默认熄灭（低电平点亮） */
}

void led_toggle(void)
{
    if (GPIO_ReadOutputDataBit(LED_PORT, LED_PIN))
        GPIO_ResetBits(LED_PORT, LED_PIN);
    else
        GPIO_SetBits(LED_PORT, LED_PIN);
}

void led_on(void)  { GPIO_ResetBits(LED_PORT, LED_PIN); }
void led_off(void) { GPIO_SetBits(LED_PORT, LED_PIN); }
