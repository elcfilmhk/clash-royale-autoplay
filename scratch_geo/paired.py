
import numpy as np, cv2, glob, os
from PIL import Image
SL=["goblins","archers","minions","spear-goblins","fireball","giant","mini-pekka","musketeer"]
A={s:np.asarray(Image.open(f"data/card_assets_150/{s}.png").convert("RGB")) for s in SL}
def ncc(a,b):
    a=a.astype(np.float32); b=b.astype(np.float32); a-=a.mean(); b-=b.mean()
    return float((a*b).sum()/(np.linalg.norm(a)*np.linalg.norm(b)+1e-6))
def warp_to(a,W,H,x0=9,y0=10,x1=139,y1=169):
    sx,sy=W/(x1-x0),H/(y1-y0)
    M=np.array([[sx,0,-x0*sx],[0,sy,-y0*sy]],np.float32)
    return cv2.warpAffine(a,M,(W,H),flags=cv2.INTER_AREA)
def scores(t):
    H,W=t.shape[:2]
    return {s:ncc(cv2.cvtColor(warp_to(A[s],W,H),cv2.COLOR_RGB2GRAY),cv2.cvtColor(t,cv2.COLOR_RGB2GRAY)) for s in SL}
frames=sorted(glob.glob("scratch_geo/fr_*_web.mp4_*.png"))
pairs=[]; dupF=0; dupP=0; nF=0
for f in frames:
    a=np.asarray(Image.open(f).convert("RGB"))
    if a.shape[:2]!=(704,420): continue
    nF+=1; predF=[]; predP=[]
    for i in range(4):
        tf=a[583:669,100+i*70:170+i*70]
        tp=a[585:645,138+i*72-34:138+i*72+34]
        sf=sorted(scores(tf).items(),key=lambda kv:-kv[1]); sp=sorted(scores(tp).items(),key=lambda kv:-kv[1])
        predF.append(sf[0][0]); predP.append(sp[0][0])
        if sf[0][1]>0.72 and sf[0][1]-sf[1][1]>0.2:
            pairs.append((sf[0][1], dict(sp)[sf[0][0]]))
    dupF+= len(set(predF))<4; dupP+= len(set(predP))<4
pr=np.array(pairs)
print(f"confident tiles under corrected crop: n={len(pr)} meanNCC {pr[:,0].mean():.3f}")
print(f"same card under parent crop: meanNCC {pr[:,1].mean():.3f}   (delta {pr[:,0].mean()-pr[:,1].mean():+.3f})")
print(f"frames with a duplicate read: corrected {dupF}/{nF}  parent {dupP}/{nF}")
