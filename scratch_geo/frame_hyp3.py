
import numpy as np, cv2, glob, os
from PIL import Image
SL=["goblins","archers","minions","spear-goblins","fireball","giant","mini-pekka","musketeer"]
A={s:np.asarray(Image.open(f"data/card_assets_150/{s}.png").convert("RGB")) for s in SL}
def ncc(a,b):
    a=a.astype(np.float32); b=b.astype(np.float32); a-=a.mean(); b-=b.mean()
    return float((a*b).sum()/(np.linalg.norm(a)*np.linalg.norm(b)+1e-6))
def warp(asset,x0,y0,x1,y1,W=70,H=86):
    sx,sy=W/(x1-x0),H/(y1-y0)
    M=np.array([[sx,0,-x0*sx],[0,sy,-y0*sy]],np.float32)
    return cv2.warpAffine(asset,M,(W,H),flags=cv2.INTER_AREA)
W0=(9,10,139,169)
frames=sorted(glob.glob("scratch_geo/fr_*_web.mp4_*.png"))
n=0; rows=[]
for f in frames:
    a=np.asarray(Image.open(f).convert("RGB"))
    if a.shape[:2]!=(704,420): continue
    for i in range(4):
        t=a[583:669,100+i*70:100+i*70+70]
        tg=cv2.cvtColor(t,cv2.COLOR_RGB2GRAY)
        sc={s:ncc(cv2.cvtColor(warp(A[s],*W0),cv2.COLOR_RGB2GRAY),tg) for s in SL}
        r=sorted(sc.items(),key=lambda kv:-kv[1]); n+=1
        rows.append((os.path.basename(f),i,r[0][0],r[0][1],r[1][0],r[1][1]))
        if n<=16: print(os.path.basename(f)[3:9],i,"->",r[0][0],round(r[0][1],3),"|",r[1][0],round(r[1][1],3),"m",round(r[0][1]-r[1][1],3))
m=np.array([x[3]-x[5] for x in rows]); b=np.array([x[3] for x in rows])
print(f"n={n} bestNCC med={np.median(b):.3f} mean={b.mean():.3f} margin med={np.median(m):.3f} frac<0.01={np.mean(m<0.01):.2f}")
from collections import Counter
print(Counter(x[2] for x in rows))
