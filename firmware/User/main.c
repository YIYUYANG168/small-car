#include "stm32f10x.h"
#include "robot.h"
#include "delay.h"
#include "led.h"
#include "motor.h"
#include "encoder.h"
#include "mpu6050.h"
#include "odom.h"
#include "pid.h"
#include "ctrl.h"
#include "comm.h"
#include "protocol.h"
#include <math.h>

static void send_ack(uint8_t ack_type, uint8_t ack_seq, uint8_t status)
{
    uint8_t p[3];
    p[0] = ack_type;
    p[1] = ack_seq;
    p[2] = status;
    comm_send(PROTO_TYPE_ACK, comm_seq_next(), p, 3);
}

static void handle_frames(void)
{
    Frame f;
    while (comm_poll(&f)) {
        switch (f.type) {
        case PROTO_TYPE_GOTO:
            if (f.len >= 10) {
                float x = (float)get_i32(&f.payload[0]);
                float y = (float)get_i32(&f.payload[4]);
                float vmax = (float)get_i16(&f.payload[8]);
                ctrl_set_goto(x, y, vmax);
                send_ack(f.type, f.seq, 0);
            } else {
                send_ack(f.type, f.seq, 1);
            }
            break;

        case PROTO_TYPE_VELOCITY:
            if (f.len >= 4) {
                float v = (float)get_i16(&f.payload[0]);
                float w = (float)get_i16(&f.payload[2]) * 0.01f * DEG2RAD;
                /* 新地面站在 w 后附 2 字节 vmax（全局限速）；旧 4 字节帧用 VEL_MAX_MM_S */
                float vmax = (f.len >= 6) ? (float)get_i16(&f.payload[4]) : VEL_MAX_MM_S;
                ctrl_set_velocity(v, w, vmax);
                send_ack(f.type, f.seq, 0);
            } else {
                send_ack(f.type, f.seq, 1);
            }
            break;

        case PROTO_TYPE_STOP:
            ctrl_stop();
            send_ack(f.type, f.seq, 0);
            break;

        case PROTO_TYPE_RESET:
            odom_reset();
            mpu6050_reset_yaw();
            ctrl_stop();
            send_ack(f.type, f.seq, 0);
            break;

        default:
            break;
        }
    }
}

static void send_telemetry(void)
{
    static uint8_t seq = 0;
    const OdomState *o = odom_get();
    float yaw = mpu6050_get_yaw();

    while (yaw >  180.0f) yaw -= 360.0f;
    while (yaw <= -180.0f) yaw += 360.0f;

    uint8_t p[18];
    put_i32(&p[0],  (int32_t)(o->x_mm));
    put_i32(&p[4],  (int32_t)(o->y_mm));
    put_i16(&p[8],  (int16_t)(yaw * 100.0f));
    put_i16(&p[10], (int16_t)(o->v_mm_s));
    put_i16(&p[12], (int16_t)(o->wheel_l_mm_s));
    put_i16(&p[14], (int16_t)(o->wheel_r_mm_s));
    p[16] = ctrl_get_status();
    p[17] = 0; /* battery 预留 */

    comm_send(PROTO_TYPE_TELEMETRY, seq++, p, 18);
}

int main(void)
{
    uint32_t last_ctrl = 0, last_telem = 0, last_led = 0;

    SystemCoreClockUpdate();
    delay_init();
    led_init();
    motor_init();
    encoder_init();
    comm_init();

    if (mpu6050_init() != 0) {
        /* 未检测到 MPU6050：LED 快闪提示，仍可运行（仅靠里程计） */
    }
    delay_ms(500);
    mpu6050_calibrate();

    odom_init();
    odom_reset();
    ctrl_init();

    while (1) {
        uint32_t now = millis();
        handle_frames();

        if ((now - last_ctrl) >= CTRL_PERIOD_MS) {
            float dt = (float)(now - last_ctrl) / 1000.0f;
            last_ctrl = now;
            if (dt > 0.1f) dt = 0.1f;

            mpu6050_update(dt);
            odom_update(dt, mpu6050_get_yaw());
            ctrl_update(dt);
        }

        if ((now - last_telem) >= TELEM_PERIOD_MS) {
            last_telem = now;
            send_telemetry();
        }

        if ((now - last_led) >= 500) {
            last_led = now;
            led_toggle();
        }
    }
}
