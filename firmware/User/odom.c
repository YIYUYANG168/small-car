#include "odom.h"
#include "encoder.h"
#include "robot.h"
#include <math.h>

static OdomState s_odom;

void odom_init(void)
{
    s_odom.x_mm = 0.0f;
    s_odom.y_mm = 0.0f;
    s_odom.v_mm_s = 0.0f;
    s_odom.wheel_l_mm_s = 0.0f;
    s_odom.wheel_r_mm_s = 0.0f;
    s_odom.theta_odom_deg = 0.0f;
}

void odom_reset(void)
{
    encoder_reset();
    odom_init();
}

void odom_update(float dt, float heading_deg)
{
    int16_t dl = encoder_left_delta();
    int16_t dr = encoder_right_delta();

    float dist_l = (float)dl * MM_PER_COUNT;
    float dist_r = (float)dr * MM_PER_COUNT;
    float ds = (dist_l + dist_r) * 0.5f;
    float dtheta = (dist_r - dist_l) / TRACK_WIDTH_MM * RAD2DEG;

    s_odom.theta_odom_deg += dtheta;

    /* 位置沿（陀螺仪）航向积分 */
    float h = heading_deg * DEG2RAD;
    s_odom.x_mm += ds * cosf(h);
    s_odom.y_mm += ds * sinf(h);

    if (dt > 1e-4f) {
        s_odom.v_mm_s = ds / dt;
        s_odom.wheel_l_mm_s = dist_l / dt;
        s_odom.wheel_r_mm_s = dist_r / dt;
    }
}

const OdomState *odom_get(void)
{
    return &s_odom;
}
