
import numpy as np, cv2
from PIL import Image
a=np.asarray(Image.open("scratch_geo/f30.png").convert("RGB")).astype(int)
print("shape",a.shape)
print("--- row y=610 x 85..125 (card1 left)")
for x in range(88,122,2): print(x, tuple(a[610,x]))
print("--- row y=610 x 150..185 (card1 right)")
for x in range(150,186,2): print(x, tuple(a[610,x]))
print("--- col x=130 y 570..600 (top)")
for y in range(572,600,2): print(y, tuple(a[y,130]))
print("--- col x=130 y 655..680 (bottom)")
for y in range(652,682,2): print(y, tuple(a[y,130]))
