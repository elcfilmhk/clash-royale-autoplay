
import numpy as np, cv2, subprocess
from PIL import Image
a=np.asarray(Image.open("shots/btl40.jpg").convert("RGB")).astype(int)
print("--- live x=300 fine top")
for y in range(1104,1126): print(y, tuple(a[y,300]))
print("--- live x=300 fine bottom")
for y in range(1262,1290): print(y, tuple(a[y,300]))
print("--- live row y=1160 fine x (left edge of card1)")
for x in range(180,230): print(x, tuple(a[1160,x]))
print("--- live row y=1160 right edge card4")
for x in range(730,760): print(x, tuple(a[1160,x]))
print("--- live row y=1160 gap")
for x in range(316,336): print(x, tuple(a[1160,x]))
