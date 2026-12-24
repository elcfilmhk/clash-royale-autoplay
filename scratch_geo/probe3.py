
import numpy as np, cv2
from PIL import Image
for f in ["shots/btl40.jpg","shots/battle_now.jpg"]:
    a=np.asarray(Image.open(f).convert("RGB")).astype(np.int16)
    row=a[1150]
    # print luminance along x, coarse
    g=row.mean(1)
    print(f)
    # find local edges via gradient magnitude
    d=np.abs(np.diff(g))
    idx=np.argsort(d)[-40:]
    print(sorted(idx.tolist()))
    # column profile at a card centre
    col=a[:,256].mean(1)
    d2=np.abs(np.diff(col[1050:1300]))
    print("y edges near", sorted((np.argsort(d2)[-12:]+1050).tolist()))
