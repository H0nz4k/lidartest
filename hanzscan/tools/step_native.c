// HanzScan on Pi 3B+. Only the STEP line is owned here.
// EN and DIR, process lifetime and final GPIO parking stay with motor_worker.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/gpio.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>

struct shared {
    volatile uint8_t *stop;
    volatile uint32_t *beat, *pulses, *times;
    volatile int32_t *positions;
    volatile uint32_t *count;
    volatile int32_t *current;
    volatile uint32_t *intervals, *shortest, *longest, *worst;
};

static int64_t now_ns(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * INT64_C(1000000000) + t.tv_nsec;
}
#ifdef HS_TEST
static int level;
int step_open(void){ return open("/dev/null",O_WRONLY); }
static int set_step(int fd, int high) { (void)fd; level=high; return 0; }
int test_level(void) { return level; }
#else
int step_open(void) {
    int fd=open("/dev/gpiochip0",O_RDONLY|O_CLOEXEC);
    if (fd<0) return -errno;
    struct gpiochip_info info={0};
    struct gpio_v2_line_request req={0};
    int result;
    if (ioctl(fd,GPIO_GET_CHIPINFO_IOCTL,&info)<0) result=-errno;
    else if (!strstr(info.label,"bcm2835") && !strstr(info.label,"bcm2711")) result=-ENODEV;
    else {
        req.offsets[0]=23;
        req.num_lines=1;
        req.config.flags=GPIO_V2_LINE_FLAG_OUTPUT;
        snprintf(req.consumer,sizeof(req.consumer),"HanzScan-STEP");
        result=ioctl(fd,GPIO_V2_GET_LINE_IOCTL,&req)<0 ? -errno : req.fd;
    }
    close(fd);
    return result;
}
static int set_step(int fd, int high) {
    struct gpio_v2_line_values values={.mask=1,.bits=high?1:0};
    return ioctl(fd,GPIO_V2_LINE_SET_VALUES_IOCTL,&values)<0 ? -errno : 0;
}
#endif
int step_low(int fd) { return set_step(fd,0); }

static int guard(struct shared *s, int64_t t, uint32_t lease) {
    if (*s->stop) return -ECANCELED;
    if ((uint32_t)(t/1000000)-*s->beat > lease) {
        // A concurrent heartbeat newer than t looks ~2^32 ms old. Confirm
        // suspected expiry with the heartbeat sampled BEFORE the clock.
        uint32_t beat=__atomic_load_n(s->beat,__ATOMIC_ACQUIRE);
        if ((uint32_t)(now_ns()/1000000)-beat > lease) return -ETIMEDOUT;
        if (*s->stop) return -ECANCELED;
    }
    return 0;
}
#ifdef HS_TEST
int test_late_heartbeat(void) {
    uint8_t stop=0;
    int64_t t=now_ns();
    uint32_t beat=(uint32_t)(t/1000000);
    struct shared state={.stop=&stop,.beat=&beat};
    return guard(&state,t-1000000,1000);
}
#endif
static int until(struct shared *s,int64_t deadline,uint32_t lease) {
    for (;;) {
        int64_t t=now_ns(), left=deadline-t;
        int status=guard(s,t,lease);
        if (status || left<=0) return status;
        if (left<=80000) continue;
        int64_t wake=left>5100000 ? t+5000000 : deadline-70000;
        struct timespec ts={wake/1000000000,wake%1000000000};
        int r=clock_nanosleep(CLOCK_MONOTONIC,TIMER_ABSTIME,&ts,NULL);
        if (r && r!=EINTR) return -r;
    }
}
// Match turntable.hd_rate for both directions, including odd widths.
static double hd_rate(int i, int spr, const double *rates, unsigned nr, int ramp, double cap) {
    int width = ramp < 2 ? 2 : ramp;
    // A soft single segment may mirror just the start of a longer ramp.
    if (width > spr/2 && (nr!=1 || cap==100.)) width = spr/2;
    int turn = i/spr, offset = i%spr, left = offset < spr/2;
    int distance = left ? offset : spr-1-offset;
    double target = rates[turn];
    if (distance >= width) return target;
    int other = turn + (left ? -1 : 1);
    if (other < 0 || (unsigned)other >= nr) {
        double start = target/2;
        if (start < 1) start = 1;
        if (start > cap) start = cap;
        double t = (double)distance/width;
        return start + (target-start)*(t*t*(3-2*t));
    }
    double t = .5 - (distance+.5)/width;
    if (t <= 0) return target;
    return target + (rates[other]-target)*(t*t*(3-2*t));
}
#ifdef HS_TEST
double test_hd_rate(int i, int spr, const double *rates, unsigned nr, int ramp) {
    return hd_rate(i,spr,rates,nr,ramp,100.);
}
double test_soft_rate(int i, int spr, const double *rates, unsigned nr, int ramp, double cap) {
    return hd_rate(i,spr,rates,nr,ramp,cap);
}
#endif
// Optional per-thread control. Keep the existing shared ABI for older callers.
// scale[0] is the requested permille, scale[1] the applied factor.
static _Thread_local uint32_t *scale;
void step_governor(uint32_t *control) { scale=control; }

