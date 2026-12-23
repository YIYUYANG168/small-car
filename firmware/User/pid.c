#include "pid.h"

void pid_init(PID *p, float kp, float ki, float kd, float out_min, float out_max)
{
    p->kp = kp; p->ki = ki; p->kd = kd;
    p->integral = 0.0f;
    p->prev_err = 0.0f;
    p->out_min = out_min;
    p->out_max = out_max;
}

void pid_reset(PID *p)
{
    p->integral = 0.0f;
    p->prev_err = 0.0f;
}

float pid_update(PID *p, float setpoint, float measured, float dt)
{
    float err = setpoint - measured;
    float deriv = 0.0f;
    float out;

    if (dt > 1e-4f) deriv = (err - p->prev_err) / dt;
    p->prev_err = err;

    p->integral += err * dt;
    /* 积分限幅（抗饱和） */
    float i_max = (p->out_max > p->out_min) ? (p->out_max - p->out_min) : 1.0f;
    if (p->ki > 1e-6f) {
        float lim = i_max / p->ki;
        if (p->integral >  lim) p->integral =  lim;
        if (p->integral < -lim) p->integral = -lim;
    }

    out = p->kp * err + p->ki * p->integral + p->kd * deriv;
    if (out > p->out_max) out = p->out_max;
    if (out < p->out_min) out = p->out_min;
    return out;
}
