
import numpy as np, cv2, glob
from PIL import Image
SL=["goblins","archers","minions","spear-goblins","fireball","giant","mini-pekka","musketeer"]
A={s:cv2.cvtColor(np.asarray(Image.open(f"data/card_assets_150/{s}.png").convert("RGB")),cv2.COLOR_RGB2GRAY) for s in SL}
def ncc(a,b):
    a=a.astype(np.float32); b=b.astype(np.float32); a-=a.mean(); b-=b.mean()
    return float((a*b).sum()/(np.linalg.norm(a)*np.linalg.norm(b)+1e-6))
def warp_to(a,W,H,x0=9,y0=10,x1=139,y1=169):
    sx,sy=W/(x1-x0),H/(y1-y0)
    M=np.array([[sx,0,-x0*sx],[0,sy,-y0*sy]],np.float32)
    return cv2.warpAffine(a,M,(W,H),flags=cv2.INTER_AREA)
# verify top edge
tops=[]
fs=sorted(glob.glob("runs/miss-*.jpg"))[:60]
for f in fs:
    a=cv2.cvtColor(np.asarray(Image.open(f).convert("RGB")),cv2.COLOR_RGB2GRAY).astype(np.float32)
    band=a[1095:1135,200:740]
    gy=np.abs(cv2.Sobel(band,cv2.CV_32F,0,1,ksize=3)).mean(1)
    tops.append(1095+int(np.argmax(gy)))
print("top edge median",np.median(tops),"MAD",np.median(np.abs(np.array(tops)-np.median(tops))))
CX=[258,396,540,684]
res={"fixed":[], "parent":[], }
dup={"fixed":0,"parent":0}; nF=0
for f in sorted(glob.glob("runs/miss-*.jpg"))[:150]:
    a=np.asarray(Image.open(f).convert("RGB"))
    if a.shape[:2]!=(1340,800): continue
    nF+=1
    for kind in ("fixed","parent"):
        preds=[]
        for i,cx in enumerate(CX):
            if kind=="fixed":
                t=a[1112:1275, cx-66:cx+67]
            else:
                t=a[1128:1224, cx-70:cx+70]
            tg=cv2.cvtColor(t,cv2.COLOR_RGB2GRAY)
            T={s:warp_to(A[s],t.shape[1],t.shape[0]) for s in SL}
            sc=sorted(((ncc(T[s],tg),s) for s in SL),reverse=True)
            res[kind].append((sc[0][0],sc[0][0]-sc[1][0])); preds.append(sc[0][1])
        dup[kind]+= len(set(preds))<4
for kind in res:
    a=np.array(res[kind])
    print(f"{kind:7s} tiles {len(a)} bestNCC mean {a[:,0].mean():.3f} p10 {np.percentile(a[:,0],10):.3f} | margin mean {a[:,1].mean():.3f} med {np.median(a[:,1]):.3f} frac<0.05 {(a[:,1]<0.05).mean():.2f} | dup frames {dup[kind]}/{nF}")
