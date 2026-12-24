
import numpy as np, cv2, csv, json, os
from PIL import Image
COLS,PER_PAGE,TILE_W,TILE_H,PAD,ROW_H=10,50,120,137,8,167
def load(csv_path,pages):
    rows=list(csv.DictReader(open(csv_path))); imgs=[Image.open(p).convert("RGB") for p in pages]; out=[]
    for i in range(len(rows)):
        r,c=divmod(i%PER_PAGE,COLS); x,y=PAD+c*(TILE_W+8),PAD+r*ROW_H
        out.append(imgs[i//PER_PAGE].crop((x,y,x+TILE_W,y+TILE_H)))
    return rows,out
def hsv_sat(t):
    a=np.asarray(t).astype(np.uint8); return float(cv2.cvtColor(a,cv2.COLOR_RGB2HSV)[:,:,1].mean())
cards=json.load(open("data/decks.json"))["decks"]["spear-giant"]["cards"]
slugs=[c.lower().replace(" ","-").replace(".","").replace("é","e") for c in cards]
sift=cv2.SIFT_create(nfeatures=1500, contrastThreshold=0.003, edgeThreshold=12)
bf=cv2.BFMatcher()
UP=3
ag={}
for s in slugs:
    g=cv2.cvtColor(np.asarray(Image.open(f"data/card_assets_150/{s}.png").convert("RGB")),cv2.COLOR_RGB2GRAY)
    g=cv2.resize(g,(150*UP,180*UP),interpolation=cv2.INTER_CUBIC)
    ag[s]=sift.detectAndCompute(g,None)
recs=[]
for pref,pages,csvp in (("T",["shots/label_sheet_T1.png","shots/label_sheet_T2.png","shots/label_sheet_T3.png"],"data/label_seed_A.csv"),):
    rows,tiles=load(csvp,pages)
    for row,t in zip(rows,tiles):
        g=cv2.cvtColor(np.asarray(t),cv2.COLOR_RGB2GRAY)
        kp1,d1=sift.detectAndCompute(cv2.resize(g,(TILE_W*UP,TILE_H*UP),interpolation=cv2.INTER_CUBIC),None)
        if d1 is None or len(kp1)<10: continue
        cands=[]
        for s in slugs:
            kp2,d2=ag[s]
            m=bf.knnMatch(d1,d2,k=2)
            good=[a for a,b in m if a.distance<0.72*b.distance]
            if len(good)<5: continue
            src=np.float32([kp1[a.queryIdx].pt for a in good]); dst=np.float32([kp2[a.trainIdx].pt for a in good])
            M,inl=cv2.estimateAffinePartial2D(src,dst,method=cv2.RANSAC,ransacReprojThreshold=5.0,confidence=0.995,maxIters=5000)
            if M is None: continue
            n=int(inl.sum())
            sc=float(np.sqrt(abs(np.linalg.det(M[:2,:2]))))
            cands.append((n,s,sc,M,1.0*n/max(1,len(kp1))))
        cands.sort(key=lambda c:-c[0])
        if not cands: continue
        n,s,sc,M,ratio=cands[0]
        recs.append(dict(id=row["id"],card=s,inl=n,inl2=cands[1][0] if len(cands)>1 else 0,
            scale=round(sc,3),sat=round(hsv_sat(t),1),M=np.round(M,3).tolist()))
json.dump(recs,open("scratch_geo/matches_A.json","w"))
print("tiles matched:",len(recs))
from collections import defaultdict
by=defaultdict(list)
for r in recs: by[r["card"]].append(r)
for s in slugs:
    rs=[r for r in by[s] if r["inl"]>=6 and r["inl"]>=r["inl2"]*2]
    if not rs: print(s,"no reliable"); continue
    sc=np.array([r["scale"] for r in rs]); lit=[r["scale"] for r in rs if r["sat"]>=40]; gre=[r["scale"] for r in rs if r["sat"]<40]
    print(f"{s:14s} n={len(rs):3d} scale med={np.median(sc):.3f} p10={np.percentile(sc,10):.3f} p90={np.percentile(sc,90):.3f} "
          f"LIT med={np.median(lit) if lit else 0:.3f}(n{len(lit)}) GREY med={np.median(gre) if gre else 0:.3f}(n{len(gre)})")
