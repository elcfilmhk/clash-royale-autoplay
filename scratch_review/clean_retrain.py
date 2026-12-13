import os, glob, sys, json
import numpy as np
os.environ.setdefault("OMP_NUM_THREADS","1")
sys.path.insert(0,"tools"); sys.path.insert(0,".")
import torch, torch.nn.functional as F
from ssl_hand_embed import Encoder, crops, decode_frames, to_tensor, SIZE
from autoplay.cards_hist import build_art, score_matrix_art, assign, slot_margins
from PIL import Image
from sklearn.cluster import KMeans
np.random.seed(0); torch.manual_seed(0)
allf=sorted(glob.glob(os.path.expanduser("~/.hermes/cra/videos/**/*_web.mp4"),recursive=True))
CACHE="scratch_review/cache"
def cf(c):
    k=os.path.join(CACHE,os.path.basename(c)+".npy")
    if os.path.exists(k): return list(np.load(k))
    fr=decode_frames(c,1.0); np.save(k,np.stack(fr)); return fr
train=allf[-20:-4]; ev=allf[-4:]
print(f"train {len(train)} clips, eval {len(ev)} clips, disjoint={set(train).isdisjoint(set(ev))}")
pairs=[]
for c in train:
    fr=cf(c)
    for f1,f2 in zip(fr,fr[1:]): pairs.append((crops(f1),crops(f2)))
print("pairs",len(pairs))
dev="cpu"; net=Encoder().to(dev); opt=torch.optim.Adam(net.parameters(),lr=2e-3)
B=32; tgt=torch.tensor([4,5,6,7,0,1,2,3])
for ep in range(8):
    idx=np.random.permutation(len(pairs)); tot=st=0
    for s in range(0,len(idx)-B,B):
        batch=[pairs[i] for i in idx[s:s+B]]; tiles=[]
        for a4,b4 in batch:
            tiles.extend(to_tensor(t,augment=True) for t in a4); tiles.extend(to_tensor(t,augment=True) for t in b4)
        z=net(torch.stack(tiles)).view(B,8,-1)
        sim=torch.einsum("bid,bjd->bij",z,z)/0.1
        loss=F.cross_entropy(sim.reshape(B*8,8),tgt.repeat(B))
        opt.zero_grad();loss.backward();opt.step();tot+=float(loss);st+=1
    print(f"  ep{ep+1} {tot/st:.3f}")
torch.save({"state":net.state_dict()}, "scratch_review/hand_ssl_clean.pt")

# eval on truly held-out clips
net.eval(); E=[]; M=[]
tpl=build_art("autoplay/deck1.png"); VX=[138,210,283,355]; VY=625; VHW=34; VHH=40
counts=[]
for c in ev:
    fr=cf(c); counts.append(len(fr))
    for f in fr:
        pil=Image.fromarray(f); S=score_matrix_art(pil,tpl,VX,VY,VHW,VHH); idx,tot,sec=assign(S)
        for s,t in enumerate(crops(f)):
            with torch.no_grad(): E.append(net(to_tensor(t).unsqueeze(0)).numpy().ravel())
            M.append(idx[s])
E=np.array(E);M=np.array(M)
ke=KMeans(8,n_init=10,random_state=0).fit(E); Le=ke.labels_
def flip(lab):
    i=f=t=0
    for nf in counts:
        prev=None
        for _ in range(nf):
            cur=lab[i:i+4];i+=4
            if prev is not None: f+=int((cur!=prev).sum());t+=4
            prev=cur
    return f,t,round(100*f/t,1)
# label a constant-prediction baseline
print("CLEAN holdout: embed flip",flip(Le),"shipping-matcher flip",flip(M),"sizes",np.bincount(Le,minlength=8).tolist())
json.dump({"train":len(train),"eval":len(ev),"embed_flip":flip(Le),"matcher_flip":flip(M),
 "sizes":np.bincount(Le,minlength=8).tolist()},open("scratch_review/clean.json","w"),indent=2)
