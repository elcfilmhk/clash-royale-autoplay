
import numpy as np, cv2, glob, os, json
from PIL import Image
SL=["goblins","archers","minions","spear-goblins","fireball","giant","mini-pekka","musketeer"]
A={}
for s in SL:
    im=Image.open(f"data/card_assets_150/{s}.png").convert("RGB")
    A[s]=np.asarray(im)
def tile_rgb(v,tsec,i):
    p=f"scratch_geo/fr_{v}_{tsec}.png"
    a=np.asarray(Image.open(p).convert("RGB")) if os.path.exists(p) else None
    if a is None or a.shape[:2]!=(704,420): return None
    return a[583:669,100+i*70:100+i*70+70]
def ncc(a,b):
    a=a.astype(np.float32); b=b.astype(np.float32)
    a=a-a.mean(); b=b-b.mean()
    return float((a*b).sum()/(np.linalg.norm(a)*np.linalg.norm(b)+1e-6))
# hypothesis: tile (70x86) == asset card box (9..139, 10..169)
def warp(asset, x0,y0,x1,y1, W=70,H=86):
    M=np.array([[ (x1-x0)/W,0,x0],[0,(y1-y0)/H,y0]],np.float32)
    return cv2.warpAffine(asset,M,(W,H),flags=cv2.INTER_AREA)
frames=sorted(glob.glob("scratch_geo/fr_*_web.mp4_25.png"))
print(len(frames))
W0=(9,10,139,169)
n=0
for f in frames[:14]:
    v=os.path.basename(f)[3:].replace(".mp4_25.png","")
    for i in range(4):
        t=tile_rgb(v,25,i)
        if t is None: continue
        sc={s:ncc(cv2.cvtColor(warp(A[s],*W0),cv2.COLOR_RGB2GRAY),cv2.cvtColor(t,cv2.COLOR_RGB2GRAY)) for s in SL}
        r=sorted(sc.items(),key=lambda kv:-kv[1])
        n+=1
        print(v[:12],i,"->",r[0][0],round(r[0][1],3)," 2nd",r[1][0],round(r[1][1],3),"m",round(r[0][1]-r[1][1],3))
print("n",n)
