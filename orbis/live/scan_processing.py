"""Small, bounded yaw corrections around the physical pivot. No scale or translation."""
import csv
import math
import struct
import random

def estimate_rotations(samples,cancel):
    import numpy as np
    from scipy.spatial import cKDTree

    def eligible(points):
        xyz=np.asarray(points,dtype=float).reshape(-1,3)
        return xyz[np.hypot(xyz[:,0],xyz[:,1])>.35]

    result=[dict(deg=0.,reason="reference")]
    ref=eligible(samples[0])
    tree=cKDTree(ref) if len(ref)>=400 else None
    for sample in samples[1:]:
        if cancel.is_set():
            raise InterruptedError("STOP")
        cur=eligible(sample)
        if tree is None or len(cur)<400:
            result.append(dict(deg=0.,reason="sparse"))
            continue
        rng=np.random.default_rng(413)
        test=cur[rng.choice(len(cur),min(len(cur),4000),replace=False)]
        def loss(deg,points):
            a=math.radians(deg)
            c,s=math.cos(a),math.sin(a)
            x,y,z=points.T
            rot=np.column_stack((c*x-s*y,s*x+c*y,z))
            dist=tree.query(rot,distance_upper_bound=.06)[0]
            return float(np.mean(np.minimum(dist,.06)))
        # Estimate on one subset, accept only on an independent subset.
        train,valid=test[::2],test[1::2]
        coarse=min(range(-10,11,2),key=lambda k:loss(k/10,train))
        angle=min(range(coarse*10-10,coarse*10+11,2),key=lambda k:loss(k/100,train))/100
        before,after=loss(0,valid),loss(angle,valid)
        ok=abs(angle)<1 and before<.045 and after<before*.995 and after<loss(0,train)*1.3
        if ok and loss(angle,train)>=loss(0,train)*.995:
            ok=False
        result.append(dict(deg=angle if ok else 0.,reason="accepted" if ok else "weak",
                           before_mm=round(before*1000,3),after_mm=round((after if ok else before)*1000,3)))
    return result


def estimate_csv(scan,cancel):
    count=scan.meta["passes"]
    if count<2:
        return [dict(deg=0.,reason="single")]
    # Reservoir samples cap memory independently of speed and scan duration.
    sets=[[] for _ in range(count)]
    totals=[0]*count
    rng=random.Random(137)
    with scan.csv.open() as src:
        rows=csv.reader(src)
        next(rows)
        for i,row in enumerate(rows):
            if i%1024==0 and cancel.is_set():
                raise InterruptedError("STOP")
            j=int(row[7])-1
            if not 0<=j<count:
                raise ValueError("Chybné číslo průjezdu")
            totals[j]+=1
            cap=50000 if j==0 else 6000
            k=totals[j]-1 if totals[j]<=cap else rng.randrange(totals[j])
            if k<cap:
                xyz=tuple(map(float,row[:3]))
                if k<len(sets[j]):
                    sets[j][k]=xyz
                else:
                    sets[j].append(xyz)
    return estimate_rotations(sets,cancel)


def rotated_rows(scan,cancel,*,with_pass=False):
    offsets=scan.meta.get("alignment",[])
    rot=[(math.cos(math.radians(m["deg"])),math.sin(math.radians(m["deg"]))) for m in offsets]
    with scan.csv.open() as src:
        rows=csv.reader(src)
        next(rows,None)
        for i,r in enumerate(rows):
            if i%1024==0 and cancel.is_set():
                raise InterruptedError("STOP")
            x,y,z=map(float,r[:3])
            if rot:
                c,s=rot[int(r[7])-1]
                x,y=c*x-s*y,s*x+c*y
            point=x,y,z,int(r[3])
            yield (*point,int(r[7])) if with_pass else point


def rgb(x,y,z,mode,outdoor=False):
    # Fixed metric colour scales shared with the viewer.
    if mode=="height":
        t=(z+3)/12 if outdoor else (z+2)/4
    else:
        t=math.sqrt(x*x+y*y+z*z)/(9 if outdoor else 4)
    u=max(0.,min(1.,t))*4
    palette=((75,83,217),(33,173,244),(55,220,170),(253,212,87),(248,97,73))
    i=min(3,int(u))
    return [round(a+(b-a)*(u-i)) for a,b in zip(palette[i],palette[i+1])]


def write_color(scan,cancel):
    mode=scan.meta["color_mode"]
    outdoor=scan.meta.get("filter_mode")=="outdoor"
    tmp=scan.path/"color.ply.tmp"
    try:
        preview=scan.path/"preview.tmp"
        stride=max(1,math.ceil(scan.meta["points"]/150000))
        with tmp.open("w") as out,preview.open("wb") as samples:
            out.write(f"ply\nformat ascii 1.0\ncomment HanzScan {mode} false color, metres\nelement vertex {scan.meta['points']}\nproperty float x\nproperty float y\nproperty float z\nproperty uchar quality\nproperty uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n")
            for i,(x,y,z,q) in enumerate(rotated_rows(scan,cancel)):
                if scan.meta.get("mirror_y"):
                    y=-y
                if scan.meta.get("flip_z"):
                    z=-z
                if i%stride==0:
                    samples.write(struct.pack("<fff",x,y,z))
                r,g,b=rgb(x,y,z,mode,outdoor)
                out.write(f"{x:.7f} {y:.7f} {z:.7f} {q} {r} {g} {b}\n")
        preview.replace(scan.path/"preview.bin")
        tmp.replace(scan.path/"color.ply")
    finally:
        tmp.unlink(missing_ok=True)
        preview.unlink(missing_ok=True)

