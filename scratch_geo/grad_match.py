
import numpy as np, cv2, glob, os, json
from PIL import Image
SL=["goblins","archers","minions","spear-goblins","fireball","giant","mini-pekka","musketeer"]
A={s:np.asarray(Image.open(f"data/card_assets_150/{s}.png").convert("RGB")) for s in SL}
W,H=70,86
def warp(a,x0,y0,x1,y1):
    sx,sy=W/(x1-x0),H/(y1-y0)
    M=np.array([[sx,0,-x0*sx],[0,sy,-y0*sy]],np.float32)
    return cv2.warpAffine(a,M,(W,H),flags=cv2.INTER_AREA)
def gmap(rgb, size=32):
    g=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY) if rgb.ndim==3 else rgb
    g=cv2.resize(g,(size,size),interpolation=cv2.INTER_AREA).astype(np.float32)
    gx=cv2.Sobel(g,cv2.CV_32F,1,0,ksize=3); gy=cv2.Sobel(g,cv2.CV_32F,0,1,ksize=3)
    m=cv2.magnitude(gx,gy)
    m=(m-m.mean())/(m.std()+1e-6); v=m.ravel(); return v/np.linalg.norm(v)
W0=(9,10,139,169)
FT={s:gmap(warp(A[s],*W0)) for s in SL}
FR={s:gmap(cv2.cvtColor(warp(A[s],*W0),cv2.COLOR_RGB2GRAY)) for s in SL}
frames=sorted(glob.glob("scratch_geo/fr_*_web.mp4_*.png"))
rows=[]
for f in frames:
    a=np.asarray(Image.open(f).convert("RGB"))
    if a.shape[:2]!=(704,420): continue
    per=[]
    for i in range(4):
        t=a[583:669,100+i*70:170+i*70]
        v=gmap(t)
        sc={s:float(FT[s]@v) for s in SL}
        r=sorted(sc.items(),key=lambda kv:-kv[1])
        per.append((r[0][0],r[0][1],r[1][1]))
    rows.append((os.path.basename(f),per))
b=np.array([p[1] for _,ps in rows for p in ps]); m=np.array([p[1]-p[2] for _,ps in rows for p in ps])
print(f"gradient-map NCC n={len(b)} mean {b.mean():.3f} p10 {np.percentile(b,10):.3f} min {b.min():.3f}")
print(f"margin mean {m.mean():.3f} frac<0.05 {(m<0.05).mean():.2f} frac<0.02 {(m<0.02).mean():.2f}")
dup=sum(1 for _,ps in rows if len({p[0] for p in ps})<4); print("dup frames",dup,"/",len(rows))
from collections import Counter
print(Counter(p[0] for _,ps in rows for p in ps))
for f,ps in rows[:5]: print(f, ps)
