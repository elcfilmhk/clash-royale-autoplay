
import numpy as np, cv2, glob, json
from PIL import Image
assets={}
for p in sorted(glob.glob("data/card_assets_150/*.png")):
    assets[p.split("/")[-1][:-4]] = np.asarray(Image.open(p).convert("RGB"))
ds=sorted(glob.glob("shots/decktile_*.jpg"))
print("decktile vs assets, best TM_CCOEFF_NORMED (scaled to 150x180):")
for d in ds:
    t=cv2.cvtColor(np.asarray(Image.open(d).convert("RGB")),cv2.COLOR_RGB2GRAY)
    t=cv2.resize(t,(150,180))
    best=[]
    for k,a in assets.items():
        g=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY)
        r=cv2.matchTemplate(g,t,cv2.TM_CCOEFF_NORMED)[0,0]
        best.append((r,k))
    best.sort(reverse=True)
    print(d.split("/")[-1], [(round(x,3),y) for x,y in best[:3]])
