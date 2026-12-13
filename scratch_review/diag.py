import os, glob, sys, json
import numpy as np
os.environ.setdefault("OMP_NUM_THREADS","1")
sys.path.insert(0,"tools"); sys.path.insert(0,".")
from ssl_hand_embed import Encoder, crops, decode_frames, to_tensor
from autoplay import cards, cards_hist
import torch
from PIL import Image
from sklearn.cluster import KMeans
import colorsys

net = Encoder(); net.load_state_dict(torch.load("data/hand_ssl.pt", map_location="cpu")["state"]); net.eval()
deck = Image.open("autoplay/deck1.png").convert("RGB")
tpl = [cards_hist._template_features(n, deck, c, r) for n, _, c, r in cards.DECK]
names = [n for n, _, _, _ in cards.DECK]
allf = sorted(glob.glob(os.path.expanduser("~/.hermes/cra/videos/**/*_web.mp4"), recursive=True))

def clip_frames(clip):
    a=np.load(os.path.join("scratch_review/cache", os.path.basename(clip)+".npy")); return list(a)

def load(clips):
    pix,emb,mat,t64,sat,lum=[],[],[],[],[],[]
    with torch.no_grad():
        for c in clips:
            for f in clip_frames(c):
                for t in crops(f):
                    a=np.asarray(Image.fromarray(t).resize((64,64)),dtype=np.float32)/255.0
                    pix.append(a.ravel()); emb.append(net(to_tensor(t).unsqueeze(0)).numpy().ravel()); t64.append(a)
                    q=cards_hist._art_features(Image.fromarray(t)); mat.append(int(np.argmax([cards_hist._feature_score(q,x) for x in tpl])))
                    mx=a.max(2); mn=a.min(2); s=np.where(mx>0,(mx-mn)/np.maximum(mx,1e-6),0)
                    sat.append(float(s.mean())); lum.append(float(a.mean()))
    return map(np.array,(pix,emb,mat,np.stack(t64),sat,lum))

clips=allf[-8:]
P,E,M,T,SAT,LUM=load(clips)
ke=KMeans(8,n_init=10,random_state=0).fit(E)
L=ke.labels_
print("== cluster composition (n=8) ==")
print(" cl  size  topcard(purity)                         meanSAT meanLUM  greyfrac(SAT<0.12)")
for c in range(8):
    idx=np.where(L==c)[0]; m=M[idx]
    if len(idx)==0: continue
    top=int(np.bincount(m,minlength=len(names)).argmax())
    print(f" {c:2d} {len(idx):5d}  {names[top]:<16}({float((m==top).mean()):.2f})", 
          f"SAT={SAT[idx].mean():.3f} LUM={LUM[idx].mean():.3f} grey={float((SAT[idx]<0.12).mean()):.2f}")

# ---- photometric-only predictors: do they match the embed's flip rate? ----
def counts_of(clips):
    return [len(clip_frames(c)) for c in clips]
def flip(lab,counts):
    i=0;f=0;t=0
    for nf in counts:
        prev=None
        for _ in range(nf):
            cur=lab[i:i+4];i+=4
            if prev is not None: f+=int((cur!=prev).sum());t+=4
            prev=cur
    return f,t,round(100*f/t,1)
counts=counts_of(clips)
# photometric k-means: RGB mean + saturation + luminance histogram-ish
F=np.stack([LUM, SAT, T[...,0].mean(1).mean(1), T[...,1].mean(1).mean(1), T[...,2].mean(1).mean(1)],1)
Fz=(F-F.mean(0))/(F.std(0)+1e-9)
for k in (8,):
    kf=KMeans(k,n_init=10,random_state=0).fit(Fz)
    print(f"photometric k={k} flip:", flip(kf.labels_,counts), "sizes", np.bincount(kf.labels_,minlength=k).tolist())
# single-feature: luminance quintile
for nb in (5,8):
    q=np.floor((LUM-LUM.min())/(LUM.max()-LUM.min()+1e-9)*nb).clip(0,nb-1).astype(int)
    print(f"luminance {nb}-bin flip:", flip(q,counts))
print("embed flip:", flip(L,counts))
print("matcher flip:", flip(M,counts))

# ---- how much of embed variance is explained by photometric feats? ----
# linear regression E ~ F, R^2 per dim
from numpy.linalg import lstsq
F1=np.c_[np.ones(len(Fz)),Fz]
coef,_,_,_=lstsq(F1,E,rcond=None)
pred=F1@coef
ss_res=((E-pred)**2).sum(0); ss_tot=((E-E.mean(0))**2).sum(0)
print("embed R^2 from photometric feats (median/mean/min):", round(float(np.median(1-ss_res/ss_tot)),3), round(float((1-ss_res/ss_tot).mean()),3), round(float((1-ss_res/ss_tot).min()),3))

json.dump({"clusters":[{"c":c,"size":int((L==c).sum()),
    "topcard":names[int(np.bincount(M[L==c],minlength=len(names)).argmax())] if (L==c).any() else None,
    "purity":round(float((M[L==c]==np.bincount(M[L==c],minlength=len(names)).argmax()).mean()),3) if (L==c).any() else None,
    "sat":round(float(SAT[L==c].mean()),3),"lum":round(float(LUM[L==c].mean()),3),
    "greyfrac":round(float((SAT[L==c]<0.12).mean()),3)} for c in range(8)],
    "flip": {"embed":flip(L,counts),"matcher":flip(M,counts)},
    "names":names}, open("scratch_review/clusters_n8.json","w"), indent=2)
print("saved")
