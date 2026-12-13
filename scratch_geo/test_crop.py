
import numpy as np, cv2, glob, json, subprocess, os, itertools
from PIL import Image
ASSETS={}
for s in ["goblins","archers","minions","spear-goblins","fireball","giant","mini-pekka","musketeer"]:
    g=cv2.cvtColor(np.asarray(Image.open(f"data/card_assets_150/{s}.png").convert("RGB")),cv2.COLOR_RGB2GRAY).astype(np.float32)
    g=cv2.resize(g,(150,180))
    ASSETS[s]=g
VIDS=sorted(glob.glob(os.path.expanduser("~/.hermes/cra/videos/2026-12-13/*_web.mp4")))
print(len(VIDS),"videos")
# video-res geometry measured
X0,W,Y0,H=100,70,583,86
PARENT=(104,585,68,60)
def ncc(a,b):
    a=a-a.mean(); b=b-b.mean()
    return float((a*b).sum()/(np.linalg.norm(a)*np.linalg.norm(b)+1e-6))
def score(tile):
    t=cv2.resize(tile,(150,180),interpolation=cv2.INTER_AREA)
    t=t-t.mean()
    out={}
    for s,g in ASSETS.items():
        best=ncc(t,g)
        gt=g-g.mean()
        out[s]=best
    return out
res={"parent":[], "fixed":[]}
frames=[]
for v in VIDS[:6]:
    for tsec in (20,50,80,110,140,170):
        p=f"scratch_geo/fr_{os.path.basename(v)}_{tsec}.png"
        if not os.path.exists(p):
            subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-ss",str(tsec),"-i",v,"-frames:v","1",p],capture_output=True)
        if os.path.exists(p):
            a=np.asarray(Image.open(p).convert("RGB"))
            if a.shape[:2]==(704,420): frames.append(a)
print("frames",len(frames))
for kind in ("parent","fixed"):
    for a in frames:
        if kind=="parent":
            x0,y0,w,h=PARENT; cxs=[138,210,283,355]
            tiles=[a[y0:y0+h, cx-w//2:cx-w//2+w] for cx in cxs]
        else:
            tiles=[a[Y0:Y0+H, X0+i*70:X0+i*70+W] for i in range(4)]
        if any(t.size==0 for t in tiles): continue
        S=[score(t) for t in tiles]
        for sc in S:
            r=sorted(sc.items(),key=lambda kv:-kv[1])
            res[kind].append((len({x[0] for x in [r[0]]}),(r[0][1],r[1][1])))
for kind in res:
    arr=res[kind]
    m=np.array([a[1][0]-a[1][1] for a in arr]); v=np.array([a[1][0] for a in arr])
    print(kind, "n",len(arr), "top1",f"{np.mean(v):.3f}","margin med",f"{np.median(m):.3f}","margin<0.02 frac",f"{np.mean(m<0.02):.2f}","n<0.01",int((m<0.01).sum()))
