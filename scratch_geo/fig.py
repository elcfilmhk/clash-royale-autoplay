
import numpy as np, cv2
from PIL import Image, ImageDraw
a=Image.open("shots/btl40.jpg").convert("RGB")
d=ImageDraw.Draw(a)
d.rectangle([186,1128,326,1224],outline=(255,40,40),width=3)     # parent live crop 140x96
d.rectangle([192,1112,325,1275],outline=(0,255,60),width=3)     # measured card box 133x163
a.crop((150,1060,780,1310)).resize((630*2,250*2),Image.LANCZOS).save("scratch_geo/geometry.png")
# tile comparison
src=np.asarray(Image.open("shots/btl40.jpg").convert("RGB"))
par=src[1128:1224,186:326]; fix=src[1112:1275,192:325]
A=cv2.cvtColor(np.asarray(Image.open("data/card_assets_150/fireball.png").convert("RGB")),cv2.COLOR_RGB2GRAY)
def warp_to(a,W,H,x0=9,y0=10,x1=139,y1=169):
    sx,sy=W/(x1-x0),H/(y1-y0)
    M=np.array([[sx,0,-x0*sx],[0,sy,-y0*sy]],np.float32)
    return cv2.warpAffine(a,M,(W,H),flags=cv2.INTER_AREA)
w=warp_to(A,133,163)
sheet=Image.new("RGB",(3*300+20,360),(12,12,12))
sheet.paste(Image.fromarray(par).resize((280,168),Image.LANCZOS),(10,10))
sheet.paste(Image.fromarray(fix).resize((225,275),Image.LANCZOS),(310,10))
sheet.paste(Image.fromarray(cv2.cvtColor(w,cv2.COLOR_GRAY2RGB)).resize((225,275),Image.LANCZOS),(610,10))
sheet.save("scratch_geo/crop_compare.png")
print("ok")
