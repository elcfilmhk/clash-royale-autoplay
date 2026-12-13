
import numpy as np, cv2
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
LEFT=[192,334,477,619]; W=133; T,B=1112,1275
T_={s:warp_to(A[s],W,B-T) for s in SL}
for f in ("shots/btl40.jpg","shots/cal.jpg","shots/battle_now.jpg"):
    a=np.asarray(Image.open(f).convert("RGB"))
    print("==",f)
    for i in range(4):
        t=a[T:B, LEFT[i]:LEFT[i]+W]
        tg=cv2.cvtColor(t,cv2.COLOR_RGB2GRAY)
        g=tg.astype(np.float32)
        sc=sorted(((ncc(T_[s],tg),s) for s in SL),reverse=True)
        print(f"  slot{i} std {g.std():5.1f} sob {np.abs(cv2.Sobel(g,cv2.CV_32F,1,0,3)).mean():5.1f} -> {sc[0][1]:13s} {sc[0][0]:.3f} | {sc[1][1]:13s} {sc[1][0]:.3f} m={sc[0][0]-sc[1][0]:.3f}")
