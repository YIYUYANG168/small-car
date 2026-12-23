#include "comm.h"
#include "robot.h"

/* 帧队列（ISR 写，主循环读） */
#define COMM_Q_SIZE 8
static Frame s_q[COMM_Q_SIZE];
static volatile uint8_t s_q_head = 0, s_q_tail = 0;

static uint8_t s_seq_tx = 0;

void comm_init(void)
{
    GPIO_InitTypeDef  g;
    USART_InitTypeDef u;
    NVIC_InitTypeDef  n;
    Frame dummy;

    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOA | RCC_APB2Periph_USART1 | RCC_APB2Periph_AFIO, ENABLE);

    /* PA9 TX: 复用推挽；PA10 RX: 输入上拉 */
    g.GPIO_Pin   = GPIO_Pin_9;
    g.GPIO_Mode  = GPIO_Mode_AF_PP;
    g.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(GPIOA, &g);

    g.GPIO_Pin  = GPIO_Pin_10;
    g.GPIO_Mode = GPIO_Mode_IPU;
    GPIO_Init(GPIOA, &g);

    u.USART_BaudRate            = 115200;
    u.USART_WordLength          = USART_WordLength_8b;
    u.USART_StopBits            = USART_StopBits_1;
    u.USART_Parity              = USART_Parity_No;
    u.USART_HardwareFlowControl = USART_HardwareFlowControl_None;
    u.USART_Mode                = USART_Mode_Rx | USART_Mode_Tx;
    USART_Init(USART1, &u);

    USART_ITConfig(USART1, USART_IT_RXNE, ENABLE);

    NVIC_PriorityGroupConfig(NVIC_PriorityGroup_2);
    n.NVIC_IRQChannel                   = USART1_IRQn;
    n.NVIC_IRQChannelPreemptionPriority = 1;
    n.NVIC_IRQChannelSubPriority        = 1;
    n.NVIC_IRQChannelCmd                = ENABLE;
    NVIC_Init(&n);

    USART_Cmd(USART1, ENABLE);
    (void)dummy;
}

void USART1_IRQHandler(void)
{
    if (USART_GetITStatus(USART1, USART_IT_RXNE) != RESET) {
        uint8_t b = (uint8_t)USART_ReceiveData(USART1);
        Frame f;
        if (proto_feed(b, &f)) {
            uint8_t next = (uint8_t)((s_q_head + 1) % COMM_Q_SIZE);
            if (next != s_q_tail) {
                s_q[s_q_head] = f;
                s_q_head = next;
            }
        }
        USART_ClearITPendingBit(USART1, USART_IT_RXNE);
    }
}

uint8_t comm_seq_next(void)
{
    return s_seq_tx++;
}

void comm_send(uint8_t type, uint8_t seq, const uint8_t *payload, uint8_t len)
{
    uint8_t buf[48];
    uint16_t n = proto_encode(type, seq, payload, len, buf);
    uint16_t i;
    for (i = 0; i < n; i++) {
        while (USART_GetFlagStatus(USART1, USART_FLAG_TXE) == RESET) { }
        USART_SendData(USART1, buf[i]);
    }
    while (USART_GetFlagStatus(USART1, USART_FLAG_TC) == RESET) { }
}

int comm_poll(Frame *out)
{
    if (s_q_tail == s_q_head) return 0;
    *out = s_q[s_q_tail];
    s_q_tail = (uint8_t)((s_q_tail + 1) % COMM_Q_SIZE);
    return 1;
}