static double governed_rate(double rate, int64_t previous_ns) {
    if (!scale) return rate;
    uint32_t goal=__atomic_load_n(scale,__ATOMIC_ACQUIRE);
    uint32_t v=scale[1];
    if (goal<400 || goal>1000 || v<400 || v>1000) return rate;
    // At most 1200 permille/s down and 300/s up. Limit change per edge.
    static _Thread_local double fraction;
    if (!previous_ns || v==goal) fraction=0.;
    else {
        fraction+=(v>goal?1200.:300.)*previous_ns/1.e9;
        unsigned change=(unsigned)fraction;
        fraction-=change;
        if (change>20) change=20;
        if (v>goal) v-=change<v-goal?change:v-goal;
        else v+=change<goal-v?change:goal-v;
    }
    __atomic_store_n(scale+1,v,__ATOMIC_RELEASE);
    double scaled=rate*v/1000.;
    return scaled<1. ? 1. : scaled;
}

static int run_profile(int fd, struct shared *s,uint32_t size,uint32_t lease,
             int delta,double lo,double hi,int ramp, int spr, const double *rates, unsigned nr, double cap) {
    // All turns share this clock. No DIR, IPC, or ramp reset at a seam.
    if (spr) {
        if (spr<200 || spr>100000 || delta < -100*spr || delta > 100*spr ||
            delta%spr || (nr && (!rates || nr!=(unsigned)((delta<0?-delta:delta)/spr))))
            return -EINVAL;
        for (unsigned j=0;j<nr;j++)
            if (!(rates[j]>=1 && rates[j]<=3200)) return -EINVAL;
    } else if (nr || delta < -100000 || delta > 100000) return -EINVAL;
    if (!size || !lease || !delta ||
        !(lo>=1 && hi>=lo && hi<=3200) || ramp<1) return -EINVAL;
    int n=delta>0?delta:-delta, rc=0;
    int64_t deadline=now_ns(),prev=0,prev_period=0;
    for (int i=0;i<n;i++) {
        int k=i<n-1-i?i:n-1-i;
        double rate=nr?hd_rate(i,spr,rates,nr,ramp,cap):lo+(hi-lo)*(k<ramp?(double)k/ramp:1.);
        rate=governed_rate(rate,prev_period);
        int64_t period=(int64_t)(1000000000./rate+.5);
        if ((rc=until(s,deadline,lease))) break;
        if ((rc=set_step(fd,1))) break;
        int64_t edge=now_ns();
        uint32_t seq=*s->count, idx=seq%size;
        int32_t pos=*s->current+(delta>0?1:-1);
        s->times[idx]=(uint32_t)(edge/1000);
        s->positions[idx]=pos;
        *s->current=pos;
        __atomic_store_n(s->count,seq+1,__ATOMIC_RELEASE);
        ++*s->pulses;
        if (i) {
            int64_t dt=edge-prev, diff=dt-prev_period;
            uint32_t us=(dt+500)/1000, err=((diff<0?-diff:diff)+500)/1000;
            if (!*s->intervals || us<*s->shortest) *s->shortest=us;
            if (us>*s->longest) *s->longest=us;
            if (err>*s->worst) *s->worst=err;
            ++*s->intervals;
        }
        prev=edge; prev_period=period;
        // Never catch up a late edge with a burst. Preserve a low interval.
        if (edge-deadline>period/10) deadline=edge;
        deadline+=period;
        if ((rc=until(s,edge+period/2,lease))) break;
        if ((rc=set_step(fd,0))) break;
        int64_t earliest=now_ns()+period/4;
        if (deadline<earliest) deadline=earliest;
    }
    int low=step_low(fd);
    return rc?rc:(low?low:until(s,deadline,lease));
}

int step_run(int fd,struct shared *s,uint32_t size,uint32_t lease,
             int delta,double lo,double hi,int ramp) {
    return run_profile(fd,s,size,lease,delta,lo,hi,ramp,0,NULL,0,100.);
}

int step_turns(int fd,struct shared *s,uint32_t size,uint32_t lease,
               int delta,double lo,double hi,int ramp,int spr,const double *rates,unsigned nr) {
    if (!spr) return -EINVAL;
    return run_profile(fd,s,size,lease,delta,lo,hi,ramp,spr,rates,nr,100.);
}

int step_turns_soft(int fd,struct shared *s,uint32_t size,uint32_t lease,
                    int delta,double lo,double hi,int ramp,int spr,const double *rates,unsigned nr,double cap) {
    if (!spr || !nr || !(cap>=1 && cap<=100)) return -EINVAL;
    return run_profile(fd,s,size,lease,delta,lo,hi,ramp,spr,rates,nr,cap);
}
