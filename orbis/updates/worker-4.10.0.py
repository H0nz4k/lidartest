"""ORBiS multi-view CLIP. No cloud inference. Coordinates in metres, Z up."""
import json,subprocess,time,sys,os
import numpy as np
from PIL import Image,ImageFilter
import torch
from transformers import CLIPModel,CLIPTokenizerFast
from torch.nn.functional import normalize

CLASSES={'chair':'Židle','office chair':'Židle','table':'Stůl','desk':'Stůl','sofa':'Pohovka',
 'bookshelf':'Knihovna','cabinet':'Skříň','bed':'Postel','computer monitor':'Monitor',
 'standing person':'Postava','seated person':'Postava','bicycle':'Kolo','car':'Auto',
 'tree with branches':'Strom','tree trunk':'Kmen','bush':'Keř','wooden fence':'Plot',
 'small shed':'Kůlna','house':'Dům','bench':'Lavička','potted plant':'Rostlina',
 'box':'Krabice','rock':'Kámen','fragment of a wall':'?', 'flat surface':'?', 'random pile of debris':'?'}
MODEL='openai/clip-vit-base-patch32'
REV='3d74acf9a28c67741b2f4f2ea7635f0aaf6f0268'

def views(points):
    p=np.asarray(points,dtype=np.float32).reshape(-1,3)
    if not 80<=len(p)<=3072 or not (np.abs(p)<10000).all():raise ValueError('coordinates')
    lo,hi=np.percentile(p,[1,99],axis=0)
    if np.sort(hi-lo)[1]<.025:return []
    p=p-(hi+lo)/2
    frames=[]
    for i in range(6):
        a=i*np.pi/3+.21
        c,s=np.cos(a),np.sin(a)
        x,y,z=p.T
        v=y*c-x*s
        r=np.stack([x*c+y*s,-z*.94-v*.342,v*.94-z*.342],axis=1)
        low,high=np.percentile(r,[.5,99.5],axis=0)
        uv=np.rint((r[:,:2]-(low[:2]+high[:2])/2)*186/max(.001,max((high-low)[:2]))+112).astype(int)
        keep=((uv>=0)&(uv<224)).all(axis=1)
        im=np.full((224,224),255,np.uint8)
        shade=45+125*np.clip((r[:,2]-low[2])/max(.001,high[2]-low[2]),0,1)
        np.minimum.at(im,(uv[keep,1],uv[keep,0]),shade[keep].astype(np.uint8))
        frames.append(np.array(Image.fromarray(im).filter(ImageFilter.MinFilter(7 if len(p)<800 else 5)).filter(ImageFilter.GaussianBlur(.8))))
    return frames

def shape_evidence(p,ranked):
    # Independent check on metric geometry, never infer a precise species or a person.
    z=p[:,2]
    dz=float(np.percentile(z,95)-np.percentile(z,5))
    if dz<.085:
        q=p[:,:2]-np.median(p[:,:2],axis=0)
        axes=np.linalg.eigh(np.cov(q.T))[1]
        sizes=np.ptp(np.percentile(q@axes,[2,98],axis=0),axis=0)
        if min(sizes)>.29 and max(sizes)<2.7 and max(sizes)>.52 and np.percentile(abs(z-np.median(z)),80)<.03:
            return {'label':'Vodorovná deska','source':'shape','evidence':'90 % bodů v pásu '+str(round(100*dz))+' cm'}
    if len(p)<360 or dz<1.6:return None
    good=[]
    for band in np.array_split(p[z.argsort()],9):
        x,y=band[:,:2].T
        x0,y0,r2=np.linalg.lstsq(np.c_[2*x,2*y,np.ones_like(x)],x*x+y*y,rcond=None)[0]
        r=np.sqrt(max(0,x0*x0+y0*y0+r2))
        if not .085<r<.7:continue
        residual=np.median(abs(np.hypot(x-x0,y-y0)-r))
        # Demand real curvature above the noise; a flat wall has no consistent bow.
        v=np.stack([x-x0,y-y0],axis=1)
        along=v.mean(0)
        along/=max(1e-8,np.linalg.norm(along))
        w=abs(v@np.array([-along[1],along[0]]))
        mid,edge=np.percentile(w,[20,80])
        if np.median((v@along)[w<=mid])-np.median((v@along)[w>=edge])<max(.025,residual*1.25):continue
        if residual<min(.052,.105*r) and edge>.34*r:good.append((x0,y0,r))
    if len(good)<6:return None
    arr=np.array(good)
    center=np.median(arr,axis=0)
    match=(np.linalg.norm(arr[:,:2]-center[:2],axis=1)<.22)&(abs(arr[:,2]-center[2])<.32*center[2])
    if match.sum()<6:return None
    label='Možný kmen' if 'Kmen' in ranked or 'Strom' in ranked else 'Svislý válec'
    return {'label':label,'source':'shape+clip' if label=='Možný kmen' else 'shape',
            'evidence':str(int(match.sum()))+'/9 oblouků · výška vzorku %.2f m'%np.ptp(z)}

