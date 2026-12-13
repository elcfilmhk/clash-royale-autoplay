import os, glob, sys, json
import numpy as np
os.environ.setdefault("OMP_NUM_THREADS","1")
sys.path.insert(0,"tools"); sys.path.insert(0,".")
from ssl_hand_embed import Encoder, crops, to_tensor
from autoplay.cards_hist import build_art, score_matrix_art, assign, slot_margins
import torch
from PIL import Image
from sklearn.cluster import KMeans

net=Encoder(); net.load_state_dict(torch.load("data/hand_ssl.pt",map_location="cpu")["state"]); net.eval()
tpl=build_art("autoplay/deck1.png"); names=[t[0] for t in tpl]
allf=sorted(glob.glob(os.path.expanduser("~/.hermes/cra/videos/**/*_web.mp4"),recursive=True))
def cf(c): return list(np.load(os.path.join("scratch_review/cache",os.path.basename(c)+".npy")))

LIVE_DIRS=sorted(glob.glob("/tmp/cra-daily/runs/frames/*/"))
print("live dirs:",[os.path.basename(d) for d in LIVE_DIRS])
LX=[256,396,540,676]; LY=1190; LHW=70; LHH=78
VX=[138,210,283,355]; VY=625; VHW=34; VHH=40

def embed_tile(t):
    with torch.no_grad(): return net(to_tensor(t).unsqueeze(0)).numpy().ravel()

def live_tiles():
    E=[]; M=[]; CONF=[]; T=[]
    for d in LIVE_DIRS:
        jpgs=sorted(glob.glob(os.path.join(d,"*.jpg")))[::2]
        for p in jpgs:
            pil=Image.open(p).convert("RGB")
            S=score_matrix_art(pil,tpl,LX,LY,68,78); idx,tot,sec=assign(S); mg=slot_margins(S,idx); gap=sum(max(0.0,m) for m in mg)
            for s,cx in enumerate(LX):
                box=(cx-LHW,LY-LHH,cx+LHW,LY+LHH)
                t=np.asarray(pil.crop(box))
                if t.shape[0]<10 or t.shape[1]<10: continue
                E.append(embed_tile(t)); T.append(t); M.append(idx[s]); CONF.append(gap>=0.15)
    return np.array(E),np.array(M),np.array(CONF),T

def video_tiles(clips):
    E=[]; M=[]; CONF=[]; T=[]
    for c in clips:
        for f in cf(c):
            pil=Image.fromarray(f)
            S=score_matrix_art(pil,tpl,VX,VY,VHW,VHH); idx,tot,sec=assign(S); mg=slot_margins(S,idx); gap=sum(max(0.0,m) for m in mg)
            for s,t in enumerate(crops(f)):
                E.append(embed_tile(t)); T.append(np.asarray(Image.fromarray(t).resize((140,156)))); M.append(idx[s]); CONF.append(gap>=0.15)
    return np.array(E),np.array(M),np.array(CONF),T

EL,ML,CL,TL=live_tiles()
EV,MV,CV,TV=video_tiles(allf[-8:])
print(f"live {len(EL)} tiles, video {len(EV)} tiles")
if len(EL)==0:
    print("NO LIVE FRAMES"); sys.exit()

# --- (a) distance to video-derived centroids ---
km=KMeans(8,n_init=10,random_state=0).fit(EV); C=km.cluster_centers_
Cn=C/np.linalg.norm(C,axis=1,keepdims=True)
def nearest_cos(F):
    Fn=F/np.linalg.norm(F,axis=1,keepdims=True); return (Fn@Cn.T).max(1)
cv=nearest_cos(EV); cl=nearest_cos(EL)
print("cos to nearest VIDEO centroid: video mean %.3f med %.3f p10 %.3f"%(cv.mean(),np.median(cv),np.percentile(cv,10)))
print("cos to nearest VIDEO centroid: live  mean %.3f med %.3f p10 %.3f"%(cl.mean(),np.median(cl),np.percentile(cl,10)))

# --- (b) cross-scale same-card cosine (matcher name as weak probe, confident only) ---
def cos(a,b): return float(a@b/(np.linalg.norm(a)*np.linalg.norm(b)+1e-9))
EVc=EV[CV]; MVc=MV[CV]; ELc=EL[CL]; MLc=ML[CL]
# sample for cost
rng=np.random.default_rng(0)
same=[];diff=[]
for _ in range(20000):
    i=rng.integers(len(ELc)); j=rng.integers(len(EVc))
    c=cos(ELc[i],EVc[j])
    if MLc[i]==MVc[j]: same.append(c)
    else: diff.append(c)
def auc(pos,neg):
    allv=np.concatenate([pos,neg]); r=allv.argsort().argsort()+1; rp=r[:len(pos)].sum()
    return float((rp-len(pos)*(len(pos)+1)/2)/(len(pos)*len(neg)))
print("cross-scale: same-name cos mean %.3f (n=%d), diff-name mean %.3f (n=%d), AUC %.3f"%(
    np.mean(same),len(same),np.mean(diff),len(diff),auc(np.array(same),np.array(diff))))

# --- (c) retrieval: live -> nearest video tile, name agreement ---
EVn=EVc/np.linalg.norm(EVc,axis=1,keepdims=True)
ELn=ELc/np.linalg.norm(ELc,axis=1,keepdims=True)
sim=ELn@EVn.T; nn=sim.argmax(1)
agree=float((MVc[nn]==MLc).mean())
print("live->video 1-NN matcher-name agreement (confident) = %.1f%%"%(100*agree))

json.dump({"n_live":int(len(EL)),"n_video":int(len(EV)),
 "cos_video":[round(float(cv.mean()),3),round(float(np.median(cv)),3),round(float(np.percentile(cv,10)),3)],
 "cos_live":[round(float(cl.mean()),3),round(float(np.median(cl)),3),round(float(np.percentile(cl,10)),3)],
 "cross_same":round(float(np.mean(same)),3),"cross_diff":round(float(np.mean(diff)),3),
 "cross_auc":round(auc(np.array(same),np.array(diff)),3),"nn_agree":round(100*agree,1),
 "live_names":[names[m] for m in MLc[:0]]},open("scratch_review/domain.json","w"),indent=2)

# montage of live tiles
picks=rng.choice(len(TL),min(16,len(TL)),replace=False)
mont=np.zeros((4*160,4*160,3),np.uint8)
for k,p in enumerate(picks):
    im=np.asarray(Image.fromarray(TL[p]).resize((156,156)))
    r,c=divmod(k,4); mont[r*160:r*160+156,c*160:c*160+156]=im
Image.fromarray(mont).save("scratch_review/live_montage.png")
print("saved")
