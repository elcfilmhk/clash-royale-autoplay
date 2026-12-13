
import numpy as np, cv2, csv, json
from PIL import Image
COLS,PER_PAGE,TILE_W,TILE_H,PAD,ROW_H=10,50,120,137,8,167
def load(csv_path,pages):
    rows=list(csv.DictReader(open(csv_path))); imgs=[Image.open(p).convert("RGB") for p in pages]; out=[]
    for i in range(len(rows)):
        r,c=divmod(i%PER_PAGE,COLS); x,y=PAD+c*(TILE_W+8),PAD+r*ROW_H
        out.append(imgs[i//PER_PAGE].crop((x,y,x+TILE_W,y+TILE_H)))
    return rows,out
rows,tiles=load("data/label_seed_A.csv",["shots/label_sheet_T1.png","shots/label_sheet_T2.png","shots/label_sheet_T3.png"])
cards=json.load(open("data/decks.json"))["decks"]["spear-giant"]["cards"]
slugs=[c.lower().replace(" ","-").replace(".","").replace("é","e") for c in cards]
sift=cv2.SIFT_create(nfeatures=800, contrastThreshold=0.005)
bf=cv2.BFMatcher()
ag={s:cv2.cvtColor(np.asarray(Image.open(f"data/card_assets_150/{s}.png").convert("RGB")),cv2.COLOR_RGB2GRAY) for s in slugs}
ag={k:cv2.resize(v,(300,360),interpolation=cv2.INTER_CUBIC) for k,v in ag.items()}
ak={k:(sift.detectAndCompute(v,None)) for k,v in ag.items()}
for t in tiles[:8]:
    g=cv2.cvtColor(np.asarray(t),cv2.COLOR_RGB2GRAY)
    g=cv2.resize(g,(360,411),interpolation=cv2.INTER_CUBIC)
    kp1,d1=sift.detectAndCompute(g,None)
    res=[]
    for s in slugs:
        kp2,d2=ak[s]
        if d2 is None or len(kp1)<8: res.append((0,s,0,0,0)); continue
        m=bf.knnMatch(d1,d2,k=2)
        good=[a for a,b in m if a.distance<0.75*b.distance]
        if len(good)<4: res.append((0,s,len(good),0,0)); continue
        src=np.float32([kp1[a.queryIdx].pt for a in good]); dst=np.float32([kp2[a.trainIdx].pt for a in good])
        M,inl=cv2.estimateAffinePartial2D(src,dst,method=cv2.RANSAC,ransacReprojThreshold=6.0)
        n=int(inl.sum()) if inl is not None else 0
        sc=np.sqrt(abs(np.linalg.det(M[:2,:2]))) if M is not None else 0
        res.append((n,s,len(good),round(float(sc),3),good))
    res.sort(reverse=True,key=lambda r:r[0])
    print(len(kp1), [(r[0],r[1],r[2],r[3]) for r in res[:3]])
