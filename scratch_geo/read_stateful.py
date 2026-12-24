
import numpy as np, cv2, glob, os, json
from PIL import Image
SL=["goblins","archers","minions","spear-goblins","fireball","giant","mini-pekka","musketeer"]
def load(s):
    a=np.asarray(Image.open(f"data/card_assets_150/{s}.png").convert("RGB"))
    g=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY)
    grey=np.stack([g]*3,-1)*0.8
    return a, grey.astype(np.uint8)
AC={s:load(s) for s in SL}
def ncc(a,b):
    a=a.astype(np.float32); b=b.astype(np.float32); a-=a.mean(); b-=b.mean()
    return float((a*b).sum()/(np.linalg.norm(a)*np.linalg.norm(b)+1e-6))
def warp(asset,x0,y0,x1,y1,W=70,H=86):
    sx,sy=W/(x1-x0),H/(y1-y0)
    M=np.array([[sx,0,-x0*sx],[0,sy,-y0*sy]],np.float32)
    return cv2.warpAffine(asset,M,(W,H),flags=cv2.INTER_AREA)
W0=(9,10,139,169)
GL={s:cv2.cvtColor(warp(AC[s][0],*W0),cv2.COLOR_RGB2GRAY) for s in SL}
GG={s:cv2.cvtColor(warp(AC[s][1],*W0),cv2.COLOR_RGB2GRAY) for s in SL}
def read(t):
    tg=cv2.cvtColor(t,cv2.COLOR_RGB2GRAY)
    sat=float(cv2.cvtColor(t,cv2.COLOR_RGB2HSV)[:,:,1].mean())
    greyed = sat<45
    sc={}
    for s in SL:
        sc[s]=max(ncc(GL[s],tg), ncc(GG[s],tg)) if greyed else ncc(GL[s],tg)
    r=sorted(sc.items(),key=lambda kv:-kv[1])
    return r[0][0],r[0][1],r[1][1],sat,greyed
frames=sorted(glob.glob("scratch_geo/fr_*_web.mp4_*.png"))
rows=[]
for f in frames:
    a=np.asarray(Image.open(f).convert("RGB"))
    if a.shape[:2]!=(704,420): continue
    per=[]
    for i in range(4):
        per.append(read(a[583:669,100+i*70:100+i*70+70]))
    rows.append((os.path.basename(f),per))
# stats
best=np.array([p[1] for _,ps in rows for p in ps]); marg=np.array([p[1]-p[2] for _,ps in rows for p in ps])
print(f"tiles {len(best)} bestNCC mean {best.mean():.3f} min {best.min():.3f} p10 {np.percentile(best,10):.3f}")
print(f"margin mean {marg.mean():.3f} frac<0.02 {(marg<0.02).mean():.2f}")
# distinctness within frame
dup=sum(1 for _,ps in rows if len({p[0] for p in ps})<4)
print("frames with duplicate read:",dup,"/",len(rows))
# lit vs grey
lit=np.array([p[1] for _,ps in rows for p in ps if not p[4]]); gre=np.array([p[1] for _,ps in rows for p in ps if p[4]])
print(f"lit n={len(lit)} mean {lit.mean():.3f}   grey n={len(gre)} mean {gre.mean():.3f}")
# coverage per match
from collections import Counter
for vid in sorted({f.split('fr_')[1][:6] for f,_ in rows}):
    sel=[ps for f,ps in rows if f.split('fr_')[1][:6]==vid]
    c=Counter(p[0] for ps in sel for p in ps)
    print(vid, dict(c))
