
import numpy as np
from PIL import Image
for s in ["giant","fireball","archers"]:
    im=Image.open(f"data/card_assets_150/{s}.png")
    a=np.asarray(im)
    al=a[:,:,3]
    ys,xs=np.where(al>200)
    print(s,"size",im.size,"opaque bbox x",xs.min(),xs.max(),"y",ys.min(),ys.max(),"opaque frac",round((al>200).mean(),3))
    # save on white
    bg=Image.new("RGB",im.size,(255,255,255)); bg.paste(im.convert("RGB"),(0,0),im.split()[3] if im.mode=="RGBA" else None)
    bg.resize((450,540),Image.NEAREST).save(f"scratch_geo/asset_{s}.png")