class Recognizer:
    @torch.inference_mode()
    def __init__(self,device,path=MODEL):
        kw={'revision':REV} if path==MODEL else {}
        self.device=device
        self.model=CLIPModel.from_pretrained(path,weights_only=True,**kw).eval().to(device)
        tok=CLIPTokenizerFast.from_pretrained(path,**kw)
        prompts=[t.format(k) for k in CLASSES for t in ['a grayscale 3D rendering of a {}','a depth map of a {}','a silhouette of a {}']]
        features=self.model.get_text_features(**tok(prompts,padding=True,return_tensors='pt').to(device))
        self.text=normalize(normalize(features).reshape(len(CLASSES),3,-1).mean(1))
        self.names=list(dict.fromkeys(CLASSES.values()))
        self.labels=list(CLASSES.values())
    @torch.inference_mode()
    def predict(self,xyz):
        frames=views(xyz)
        if not frames:return {'label':'?','votes':0}
        x=torch.tensor(np.stack(frames),device=self.device,dtype=torch.float32)[:,None]/255
        rgb=(x-x.new_tensor([.48145466,.4578275,.40821073])[None,:,None,None])/x.new_tensor([.26862954,.26130258,.27577711])[None,:,None,None]
        sim=(normalize(self.model.get_image_features(pixel_values=rgb))@self.text.T).cpu().numpy()
        scores=np.stack([sim[:,np.array(self.labels)==name].max(1) for name in self.names],axis=1)
        avg=scores.mean(0)
        second,best=avg.argsort()[-2:]
        votes=int((scores.argmax(1)==best).sum())
        label=self.names[best] if votes>=4 and avg[best]-avg[second]>=.012 and avg[best]>=.20 else '?'
        candidates=[self.names[i] for i in avg.argsort()[::-1] if self.names[i]!='?'][:2]
        p=np.asarray(xyz,dtype=np.float64).reshape(-1,3)
        size=np.ptp(np.percentile(p,[2,98],axis=0),axis=0)
        shape=shape_evidence(p,candidates)
        if shape:return shape
        # Reject physically implausible guesses, especially fragments classified as people.
        h,w=size[2],np.linalg.norm(size[:2])
        if label=='Postava' and not (votes>=5 and 1.05<h<2.4 and .32<w<1.9):label='?'
        if votes<5 or h<1.05 or h>=2.4 or not .32<w<1.9:
            candidates=[c for c in candidates if c!='Postava']
        if label in ('Strom','Kmen') and h<1.1:label='?'
        if label in ('Auto','Dům','Kůlna') and w<1.4:label='?'
        if label in ('Židle','Stůl') and (h<.28 or w<.28):label='?'
        if h<1.1:candidates=[c for c in candidates if c not in ('Strom','Kmen')]
        if w<1.4:candidates=[c for c in candidates if c not in ('Auto','Dům','Kůlna')]
        if h<.28 or w<.28:candidates=[c for c in candidates if c not in ('Židle','Stůl')]
        return {'label':label,'votes':votes,'alternatives':candidates}

def main():
    if not torch.cuda.is_available():sys.exit('CUDA není dostupná v prostředí Compute.')
    gpu=torch.cuda.get_device_name(0)
    print('GPU:',gpu,'· načítám CLIP',flush=True)
    ai=Recognizer('cuda')
    if '--check' in sys.argv:
        ai.predict(np.random.default_rng(42).random(300))
        return
    while True:
        proc=subprocess.Popen(['ssh','-T','-o','BatchMode=yes','-o','ServerAliveInterval=15','-o','ServerAliveCountMax=2',os.environ['ORBIS_HUB'],'python3 -u ~/.local/lib/orbis-ai/relay.py'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf-8')
        try:
            print('ORBIS AI · nech toto okno otevřené',flush=True)
            data={}
            while True:
                print(json.dumps(dict(data,gpu=gpu)),file=proc.stdin,flush=True)
                line=proc.stdout.readline()
                if not line:break
                job=json.loads(line)
                data={}
                if job:
                    result={k:ai.predict(x) for k,x in job['groups'].items()}
                    data={'id':job['id'],'result':result}
                    print('Zpracováno skupin:',len(result),flush=True)
                else:time.sleep(2)
        except (BrokenPipeError,ValueError) as err:print(err)
        finally:
            proc.terminate();proc.wait()
        print('SSH odpojeno, opakuji za 10 s.',flush=True);time.sleep(10)
if __name__=='__main__':main()
