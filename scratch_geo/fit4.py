
import numpy as np, cv2, glob, os, json, itertools
from PIL import Image
SL=["goblins","archers","minions","spear-goblins","fireball","giant","mini-pekka","musketeer"]
A={s:np.asarray(Image.open(f"data/card_assets_150/{s}.png").convert("RGB")) for s in SL}
def grey(a):
    g=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY); return g
AG={s:grey(A[s]) for s in SL}
W,H=70,86
def best_fit(asset_g, tile_g, sxs, sys):
    best=(-2,None)
    for sx in sxs:
        for sy in sys:
            nw,nh=int(round(150/sx)),int(round(180/sy))
            if nw<W or nh<H: continue
            a=cv2.resize(asset_g,(nw,nh),interpolation=cv2.INTER_AREA)
            r=cv2.matchTemplate(a,tile_g,cv2.TM_CCOEFF_NORMED)
            i=np.unravel_index(np.argmax(r),r.shape)
            v=float(r[i])
            if v>best[0]: best=(v,(sx,sy,i[1],i[0],nw,nh))
    return best
sxs=np.arange(1.55,2.75,0.1); sys=np.arange(1.55,2.75,0.1)
frames=sorted(glob.glob("scratch_geo/fr_*_web.mp4_*.png"))[:20]
res=[]
for f in frames:
    a=np.asarray(Image.open(f).convert("RGB"))
    if a.shape[:2]!=(704,420): continue
    for i in range(4):
        t=a[583:669,100+i*70:170+i*70]
        tg=grey(t); sat=float(cv2.cvtColor(t,cv2.COLOR_RGB2HSV)[:,:,1].mean())
        cands=[]
        for s in SL:
            v,p=best_fit(AG[s],tg,sxs,sys)
            cands.append((v,s,p))
        cands.sort(reverse=True)
        res.append(dict(f=os.path.basename(f),i=i,sat=round(sat,1),best=cands[0][1],v=round(cands[0][0],3),
                        p=[round(x,2) if isinstance(x,float) else int(x) for x in cands[0][2]],
                        second=cands[1][1],v2=round(cands[1][0],3)))
json.dump(res,open("scratch_geo/fit4.json","w"))
vs=np.array([r["v"] for r in res]); m=np.array([r["v"]-r["v2"] for r in res])
print(f"n={len(res)} best mean {vs.mean():.3f} p10 {np.percentile(vs,10):.3f} margin mean {m.mean():.3f} frac<0.02 {(m<0.02).mean():.2f}")
from collections import Counter,defaultdict
print(Counter(r["best"] for r in res))
by=defaultdict(list)
for r in res: by[r["best"]].append(r)
for s in SL:
    rs=[r for r in by[s] if r["v"]>0.5 and r["v"]>r["v2"]*1.15]
    if not rs: print(f"{s:14s} 0"); continue
    sx=np.array([r["p"][0] for r in rs]); sy=np.array([r["p"][1] for r in rs])
    print(f"{s:14s} n={len(rs):2d} sx med {np.median(sx):.2f} MAD {np.median(abs(sx-np.median(sx))):.2f} | sy med {np.median(sy):.2f} MAD {np.median(abs(sy-np.median(sy))):.2f} | v {np.median([r['v'] for r in rs]):.2f}")
