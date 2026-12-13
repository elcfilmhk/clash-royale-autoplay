
import numpy as np, cv2, glob, csv, os
from PIL import Image
# measure frame highlight position per tile, video tiles
tops=[]; lefts=[]; bots=[]; rights=[]
for f in sorted(glob.glob("scratch_geo/fr_*_web.mp4_*.png")):
    a=np.asarray(Image.open(f).convert("RGB"))
    if a.shape[:2]!=(704,420): continue
    for i in range(4):
        t=a[583:669,100+i*70:170+i*70].astype(np.float32)
        g=t.mean(2)
        tops.append(int(np.argmax(g[:, 10:60].mean(1)[:14])))
        bots.append(86-1-int(np.argmax(g[:, 10:60].mean(1)[::-1][:14])))
        lefts.append(int(np.argmax(g[15:70, :].mean(0)[:14])))
        rights.append(70-1-int(np.argmax(g[15:70, :].mean(0)[::-1][:14])))
for name,v in (("top",tops),("bottom",bots),("left",lefts),("right",rights)):
    v=np.array(v); print(f"{name:6s} mean {v.mean():5.2f} MAD {np.median(abs(v-np.median(v))):4.2f} p5 {np.percentile(v,5):.0f} p95 {np.percentile(v,95):.0f} std {v.std():.2f}")
