#include "mpu6050.h"
#include "robot.h"
#include "delay.h"

#define MPU_ADDR        0xD0    /* 0x68 << 1 */
#define MPU_WHO_AM_I    0x75
#define MPU_PWR_MGMT_1  0x6B
#define MPU_SMPLRT_DIV  0x19
#define MPU_CONFIG      0x1A
#define MPU_GYRO_CFG    0x1B
#define MPU_ACCEL_CFG   0x1C
#define MPU_GYRO_ZOUT_H 0x47

/* ---------- 软件 I2C ---------- */
#define SCL_H()  GPIO_SetBits(MPU_SCL_PORT, MPU_SCL_PIN)
#define SCL_L()  GPIO_ResetBits(MPU_SCL_PORT, MPU_SCL_PIN)

static void sda_out(void)
{
    GPIO_InitTypeDef g;
    g.GPIO_Pin   = MPU_SDA_PIN;
    g.GPIO_Mode  = GPIO_Mode_Out_PP;
    g.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(MPU_SDA_PORT, &g);
}

static void sda_in(void)
{
    GPIO_InitTypeDef g;
    g.GPIO_Pin   = MPU_SDA_PIN;
    g.GPIO_Mode  = GPIO_Mode_IPU;
    g.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(MPU_SDA_PORT, &g);
}

#define SDA_H()   GPIO_SetBits(MPU_SDA_PORT, MPU_SDA_PIN)
#define SDA_L()   GPIO_ResetBits(MPU_SDA_PORT, MPU_SDA_PIN)
#define SDA_READ() GPIO_ReadInputDataBit(MPU_SDA_PORT, MPU_SDA_PIN)

static void i2c_start(void)
{
    sda_out();
    SDA_H(); SCL_H(); delay_us(4);
    SDA_L(); delay_us(4);
    SCL_L();
}

static void i2c_stop(void)
{
    sda_out();
    SCL_L(); SDA_L(); delay_us(4);
    SCL_H(); SDA_H(); delay_us(4);
}

static uint8_t i2c_wait_ack(void)
{
    sda_in();
    SDA_H(); delay_us(2);
    SCL_H(); delay_us(2);
    uint8_t ack = SDA_READ() ? 1 : 0;
    SCL_L();
    sda_out();
    return ack; /* 0 = ACK */
}

static void i2c_send_byte(uint8_t b)
{
    uint8_t i;
    sda_out();
    for (i = 0; i < 8; i++) {
        SCL_L(); delay_us(2);
        if (b & 0x80) SDA_H(); else SDA_L();
        delay_us(2);
        SCL_H(); delay_us(2);
        b <<= 1;
    }
    SCL_L();
}

static uint8_t i2c_read_byte(uint8_t send_ack)
{
    uint8_t i, data = 0;
    sda_in();
    for (i = 0; i < 8; i++) {
        SCL_L(); delay_us(2);
        SCL_H(); delay_us(2);
        data <<= 1;
        if (SDA_READ()) data |= 1;
    }
    SCL_L();
    sda_out();
    if (send_ack) { SDA_L(); } else { SDA_H(); } /* 1=ACK */
    delay_us(2);
    SCL_H(); delay_us(2);
    SCL_L();
    return data;
}

/* ---------- MPU6050 读写 ---------- */
static void mpu_write_reg(uint8_t reg, uint8_t val)
{
    i2c_start();
    i2c_send_byte(MPU_ADDR);
    i2c_wait_ack();
    i2c_send_byte(reg);
    i2c_wait_ack();
    i2c_send_byte(val);
    i2c_wait_ack();
    i2c_stop();
}

static void mpu_read_regs(uint8_t reg, uint8_t *buf, uint8_t len)
{
    uint8_t i;
    i2c_start();
    i2c_send_byte(MPU_ADDR);
    i2c_wait_ack();
    i2c_send_byte(reg);
    i2c_wait_ack();
    i2c_start();
    i2c_send_byte(MPU_ADDR | 0x01);
    i2c_wait_ack();
    for (i = 0; i < len; i++) {
        buf[i] = i2c_read_byte(i < (len - 1));
    }
    i2c_stop();
}

/* ---------- 状态 ---------- */
static float s_gyro_z_bias = 0.0f;
static float s_yaw_deg      = 0.0f;
static float s_gyro_z_dps   = 0.0f;
static uint8_t s_ok         = 0;

static int16_t read_gyro_z_raw(void)
{
    uint8_t b[2];
    mpu_read_regs(MPU_GYRO_ZOUT_H, b, 2);
    return (int16_t)((b[0] << 8) | b[1]);
}

uint8_t mpu6050_init(void)
{
    GPIO_InitTypeDef g;

    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOB | RCC_APB2Periph_AFIO, ENABLE);

    g.GPIO_Pin   = MPU_SCL_PIN;
    g.GPIO_Mode  = GPIO_Mode_Out_PP;
    g.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(MPU_SCL_PORT, &g);
    SCL_H();
    sda_out();
    SDA_H();
    delay_ms(10);

    /* 确认器件 */
    uint8_t who = 0;
    mpu_read_regs(MPU_WHO_AM_I, &who, 1);
    if (who != 0x68) {
        s_ok = 0;
        return 1;
    }

    mpu_write_reg(MPU_PWR_MGMT_1, 0x80); /* 复位 */
    delay_ms(100);
    mpu_write_reg(MPU_PWR_MGMT_1, 0x01); /* 唤醒，X 轴时钟 */
    delay_ms(20);
    mpu_write_reg(MPU_SMPLRT_DIV, 0x09); /* 内部采样 100Hz */
    mpu_write_reg(MPU_CONFIG,     0x03); /* DLPF ~44Hz */
    mpu_write_reg(MPU_GYRO_CFG,   0x08); /* ±500 dps */
    mpu_write_reg(MPU_ACCEL_CFG,  0x00); /* ±2g */

    s_yaw_deg = 0.0f;
    s_ok = 1;
    return 0;
}

void mpu6050_calibrate(void)
{
    int32_t sum = 0;
    uint16_t n;
    const uint16_t N = 500;

    for (n = 0; n < N; n++) {
        sum += read_gyro_z_raw();
        delay_ms(2);
    }
    s_gyro_z_bias = (float)sum / (float)N;
    s_yaw_deg = 0.0f;
}

void mpu6050_update(float dt)
{
    if (!s_ok) return;

    float raw = (float)read_gyro_z_raw() - s_gyro_z_bias;
    float dps = raw / YAW_GYRO_LSB_PER_DPS;
    s_gyro_z_dps = dps;
    s_yaw_deg += dps * dt;
}

float mpu6050_get_yaw(void)      { return s_yaw_deg; }
void  mpu6050_reset_yaw(void)    { s_yaw_deg = 0.0f; }
float mpu6050_get_gyro_z_dps(void) { return s_gyro_z_dps; }
