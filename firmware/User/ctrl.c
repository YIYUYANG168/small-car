#include "ctrl.h"
#include "robot.h"
#include "odom.h"
#include "mpu6050.h"
#include "motor.h"
#include "pid.h"
#include <math.h>

typedef enum { CTRL_IDLE = 0, CTRL_GOTO = 1, CTRL_VELOCITY = 2 } CtrlState;

static CtrlState s_state = CTRL_IDLE;
static float s_tgt_x = 0.0f, s_tgt_y = 0.0f, s_tgt_vmax = 300.0f;
static float s_vel_v = 0.0f, s_vel_w = 0.0f; /* mm/s, rad/s */
static float s_vel_vmax = 300.0f;            /* 手动模式全局限速 mm/s */

static PID s_pid_l, s_pid_r;   /* 轮速环：mm/s -> PWM */
static PID s_pid_head;         /* 航向环：deg -> rad/s */

/* 参数（可实测微调） */
#define K_DIST        1.5f      /* mm/s per mm */
#define V_MIN         80.0f     /* 起步最小速度 mm/s */
#define K_HEAD        0.035f    /* rad/s per deg */
#define W_MAX         2.5f      /* 最大角速度 rad/s */
#define K_TURN        0.05f     /* 原地转向 rad/s per deg */
#define W_TURN_MAX    2.0f

static float wrap_deg(float a)
{
    while (a >  180.0f) a -= 360.0f;
    while (a <= -180.0f) a += 360.0f;
    return a;
}

static float clampf(float v, float lo, float hi)
{
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
}

void ctrl_init(void)
{
    pid_init(&s_pid_l, 12.0f, 80.0f, 0.0f, -PWM_MAX, PWM_MAX);
    pid_init(&s_pid_r, 12.0f, 80.0f, 0.0f, -PWM_MAX, PWM_MAX);
    pid_init(&s_pid_head, K_HEAD, 0.0f, 0.0f, -W_MAX, W_MAX);
    s_state = CTRL_IDLE;
    s_vel_vmax = 300.0f;
}

void ctrl_set_goto(float x_mm, float y_mm, float vmax_mm_s)
{
    s_tgt_x = x_mm;
    s_tgt_y = y_mm;
    /* 全局限速：与手动模式一致，限制到 50..VEL_MAX_MM_S；缺省回退 300 */
    if (vmax_mm_s <= 0.0f) vmax_mm_s = 300.0f;
    if (vmax_mm_s < 50.0f) vmax_mm_s = 50.0f;
    if (vmax_mm_s > VEL_MAX_MM_S) vmax_mm_s = VEL_MAX_MM_S;
    s_tgt_vmax = vmax_mm_s;
    pid_reset(&s_pid_l);
    pid_reset(&s_pid_r);
    pid_reset(&s_pid_head);
    s_state = CTRL_GOTO;
}

void ctrl_set_velocity(float v_mm_s, float w_rad_s, float vmax_mm_s)
{
    float wmax;

    /* 全局限速：50..VEL_MAX_MM_S；缺省/0 时回退到 300（或取较小安全值） */
    if (vmax_mm_s <= 0.0f) vmax_mm_s = 300.0f;
    if (vmax_mm_s < 50.0f) vmax_mm_s = 50.0f;
    if (vmax_mm_s > VEL_MAX_MM_S) vmax_mm_s = VEL_MAX_MM_S;
    s_vel_vmax = vmax_mm_s;

    s_vel_v = clampf(v_mm_s, -s_vel_vmax, s_vel_vmax);
    /* 差速混合后单轮目标速度 = v ± w*轮距/2，保证其绝对值不超过上限 */
    wmax = (s_vel_vmax - fabsf(s_vel_v)) / (TRACK_WIDTH_MM * 0.5f);
    if (wmax < 0.0f) wmax = 0.0f;
    s_vel_w = clampf(w_rad_s, -wmax, wmax);
    pid_reset(&s_pid_l);
    pid_reset(&s_pid_r);
    s_state = CTRL_VELOCITY;
}

void ctrl_stop(void)
{
    s_state = CTRL_IDLE;
    s_vel_v = s_vel_w = 0.0f;
    pid_reset(&s_pid_l);
    pid_reset(&s_pid_r);
    motor_stop();
}

uint8_t ctrl_get_status(void)
{
    return (uint8_t)s_state;
}

static void drive_wheels(float v_cmd, float w_rad_s, float dt)
{
    const OdomState *o = odom_get();
    float half = TRACK_WIDTH_MM * 0.5f;
    float vL = v_cmd - w_rad_s * half;
    float vR = v_cmd + w_rad_s * half;
    float lim = (s_state == CTRL_VELOCITY) ? s_vel_vmax : s_tgt_vmax;
    float peak = fmaxf(fabsf(vL), fabsf(vR));

    /* 全局限速兜底：无论手动还是 GOTO，混合后的两轮目标速度峰值都不超过上限。
       等比缩放同时保留转弯半径，避免只夹紧一个轮子把轨迹带偏。 */
    if (peak > lim && peak > 0.001f) {
        float scale = lim / peak;
        vL *= scale;
        vR *= scale;
    }

    float pL = pid_update(&s_pid_l, vL, o->wheel_l_mm_s, dt);
    float pR = pid_update(&s_pid_r, vR, o->wheel_r_mm_s, dt);

    motor_set((int16_t)pL, (int16_t)pR);
}

void ctrl_update(float dt)
{
    const OdomState *o = odom_get();
    float yaw = mpu6050_get_yaw();

    if (s_state == CTRL_IDLE) {
        motor_stop();
        pid_reset(&s_pid_l);
        pid_reset(&s_pid_r);
        return;
    }

    if (s_state == CTRL_VELOCITY) {
        drive_wheels(s_vel_v, s_vel_w, dt);
        return;
    }

    /* ---------- CTRL_GOTO ---------- */
    float dx = s_tgt_x - o->x_mm;
    float dy = s_tgt_y - o->y_mm;
    float dist = sqrtf(dx * dx + dy * dy);

    if (dist < GOTO_TOL_MM) {
        s_state = CTRL_IDLE;
        motor_stop();
        return;
    }

    float bearing = atan2f(dy, dx) * RAD2DEG;
    float err = wrap_deg(bearing - yaw);   /* 目标方位角 - 当前航向 */

    float v_cmd, w_cmd;

    if (fabsf(err) > 30.0f) {
        /* 大角度偏差：原地转向 */
        w_cmd = clampf(K_TURN * err, -W_TURN_MAX, W_TURN_MAX);
        v_cmd = 0.0f;
    } else {
        /* 朝向基本对准：前进 + 航向纠偏 */
        float v_lo = (s_tgt_vmax < V_MIN) ? s_tgt_vmax : V_MIN;
        v_cmd = clampf(K_DIST * dist, v_lo, s_tgt_vmax);
        w_cmd = clampf(K_HEAD * err, -W_MAX, W_MAX);
    }

    drive_wheels(v_cmd, w_cmd, dt);
}
