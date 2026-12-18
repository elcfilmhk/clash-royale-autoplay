
import numpy as np, cv2
from PIL import Image
def warp(asset,x0,y0,x1,y1,W=70,H=86):
    sx,sy=W/(x1-x0),H/(y1-y0)
    M=np.array([[sx,0,-x0*sx],[0,sy,-y0*sy]],np.float32)
    return cv2.warpAffine(asset,M,(W,H),flags=cv2.INTER_AREA)
W0=(9,10,139,169)
a=np.asarray(Image.open("scratch_geo/fr_011630_1_web.mp4_25.png").convert("RGB"))
sheet=Image.new("RGB",(4*300,2*380),(15,15,15))
for k,(card,idx) in enumerate([("spear-goblins",0),("fireball",1),("fireball",3),("archers",3)]):
    t=a[583:669,100+idx*70:170+idx*70]
    ast=np.asarray(Image.open(f"data/card_assets_150/{card}.png").convert("RGB"))
    w=warp(ast,*W0)
    wg=cv2.cvtColor(cv2.cvtColor(w,cv2.COLOR_RGB2GRAY),cv2.COLOR_GRAY2RGB)
    tg=cv2.cvtColor(cv2.cvtColor(t,cv2.COLOR_RGB2GRAY),cv2.COLOR_GRAY2RGB)
    sheet.paste(Image.fromarray(t).resize((290,356),Image.LANCZOS),(k*300,0))
    sheet.paste(Image.fromarray(np.clip(0.5*tg+0.5*wg,0,255).astype(np.uint8)).resize((290,356),Image.LANCZOS),(k*300,370))
sheet.save("scratch_geo/overlay.png")
print("saved")
