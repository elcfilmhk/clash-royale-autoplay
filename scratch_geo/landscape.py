
import numpy as np, cv2, json
from PIL import Image
SL=["goblins","archers","minions","spear-goblins","fireball","giant","mini-pekka","musketeer"]
A={}
for s in SL:
    g=cv2.cvtColor(np.asarray(Image.open(f"data/card_assets_150/{s}.png").convert("RGB")),cv2.COLOR_RGB2GRAY).astype(np.float32)
    A[s]=g
t=np.asarray(Image.open("scratch_geo/fr_011630_1_web.mp4_25.png").convert("RGB"))
print(t.shape)
tile=cv2.cvtColor(t[583:669,100:170],cv2.COLOR_RGB2GRAY).astype(np.float32)
print("tile",tile.shape,tile.mean())
def landscape(asset,tile,ks):
    out=[]
    for k in ks:
        h,w=asset.shape
        nw,nh=int(round(w*k)),int(round(h*k))
        if nw<tile.shape[1] or nh<tile.shape[0]: continue
        a=cv2.resize(asset,(nw,nh),interpolation=cv2.INTER_AREA)
        r=cv2.matchTemplate(a,tile,cv2.TM_CCOEFF_NORMED)
        i=np.unravel_index(np.argmax(r),r.shape)
        out.append((round(float(r[i]),4),round(k,3),i))
    out.sort(reverse=True)
    return out
ks=np.arange(0.42,1.3,0.02)
for s in ["musketeer","fireball","giant","archers"]:
    L=landscape(A[s],tile,ks)
    print(s, L[:4])
