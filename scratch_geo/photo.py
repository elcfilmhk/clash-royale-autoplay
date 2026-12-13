
import numpy as np, cv2, glob, os
from PIL import Image
SL=["goblins","archers","minions","spear-goblins","fireball","giant","mini-pekka","musketeer"]
A={s:np.asarray(Image.open(f"data/card_assets_150/{s}.png").convert("RGB")) for s in SL}
W,H=70,86
def warp(a,x0,y0,x1,y1):
    sx,sy=W/(x1-x0),H/(y1-y0)
    M=np.array([[sx,0,-x0*sx],[0,sy,-y0*sy]],np.float32)
    return cv2.warpAffine(a,M,(W,H),flags=cv2.INTER_AREA)
W0=(9,10,139,169)
def ncc(a,b):
    a=a.astype(np.float32); b=b.astype(np.float32); a=a-a.mean(); b=b-b.mean()
    return float((a*b).sum()/(np.linalg.norm(a)*np.linalg.norm(b)+1e-6))
def best(a,b):  # NCC after least-squares gain/offset
    a=a.astype(np.float32).ravel(); b=b.astype(np.float32).ravel()
    Aa=np.c_[a,np.ones_like(a)]
    coef,_,_,_=np.linalg.lstsq(Aa,b,rcond=None)
    pred=Aa@coef
    r=np.sqrt(((b-pred)**2).mean())/ (b.std()+1e-6)
    return ncc(a,b), float(coef[0]), r
tests=[("011630",25,0,"spear-goblins"),("011630",140,0,"goblins"),("011630",25,1,"fireball"),
       ("011630",110,1,"fireball"),("011630",110,2,"musketeer"),("011630",110,3,"giant")]
for v,t,i,card in tests:
    p=f"scratch_geo/fr_{v}_1_web.mp4_{t}.png"
    a=np.asarray(Image.open(p).convert("RGB"))
    tile=a[583:669,100+i*70:170+i*70]
    tg=cv2.cvtColor(tile,cv2.COLOR_RGB2GRAY)
    sat=float(cv2.cvtColor(tile,cv2.COLOR_RGB2HSV)[:,:,1].mean())
    ast=cv2.cvtColor(warp(A[card],*W0),cv2.COLOR_RGB2GRAY)
    n,g,res=best(ast,tg)
    # with blur
    n2,g2,res2=best(ast,tg)
    ab=cv2.GaussianBlur(ast,(3,3),0.8); n3,g3,res3=best(ab,tg)
    print(f"{v}@{t} slot{i} {card:13s} sat={sat:5.1f} ncc={n:.3f} gain={g:.2f} resid_rel={res:.2f} | blur ncc={n3:.3f} resid={res3:.2f}")
