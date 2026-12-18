
import numpy as np, cv2, glob
from PIL import Image
files=["shots/btl40.jpg","shots/battle_now.jpg","shots/close.jpg","shots/cal.jpg","shots/cur.jpg"]
for f in files:
    a=cv2.cvtColor(np.asarray(Image.open(f).convert("RGB")),cv2.COLOR_RGB2GRAY).astype(np.float32)
    band=a[1050:1300,200:740]
    gy=np.abs(cv2.Sobel(band,cv2.CV_32F,0,1,ksize=3))
    prof=gy.mean(1)
    top=np.argsort(prof)[-6:]
    print(f, [(int(t+1050), round(float(prof[t]),1)) for t in sorted(top)])
