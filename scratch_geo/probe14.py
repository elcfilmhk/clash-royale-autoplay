
import numpy as np
from PIL import Image
a=Image.open("scratch_geo/fr_011630_1_web.mp4_25.png").convert("RGB")
sheet=Image.new("RGB",(4*430,2*460),(20,20,20))
for k in range(4):
    t=a.crop((100+k*70,583,170+k*70,669))
    sheet.paste(t.resize((420,516),Image.LANCZOS),(k*430,0))
for k,s in enumerate(["spear-goblins","fireball","mini-pekka","giant"]):
    im=Image.open(f"data/card_assets_150/{s}.png").convert("RGB")
    sheet.paste(im.resize((420,504),Image.LANCZOS),(k*430,520))
sheet.save("scratch_geo/side.png")
print("ok")
