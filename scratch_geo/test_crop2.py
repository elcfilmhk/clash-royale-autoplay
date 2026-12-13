
import numpy as np, cv2, glob, json, subprocess, os
from PIL import Image
SL=["goblins","archers","minions","spear-goblins","fireball","giant","mini-pekka","musketeer"]
A={}
for s in SL:
    g=cv2.cvtColor(np.asarray(Image.open(f"data/card_assets_150/{s}.png").convert("RGB")),cv2.COLOR_RGB2GRAY).astype(np.float32)
    A[s]=cv2.resize(g,(150,180))
def ncc(a,b):
    a=a-a.mean(); b=b-b.mean()
    return float((a*b).sum()/(np.linalg.norm(a)*np.linalg.norm(b)+1e-6))
def score(tile):
    t=cv2.cvtColor(tile,cv2.COLOR_RGB2GRAY).astype(np.float32)
    t=cv2.resize(t,(150,180),interpolation=cv2.INTER_AREA)
    return {s:ncc(t-t.mean(),g-g.mean()) for s,g in A.items()}
VIDS=sorted(glob.glob(os.path.expanduser("~/.hermes/cra/videos/2026-12-13/*_web.mp4")))
frames=[]
for v in VIDS[:12]:
    for tsec in (25,75,125):
        p=f"scratch_geo/fr_{os.path.basename(v)}_{tsec}.png"
        if not os.path.exists(p):
            subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-ss",str(tsec),"-i",v,"-frames:v","1",p],capture_output=True)
        if os.path.exists(p):
            a=np.asarray(Image.open(p).convert("RGB"))
            if a.shape[:2]==(704,420): frames.append((os.path.basename(v),tsec,a))
print("frames",len(frames))
X0,W,Y0,H=100,70,583,86
cxs=[138,210,283,355]; PW,PH,PTOP=68,60,585
out={"parent":{"top":[],"margin":[]},"fixed":{"top":[],"margin":[]}}
preds={}
for name,tsec,a in frames:
    for kind in out:
        if kind=="parent":
            tiles=[a[PTOP:PTOP+PH, cx-PW//2:cx-PW//2+PW] for cx in cxs]
        else:
            tiles=[a[Y0:Y0+H, X0+i*70:X0+i*70+W] for i in range(4)]
        for i,t in enumerate(tiles):
            sc=score(t); r=sorted(sc.items(),key=lambda kv:-kv[1])
            out[kind]["top"].append(r[0][1]); out[kind]["margin"].append(r[0][1]-r[1][1])
            preds.setdefault(kind,[]).append((name,tsec,i,r[0][0],round(r[1][1],3),round(r[0][1],3)))
for kind in out:
    t=np.array(out[kind]["top"]); m=np.array(out[kind]["margin"])
    print(f"{kind:7s} n={len(t)} meanNCC={t.mean():.3f} medNCC={np.median(t):.3f} margin med={np.median(m):.3f} frac margin<0.01={np.mean(m<0.01):.2f} <0.02={np.mean(m<0.02):.2f}")
from collections import Counter
for kind in preds:
    c=Counter(p[3] for p in preds[kind]); print(kind, dict(c))
json.dump(preds,open("scratch_geo/preds_crop.json","w"))
