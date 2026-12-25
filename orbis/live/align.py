"""Coarse yaw/XY voting and 3D rigid trimmed ICP, metres."""
import numpy as np
from scipy.fft import rfft2,irfft2,next_fast_len
from scipy.spatial import cKDTree
from scipy.ndimage import maximum_filter,gaussian_filter

def voxel(x,size=.055):
    if not len(x):return x
    b=np.floor(x/size).astype('i8')
    if abs(b).max()>=50000:raise ValueError("Mimo prostor mapy")
    return x[np.unique(b@np.array([10000000000,100000,1]),return_index=True)[1]]

def sample(x,n):
    if len(x)<=n:return x
    return x[np.random.default_rng(42).choice(len(x),n,False)]

def rot(deg):
    a=np.deg2rad(deg);c,s=np.cos(a),np.sin(a)
    return np.array([[c,-s,0],[s,c,0],[0,0,1.]])

def fit(x,y):
    a,b=x.mean(0),y.mean(0)
    u,_,v=np.linalg.svd((x-a).T@(y-b))
    r=v.T@u.T
    if np.linalg.det(r)<0:
        v[-1]*=-1;r=v.T@u.T
    return r,b-a@r.T

def coarse(x,y,hint=None):
    res=.20
    radius=np.linalg.norm(x[:,:2],axis=1).max()+1
    low=y[:,:2].min(0)-radius
    shape=tuple(next_fast_len(int(k/res)+3) for k in y[:,:2].max(0)+radius-low)
    if max(shape)>1024:raise ValueError('Mapa příliš velká pro globální hledání')
    def grid(a):
        ij=np.floor(a/res).astype(int)
        g=np.bincount(ij[:,0]*shape[1]+ij[:,1],minlength=np.prod(shape)).reshape(shape)
        g=np.log1p(g.astype("f"));return rfft2(g-gaussian_filter(g,3))
    target=grid(y[:,:2]-low)
    guesses=[]
    if hint is not None:
        axes=[np.arange(n)*res+radius+low[i]-hint[i] for i,n in enumerate(shape)]
        outside=axes[0][:,None]**2+axes[1][None,:]**2>hint[2]**2
    for deg in range(0,360,4):
        xy=x[:,:2]@rot(deg)[:2,:2].T
        g=grid(xy+radius)
        score=irfft2(target*g.conj(),s=shape)
        if hint is not None:score[outside]=-np.inf
        peaks=np.nonzero(np.isfinite(score)&(score==maximum_filter(score,7)))
        v=score[peaks]
        for j in v.argsort()[-3:]:
            p=np.array([i[j] for i in peaks])*res+radius+low
            guesses.append((float(v[j]),deg,p))
    chosen=[]
    for val,deg,p in sorted(guesses,key=lambda z:-z[0]):
        if any(np.linalg.norm(t-p)<.7 and abs((deg-a+180)%360-180)<14 for _,a,t in chosen):continue
        chosen.append((val,deg,p))
        if len(chosen)==16:break
    return chosen

def register(source,target,hint=None):
    x=voxel(source,.10);y=voxel(target,.10)
    if min(len(x),len(y))<450:raise ValueError('Málo prostorových bodů')
    if np.linalg.eigvalsh(np.cov(x.T))[0]<.012:raise ValueError('Příliš plochá scéna')
    tree=cKDTree(y);xs=sample(x,3800)
    def refine(z,tree,r,t,limits):
        for lim in limits:
            a=z@r.T+t
            d,j=tree.query(a,distance_upper_bound=lim)
            ok=d<lim
            if ok.sum()<100:break
            ok &= d<max(.04,np.quantile(d[ok],.86)+1e-6)
            if ok.sum()<80:break
            dr,dt=fit(a[ok],tree.data[j[ok]])
            r,t=dr@r,dr@t+dt
            if np.linalg.norm(dt)<.0002 and np.linalg.norm(dr-np.eye(3))<.0002:break
        return r,t
    choices=[]
    xy_index=cKDTree(y[:,:2])
    for val,deg,p in coarse(x,y,hint):
        r=rot(deg)
        a=xs@r.T
        # Vote for height from nearby XY pairs, capped per query point.
        d,j=xy_index.query(a[:,:2]+p,k=6,distance_upper_bound=.24)
        mask=d<.24
        dz=y[j[mask],2]-np.broadcast_to(a[:,2,None],j.shape)[mask]
        hist,edges=np.histogram(dz,np.arange(-4.05,4.1,.10))
        t=np.r_[p,edges[hist.argmax()]+.05]
        r,t=refine(xs,tree,r,t,[.34]*7+[.20]*6)
        if hint is not None and np.linalg.norm(t[:2]-hint[:2])>hint[2]:continue
        dist=tree.query(xs@r.T+t,distance_upper_bound=.18)[0]
        choices.append((float(np.mean(np.maximum(0,1-(dist/.18)**2))),r,t))
    if not choices:raise ValueError("V okolí bodu není dost společných objektů.")
    choices.sort(key=lambda q:-q[0])
    best,r,t=choices[0]
    alt=max([v for v,a,b in choices if np.linalg.norm(t-b)>.55 or np.linalg.norm(r-a)>.20]+[0])
    dense=cKDTree(target)
    r,t=refine(sample(source,13500),dense,r,t,[.16]*10+[.095]*12)
    z=sample(source,30000)@r.T+t
    d,j=dense.query(z,distance_upper_bound=.12)
    hit=d<.09
    overlap=float(hit.mean());med=float(np.median(d[hit])) if hit.any() else 9.
    support=len(voxel(z[hit],.45))
    tilt=float(np.rad2deg(np.arccos(np.clip(r[2,2],-1,1))))
    reasons=[]
    if hint is not None and np.linalg.norm(t[:2]-hint[:2])>hint[2]:reasons.append("mimo zadané okolí")
    if overlap<.32 or med>.057 or support<55:reasons.append('slabý překryv')
    if best<.22 or best-alt<max(.065,best*.16):reasons.append('nejednoznačná poloha')
    if tilt>6:reasons.append('velký náklon')
    if hit.sum()<100 or np.linalg.eigvalsh(np.cov(z[hit].T))[0]<.025:reasons.append('málo prostorových opor')
    return dict(matrix=np.column_stack([r,t]).tolist(),overlap=overlap,median_m=med,score=best,alternative=alt,support=support,tilt=tilt,reason=', '.join(reasons))
