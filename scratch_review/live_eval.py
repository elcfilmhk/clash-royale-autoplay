import os, glob, sys, json
import numpy as np
os.environ.setdefault("OMP_NUM_THREADS","1")
sys.path.insert(0,"tools"); sys.path.insert(0,".")
from ssl_hand_embed import Encoder, to_tensor
from autoplay.cards_hist import build_art, score_matrix_art, assign, slot_margins
import torch
from PIL import Image
from sklearn.cluster import KMeans
from sklearn.metrics import normalized_mutual_info_score
net=Encoder(); net.load_state_dict(torch.load("data/hand_ssl.pt",map_location="cpu")["state"]); net.eval()
tpl=build_art("autoplay/deck1.png"); names=[t[0] for t in tpl]
LX=[256,396,540,676]; LY=1190; LHW=70; LHH=78
dirs=sorted(glob.glob("/tmp/cra-daily/runs/frames/*/"))

E=[];M=[];CO=[];FID=[];SID=[]
for di,d in enumerate(dirs):
    jpgs=sorted(glob.glob(os.path.join(d,"*.jpg")))
    for fi,p in enumerate(jpgs):
        pil=Image.open(p).convert("RGB")
        S=score_matrix_art(pil,tpl,LX,LY,68,78); idx,tot,sec=assign(S); mg=slot_margins(S,idx); gap=sum(max(0.0,m) for m in mg)
        for s,cx in enumerate(LX):
            t=np.asarray(pil.crop((cx-LHW,LY-LHH,cx+LHW,LY+LHH)))
            with torch.no_grad(): E.append(net(to_tensor(t).unsqueeze(0)).numpy().ravel())
            M.append(idx[s]); CO.append(gap>=0.15); FID.append((di,fi)); SID.append(s)
E=np.array(E);M=np.array(M);CO=np.array(CO)
# flip per dir
def flip():
    f=t=0
    for di in range(len(dirs)):
        prev=None
        for fi in sorted(set(x[1] for x in FID if x[0]==di)):
            cur=M[[i for i,(a,b) in enumerate(FID) if a==di and b==fi]]
            curL=Le[[i for i,(a,b) in enumerate(FID) if a==di and b==fi]]
            if prev is not None:
                f+=int((curL!=prev).sum()); t+=4
            prev=curL
    return f,t
ke=KMeans(8,n_init=10,random_state=0).fit(E); Le=ke.labels_
def flipL(lab):
    f=t=0
    for di in range(len(dirs)):
        prev=None
        for fi in sorted(set(x[1] for x in FID if x[0]==di)):
            idxs=[i for i,(a,b) in enumerate(FID) if a==di and b==fi]
            cur=lab[idxs]
            if prev is not None: f+=int((cur!=prev).sum()); t+=4
            prev=cur
    return f,t,round(100*f/t,1) if t else None
print("LIVE internal: embed flip",flipL(Le)," shipping-matcher flip",flipL(M))
print("LIVE embed cluster sizes",np.bincount(Le,minlength=8).tolist())
print("LIVE NMI(embed,live matcher)=",round(float(normalized_mutual_info_score(M,Le)),3))
# within-frame duplicate rate live
dup=sum(1 for j in range(0,len(M),4) if j+4<=len(M) and len(set(M[j:j+4].tolist()))<4)
print("LIVE shipping-matcher dup frames %d/%d"%(dup,len(M)//4))
# AUC live same/diff by matcher
def cos(a,b): return float(a@b/(np.linalg.norm(a)*np.linalg.norm(b)+1e-9))
same=[];diff=[]
nf=len(M)//4
for fi in range(nf-1):
    if FID[fi*4][0]!=FID[(fi+1)*4][0] or FID[fi*4][1]+1!=FID[(fi+1)*4][1]: continue
    if not(CO[fi*4:fi*4+4].all() and CO[(fi+1)*4:(fi+1)*4+4].all()): continue
    for s in range(4):
        if M[fi*4+s]==M[(fi+1)*4+s]: same.append(cos(E[fi*4+s],E[(fi+1)*4+s]))
    for a in range(4):
        for b in range(a+1,4):
            if M[fi*4+a]!=M[fi*4+b]: diff.append(cos(E[fi*4+a],E[fi*4+b]))
def auc(p,n):
    if not len(p) or not len(n): return None
    allv=np.concatenate([p,n]);r=allv.argsort().argsort()+1;rp=r[:len(p)].sum()
    return round(float((rp-len(p)*(len(p)+1)/2)/(len(p)*len(n))),3)
print("LIVE embed AUC same-vs-diff=%.3f same_mean=%.3f diff_mean=%.3f (n=%d/%d)"%(
    auc(np.array(same),np.array(diff)),np.mean(same),np.mean(diff),len(same),len(diff)))
json.dump({"live_flip_embed":flipL(Le),"live_flip_matcher":flipL(M),"live_sizes":np.bincount(Le,minlength=8).tolist(),
 "live_nmi":round(float(normalized_mutual_info_score(M,Le)),3),"live_auc":auc(np.array(same),np.array(diff)),
 "live_same_mean":round(float(np.mean(same)),3),"live_diff_mean":round(float(np.mean(diff)),3)},open("scratch_review/live_eval.json","w"),indent=2)
