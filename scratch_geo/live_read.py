
import numpy as np, cv2, glob
from PIL import Image
SL=["goblins","archers","minions","spear-goblins","fireball","giant","mini-pekka","musketeer"]
A={s:np.asarray(Image.open(f"data/card_assets_150/{s}.png").convert("RGB")) for s in SL}
def ncc(a,b):
    a=a.astype(np.float32); b=b.astype(np.float32); a=a-a.mean(); b=b-b.mean()
    return float((a*b).sum()/(np.linalg.norm(a)*np.linalg.norm(b)+1e-6))
def warp_to(a,W,H,x0=9,y0=10,x1=139,y1=169):
    sx,sy=W/(x1-x0),H/(y1-y0)
    M=np.array([[sx,0,-x0*sx],[0,sy,-y0*sy]],np.float32)
    return cv2.warpAffine(a,M,(W,H),flags=cv2.INTER_AREA)
for f,L,R,T,B in (("shots/btl40.jpg",192,325,1112,1275),("shots/cal.jpg",192,325,1112,1275),("shots/battle_now.jpg",192,325,1112,1275)):
    a=np.asarray(Image.open(f).convert("RGB"))
    print("==",f)
    W=R-L; H=B-T
    for i in range(4):
        cx=[258,396,540,684][i]
        t=a[T:B, cx-W//2:cx+W//2]
        if t.shape[0]!=H or t.shape[1]!=W: print("crop fail",t.shape); continue
        sat=float(cv2.cvtColor(t,cv2.COLOR_RGB2HSV)[:,:,1].mean())
        sc={}
        for s in SL:
            g=cv2.cvtColor(warp_to(A[s],W,H),cv2.COLOR_RGB2GRAY)
            sc[s]=ncc(g,cv2.cvtColor(t,cv2.COLOR_RGB2GRAY))
        r=sorted(sc.items(),key=lambda kv:-kv[1])
        print(f"  slot{i} {W}x{H} sat={sat:5.1f} -> {r[0][0]:13s} {r[0][1]:.3f} | {r[1][0]:13s} {r[1][1]:.3f} m={r[0][1]-r[1][1]:.3f}")
