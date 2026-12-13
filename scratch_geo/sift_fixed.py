
import numpy as np, cv2, glob, json, subprocess, os
from PIL import Image
SL=["goblins","archers","minions","spear-goblins","fireball","giant","mini-pekka","musketeer"]
UP=4
clahe=cv2.createCLAHE(2.0,(8,8))
def prep(rgb):
    g=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
    g=cv2.resize(g,None,fx=UP,fy=UP,interpolation=cv2.INTER_CUBIC)
    return clahe.apply(g)
sift=cv2.SIFT_create(nfeatures=2000,contrastThreshold=0.004,edgeThreshold=10)
bf=cv2.BFMatcher()
AG={}
for s in SL:
    g=prep(np.asarray(Image.open(f"data/card_assets_150/{s}.png").convert("RGB")))
    AG[s]=sift.detectAndCompute(g,None)
VIDS=sorted(glob.glob(os.path.expanduser("~/.hermes/cra/videos/2026-12-13/*_web.mp4")))
X0,W,Y0,H=100,70,583,86
recs=[]
for v in VIDS[:15]:
    for tsec in (25,60,95,130,165):
        p=f"scratch_geo/fr_{os.path.basename(v)}_{tsec}.png"
        if not os.path.exists(p): continue
        a=np.asarray(Image.open(p).convert("RGB"))
        if a.shape[:2]!=(704,420): continue
        for i in range(4):
            tile=a[Y0:Y0+H,X0+i*70:X0+i*70+W]
            if tile.shape[0]<H or tile.shape[1]<W: continue
            g=prep(tile); kp1,d1=sift.detectAndCompute(g,None)
            if d1 is None or len(kp1)<12: continue
            cands=[]
            for s in SL:
                kp2,d2=AG[s]
                m=bf.knnMatch(d1,d2,k=2)
                good=[a_ for a_,b_ in m if a_.distance<0.75*b_.distance]
                if len(good)<6: continue
                src=np.float32([kp1[g_.queryIdx].pt for g_ in good]); dst=np.float32([kp2[g_.trainIdx].pt for g_ in good])
                M,inl=cv2.estimateAffinePartial2D(src,dst,method=cv2.RANSAC,ransacReprojThreshold=6.0,confidence=0.995,maxIters=8000)
                if M is None: continue
                n=int(inl.sum()); sc=float(np.sqrt(abs(np.linalg.det(M[:2,:2]))))/UP
                cands.append((n,s,sc,M/1.0))
            cands.sort(key=lambda c:-c[0])
            if not cands or cands[0][0]<6: continue
            n,s,sc,M=cands[0]
            sec=cands[1][0] if len(cands)>1 else 0
            # tile corners (native px) -> asset native px
            corners=np.float32([[0,0],[W,0],[W,H],[0,H]]).reshape(-1,1,2)
            Mn=M.copy(); Mn[:,:2]/=UP; Mn[:,2]/=UP   # now native->native
            ac=cv2.transform(corners,Mn).reshape(-1,2)
            recs.append(dict(v=os.path.basename(v),t=tsec,i=i,card=s,inl=n,inl2=sec,
                s=round(sc,3), box=np.round(ac,1).tolist()))
print("records",len(recs))
json.dump(recs,open("scratch_geo/sift_fixed.json","w"))
from collections import defaultdict
by=defaultdict(list)
for r in recs: by[r["card"]].append(r)
print(f"{'card':14s} {'n':>3s} {'s med':>6s} {'s MAD':>6s}  box(x0,y0,x1,y1) median")
for s in SL:
    rs=[r for r in by[s] if r["inl"]>=8 and r["inl"]>=1.8*r["inl2"]]
    if not rs: print(f"{s:14s} n=0"); continue
    sc=np.array([r["s"] for r in rs]); b=np.array([r["box"] for r in rs])
    mad=np.median(np.abs(sc-np.median(sc)))
    print(f"{s:14s} {len(rs):3d} {np.median(sc):6.3f} {mad:6.3f}  "+np.array2string(np.median(b,0),precision=1))
