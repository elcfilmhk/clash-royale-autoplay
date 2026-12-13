
import numpy as np, cv2
from PIL import Image
a=np.asarray(Image.open("shots/btl40.jpg").convert("RGB")).astype(int)
for x in (210,256,300):
    print("x=",x)
    for y in range(1100,1305,6):
        r,g,b=a[y,x]
        print(f"  y={y} rgb=({r:3d},{g:3d},{b:3d})")
