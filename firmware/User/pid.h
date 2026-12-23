#ifndef __PID_H
#define __PID_H

typedef struct {
    float kp, ki, kd;
    float integral;
    float prev_err;
    float out_min, out_max;
} PID;

void  pid_init(PID *p, float kp, float ki, float kd, float out_min, float out_max);
void  pid_reset(PID *p);
float pid_update(PID *p, float setpoint, float measured, float dt);

#endif
