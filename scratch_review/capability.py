import os, glob, sys, json
import numpy as np
os.environ.setdefault("OMP_NUM_THREADS","1")
sys.path.insert(0,"tools"); sys.path.insert(0,".")
from ssl_hand_embed import Encoder, crops, to_tensor
from autoplay.cards_hist import build_art, score_matrix_art, assign, slot_margins
import torch
from PIL import Image
from sklearn.cluster import KMeans
from sklearn.metrics import normalized_mutual_info_score

net=Encoder(); net.load_state_dict(torch.load("data/hand_ssl.pt",map_location="cpu")["state"]); net.eval()
tpl=build_art("autoplay/deck1.png"); names=[t[0] for t in tpl]
allf=sorted(glob.glob(os.path.expanduser("~/.hermes/cra/videos/**/*_web.mp4"),recursive=True))
def cf(c): return list(np.load(os.path.join("scratch_review/cache",os.path.basename(c)+".npy")))
CENTRES=[138,210,283,355]; CY=625; HW=34; HH=40
clips=allf[-8:]

E=[]; PIX=[]; M=[]; CONF=[]
with torch.no_grad():
    for c in clips:
        for f in cf(c):
            pil=Image.fromarray(f)
            S=score_matrix_art(pil,tpl,CENTRES,CY,HW,HH)
            idx,tot,sec=assign(S); mg=slot_margins(S,idx); gap=sum(max(0.0,m) for m in mg)
            for s,t in enumerate(crops(f)):
                a=np.asarray(Image.fromarray(t).resize((64,64)),dtype=np.float32)/255.0
                PIX.append(a.ravel()); E.append(net(to_tensor(t).unsqueeze(0)).numpy().ravel())
                M.append(idx[s]); CONF.append(gap>=0.15)
E=np.array(E); PIX=np.array(PIX); M=np.array(M); CONF=np.array(CONF)
# frame index & slot arrays
nframe=len(M)//4
slot=np.tile(np.arange(4),nframe); fidx=np.repeat(np.arange(nframe),4)
# clip boundaries: frame global -> clip id
clipid=np.zeros(nframe,int); k=0
for ci,c in enumerate(clips):
    n=len(cf(c)); clipid[k:k+n]=ci; k+=n
CLIPF=clipid[fidx]

def cos(a,b):
    return float(a@b/(np.linalg.norm(a)*np.linalg.norm(b)+1e-9))

def collect_pairs(F):
    same=[]; diff=[]
    idx_by_frame={}
    for i in range(len(F)): idx_by_frame.setdefault(fidx[i],[]).append(i)
    # same card: same clip, adjacent frame, same slot, both confident & same matcher label
    for f in range(nframe-1):
        if CLIPF[np.repeat(f,1)[0]] is None: pass
        if clipid[f]!=clipid[f+1]: continue
        for s in range(4):
            i=f*4+s; j=(f+1)*4+s
            if CONF[i] and CONF[j] and M[i]==M[j]:
                same.append(cos(F[i],F[j]))
    # diff card: same frame, both confident, different matcher label
    for f in range(nframe):
        if not CONF[f*4:f*4+4].all(): continue
        for a in range(4):
            for b in range(a+1,4):
                if M[f*4+a]!=M[f*4+b]:
                    diff.append(cos(F[f*4+a],F[f*4+b]))
    return np.array(same),np.array(diff)

def auc(pos,neg):
    # P(pos>neg)
    if len(pos)==0 or len(neg)==0: return None
    allv=np.concatenate([pos,neg]); r=allv.argsort().argsort()+1
    rp=r[:len(pos)].sum()
    return float((rp-len(pos)*(len(pos)+1)/2)/(len(pos)*len(neg)))

res={}
for nm,F in (("embed",E),("pixels",PIX)):
    s,d=collect_pairs(F)
    res[nm]={"n_same":int(len(s)),"n_diff":int(len(d)),
             "mean_same":round(float(s.mean()),3) if len(s) else None,
             "mean_diff":round(float(d.mean()),3) if len(d) else None,
             "auc_same_vs_diff":round(auc(s,d),3) if len(s) and len(d) else None}
    print(nm,res[nm])

# cluster purity & NMI vs confident shipping labels
ke=KMeans(8,n_init=10,random_state=0).fit(E); Le=ke.labels_
mask=CONF
nmi=normalized_mutual_info_score(M[mask],Le[mask])
# purity: for each cluster, majority matcher label share among confident tiles
pur=[]
for c in range(8):
    m=M[(Le==c)&mask]
    if len(m)<10: continue
    pur.append((int(len(m)),round(float(np.bincount(m).max()/len(m)),2)))
print("NMI(embed cluster, confident shipping label)=",round(float(nmi),3))
print("cluster(size,purity_confident)=",sorted(pur,reverse=True))
res["nmi_confident"]=round(float(nmi),3); res["cluster_purity_confident"]=sorted(pur,reverse=True)
json.dump(res,open("scratch_review/capability_n8.json","w"),indent=2)
