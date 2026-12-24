
import numpy as np, cv2, json, os
from PIL import Image
UP=4
items=[("fireball",0.451,[1.8,11.5,33.5,50.4]),("giant",0.449,[2.0,12.1,33.5,50.4]),("musketeer",0.451,[-13.9,11.3,17.7,50.3]),("archers",0.452,[-1.5,11.4,30.1,50.4])]
im=Image.open("data/card_assets_150/fireball.png")
print("mode",im.mode, im.size, "alpha range", np.asarray(im)[:,:,3].min(), np.asarray(im)[:,:,3].max() if im.mode=="RGBA" else "n/a")
recs=json.load(open("scratch_geo/sift_fixed.json"))
# for each card pick one record
rows=[]
for card in ["fireball","giant","musketeer","archers","minions","mini-pekka"]:
    rs=[r for r in recs if r["card"]==card and r["inl"]>=8]
    if not rs: continue
    rows.append((card,rs[0]))
W,H=70,86
tiles=[]
for card,r in rows:
    a=np.asarray(Image.open(f"scratch_geo/fr_{r['v']}_{r['t']}.png").convert("RGB"))
    t=a[583:583+86,100+r["i"]*70:100+r["i"]*70+70]
    tiles.append((card,t,r))
print([ (c,r['inl'],r['s']) for c,_,r in tiles])
# paste: tile | asset with box drawn
sheet=Image.new("RGB",(6*170, 2*110),(10,10,10))
from PIL import ImageDraw
d=ImageDraw.Draw(sheet)
for k,(card,t,r) in enumerate(tiles):
    sheet.paste(Image.fromarray(t).resize((70*2,86*2),Image.NEAREST),(k*170,10))
    asr=Image.open(f"data/card_assets_150/{card}.png").convert("RGB")
    d2=ImageDraw.Draw(asr)
    b=np.array(r["box"]); d2.polygon([tuple(p) for p in b],outline=(255,0,0),width=2)
    sheet.paste(asr,(k*170,120))
    d.text((k*170+4,0),f"{card} s={r['s']}",fill=(0,255,0))
sheet.save("scratch_geo/warp_check.png")
