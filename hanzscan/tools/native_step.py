"""ctypes bridge to the GPIO23-only STEP clock. No Python per edge."""
import ctypes as c
import errno
import os

class State(c.Structure):
    _fields_=[(key,c.c_void_p) for key in
              "stop beat pulses times positions count current intervals shortest longest worst".split()]


def check(rc):
    if rc==-errno.ECANCELED:
        raise InterruptedError("STOP")
    if rc<0:
        raise RuntimeError(f"STEP GPIO23: {os.strerror(-rc)}")
    return rc


class NativeStep:
    def __init__(self,path):
        self.lib=c.CDLL(str(path))
        self.lib.step_open.argtypes=[]
        self.lib.step_low.argtypes=[c.c_int]
        self.lib.step_run.argtypes=[c.c_int,c.POINTER(State),c.c_uint,c.c_uint,c.c_int,
                                    c.c_double,c.c_double,c.c_int]
        self.lib.step_turns.argtypes=self.lib.step_run.argtypes+[c.c_int,c.POINTER(c.c_double),c.c_uint]
        self.governor=getattr(self.lib,"step_governor",None)
        if self.governor:
            self.governor.argtypes=[c.POINTER(c.c_uint32)]
            self.governor.restype=None
        self.fd=check(self.lib.step_open())

    def run(self,delta,profile,h,stop,beat,pulses,lease,*,turn_steps=0,speeds=(),cap=None):
        control=getattr(h,"scale",None)
        if control is not None and not self.governor:
            raise RuntimeError("Chybí regulátor STEP, překompiluj step_native.c")
        if self.governor:
            self.governor(control)
        try:
            self._run(delta,profile,h,stop,beat,pulses,lease,turn_steps,speeds,cap)
        finally:
            if self.governor:
                self.governor(None)

    def _run(self,delta,profile,h,stop,beat,pulses,lease,turn_steps,speeds,cap):
        values=(stop,beat,pulses,h.time,h.pos,h.count,h.current,h.intervals,h.shortest,h.longest,h.worst)
        state=State(*(c.addressof(v) for v in values))
        args=(self.fd,c.byref(state),h.SIZE,lease,delta,*profile)
        if turn_steps:
            rates=(c.c_double*len(speeds))(*speeds)
            if cap is not None:
                run=self.lib.step_turns_soft
                run.argtypes=self.lib.step_turns.argtypes+[c.c_double]
                check(run(*args,turn_steps,rates,len(speeds),cap))
            else:
                check(self.lib.step_turns(*args,turn_steps,rates,len(speeds)))
        else:
            check(self.lib.step_run(*args))

    def off(self):
        check(self.lib.step_low(self.fd))

    def close(self):
        if self.fd>=0:
            os.close(self.fd)
            self.fd=-1
