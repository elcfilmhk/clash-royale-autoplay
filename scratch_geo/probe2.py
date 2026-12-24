
from PIL import Image
import numpy as np
for f in ["shots/btl40.jpg","shots/battle_now.jpg","shots/close.jpg"]:
    im = Image.open(f).convert("RGB")
    a=np.asarray(im)
    print(f, a.shape, a[1150:1230,180:740].mean())
    im.crop((170,1110,760,1260)).resize((590*2,150*2), Image.LANCZOS).save("scratch_geo/hand_"+f.split("/")[-1].replace(".jpg",".png"))
# deck tiles montage
import glob
ds = sorted(glob.glob("shots/decktile_*.jpg"))
print(ds)
m = Image.new("RGB",(170*len(ds),210),(0,0,0))
for k,d in enumerate(ds): m.paste(Image.open(d).convert("RGB"),(k*170,0))
m.save("scratch_geo/decktiles.png")
