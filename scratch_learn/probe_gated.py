"""Gated separability: exclude tiles that are not a rendered card (blank / lobby / overlay)."""
import glob, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, ".")
import cv2
from autoplay.senses import Senses

SLOTS=[256,396,540,676]; Y,W,H=1190,68,78; FR="/tmp/cra-daily/runs/frames"
def tile(img,cx): return img[Y-H//2:Y+H//2, cx-W//2:cx+W//2]
def f_edge(t):
    g=cv2.cvtColor(t,cv2.COLOR_RGB2GRAY); g=cv2.resize(g,(64,64),interpolation=cv2.INTER_AREA)
    g=cv2.GaussianBlur(g,(3,3),0)
    gx=cv2.Sobel(g,cv2.CV_32F,1,0,ksize=3); gy=cv2.Sobel(g,cv2.CV_32F,0,1,ksize=3)
    m=cv2.magnitude(gx,gy); m=(m-m.mean())/(m.std()+1e-6); return m.ravel()/np.linalg.norm(m.ravel())
def ok(t):
    g=cv2.cvtColor(t,cv2.COLOR_RGB2GRAY)
    if g.std()<18: return False                 # flat region = empty slot / black bar
    s=cv2.cvtColor(t,cv2.COLOR_RGB2HSV)[:,:,1].mean()
    return 8 < s < 215                          # 238-239 = lobby/banner; <8 = greyed-out-to-grey
def sat(t): return float(cv2.cvtColor(t,cv2.COLOR_RGB2HSV)[:,:,1].mean())

S=Senses(); recs=[]
for d in sorted(glob.glob(os.path.join(FR,"*"))):
    for p in sorted(glob.glob(os.path.join(d,"*.jpg"))):
        img=np.asarray(Image.open(p).convert("RGB"))
        if img.shape[:2]!=(1340,800): continue
        el=S.read(img).get("elixir"); tiles=[tile(img,cx) for cx in SLOTS]
        recs.append((d,p,el,tiles,[f_edge(t) for t in tiles],[ok(t) for t in tiles],[sat(t) for t in tiles]))
def auc(pos,neg):
    import scipy.stats as st
    a=np.concatenate([pos,neg]); r=st.rankdata(a)
    return (r[:len(pos)].sum()-len(pos)*(len(pos)+1)/2)/(len(pos)*len(neg))

for maxd in (0.2, 0.05):
    pos,neg=[],[]
    for i in range(1,len(recs)):
        if recs[i][0]!=recs[i-1][0]: continue
        e0,e1=recs[i-1][2],recs[i][2]
        if e0 is None or e1 is None or abs(e1-e0)>maxd: continue
        for s in range(4):
            if recs[i][5][s] and recs[i-1][5][s]:
                pos.append(float(recs[i-1][4][s]@recs[i][4][s]))
        for s in range(4):
            for t in range(s+1,4):
                if recs[i][5][s] and recs[i][5][t]: neg.append(float(recs[i][4][s]@recs[i][4][t]))
    print(f"gated flat |de|<{maxd}: pos n={len(pos)} mean {np.mean(pos):.3f} p01 {np.percentile(pos,1):.2f} "
          f"| neg n={len(neg)} mean {np.mean(neg):.3f} p99 {np.percentile(neg,99):.2f} | AUC {auc(pos,neg):.4f}")
    # per-slot
    for s in range(4):
        P=[];N=[]
        for i in range(1,len(recs)):
            if recs[i][0]!=recs[i-1][0]: continue
            e0,e1=recs[i-1][2],recs[i][2]
            if e0 is None or e1 is None or abs(e1-e0)>maxd: continue
            if recs[i][5][s] and recs[i-1][5][s]: P.append(float(recs[i-1][4][s]@recs[i][4][s]))
            for t in range(4):
                if t!=s and recs[i][5][s] and recs[i][5][t]: N.append(float(recs[i][4][s]@recs[i][4][t]))
        print(f"   slot {s}: same n={len(P)} mean {np.mean(P):.3f}  diff n={len(N)} mean {np.mean(N):.3f}  AUC {auc(P,N):.4f}")
    # valid fraction
    v=sum(1 for r in recs for x in r[5] if x)/ (len(recs)*4)
    print(f"   valid tiles {100*v:.1f}%")
