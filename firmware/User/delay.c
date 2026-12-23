#include "delay.h"

static volatile uint32_t s_millis = 0;

/* SysTick 1ms 中断 */
void delay_init(void)
{
    SysTick_Config(SystemCoreClock / 1000);
}

void SysTick_Handler(void)
{
    s_millis++;
}

void delay_ms(uint32_t ms)
{
    uint32_t start = s_millis;
    while ((s_millis - start) < ms) { }
}

/* 基于 SysTick 计数值的忙等延时（微秒级） */
void delay_us(uint32_t us)
{
    uint32_t ticks = us * (SystemCoreClock / 1000000U);
    uint32_t elapsed = 0;
    uint32_t last = SysTick->VAL;
    while (elapsed < ticks) {
        uint32_t now = SysTick->VAL;
        if (now != last) {
            if (last > now)
                elapsed += (last - now);
            else
                elapsed += (last + (SysTick->LOAD + 1U) - now);
            last = now;
        }
    }
}

uint32_t millis(void)
{
    return s_millis;
}
