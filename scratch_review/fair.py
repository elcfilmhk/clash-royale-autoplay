import os, glob, sys, json
import numpy as np
os.environ.setdefault("OMP_NUM_THREADS","1")
sys.path.insert(0,"tools"); sys.path.insert(0,".")
from ssl_hand_embed import Encoder, crops, to_tensor
from autoplay.cards_hist import build_art, score_matrix_art, assign, slot_margins
from autoplay import cards
import torch
from PIL import Image
from sklearn.cluster import KMeans

net=Encoder(); net.load_state_dict(torch.load("data/hand_ssl.pt",map_location="cpu")["state"]); net.eval()
deck=Image.open("autoplay/deck1.png").convert("RGB")
tpl=build_art(deck if False else "autoplay/deck1.png") if hasattr(__import__("autoplay.cards_hist",fromlist=["build_art"]),"build_art") else None
try:
    from autoplay.cards_hist import build_art as _ba
    tpl=_ba("autoplay/deck1.png")
except Exception as e:
    print("build_art fallback", e)
    from autoplay import cards_hist as ch
    tpl=[ch._template_features(n,deck,c,r) for n,_,c,r in cards.DECK]
names=[t[0] if isinstance(t[0],str) else t[0] for t in tpl]
allf=sorted(glob.glob(os.path.expanduser("~/.hermes/cra/videos/**/*_web.mp4"),recursive=True))

def cf(c): return list(np.load(os.path.join("scratch_review/cache",os.path.basename(c)+".npy")))

CENTRES=[138,210,283,355]; CY=625; HW=34; HH=40
def flip(lab,counts):
    i=0;f=0;t=0
    for nf in counts:
        prev=None
        for _ in range(nf):
            cur=lab[i:i+4];i+=4
            if prev is not None: f+=int((cur!=prev).sum());t+=4
            prev=cur
    return f,t,round(100*f/t,1)

clips=allf[-8:]; counts=[len(cf(c)) for c in clips]
# shipping matcher: injective assign on the shipping crop geometry (video-scaled)
lab_assign=[]; lab_argmax=[]; gaps=[]
M_assign_idx=[]
for c in clips:
    for f in cf(c):
        pil=Image.fromarray(f)
        S=score_matrix_art(pil,tpl,CENTRES,CY,HW,HH)
        idx,tot,sec=assign(S)
        mg=slot_margins(S,idx); gaps.append(sum(max(0.0,m) for m in mg))
        M_assign_idx.append(idx)
        lab_assign.extend(idx)
        lab_argmax.extend([int(S[i].argmax()) for i in range(len(CENTRES))])
M_assign=np.array(lab_assign); M_argmax=np.array(lab_argmax); GAPS=np.array(gaps)

print("SHIPPING matcher (injective assign, 68x80 crops):")
print("  flip", flip(M_assign,counts), " dupframes", int(sum(1 for j in range(0,len(M_assign),4) if len(set(M_assign[j:j+4].tolist()))<4)),"/",len(M_assign)//4)
print("  mean hand_gap", round(float(GAPS.mean()),3), " frac gap<0.15 (ambiguous)", round(float((GAPS<0.15).mean()),3))
print("  argmax(same matrix, per-slot): flip", flip(M_argmax,counts))

# embed on same frames
E=[]; 
with torch.no_grad():
    for c in clips:
        for f in cf(c):
            for t in crops(f):
                E.append(net(to_tensor(t).unsqueeze(0)).numpy().ravel())
E=np.array(E)
ke=KMeans(8,n_init=10,random_state=0).fit(E); Le=ke.labels_
print("EMBED flip", flip(Le,counts))

# stability on confident frames only (bot gates on gap>=0.15)
conf_frames=GAPS>=0.15
# reconstruct per-frame confident mask aligned to slots
flipc_e=0; flipc_m=0; t=0; i=0; fi=0
for c in clips:
    nf=len(cf(c)); prev_e=prev_m=None
    for _ in range(nf):
        cur_e=Le[i:i+4]; cur_m=M_assign[i:i+4]
        if conf_frames[fi] and prev_e is not None:
            flipc_e+=int((cur_e!=prev_e).sum()); flipc_m+=int((cur_m!=prev_m).sum()); t+=4
        prev_e=cur_e; prev_m=cur_m; i+=4; fi+=1
print(f"CONFIDENT frames only (gap>=0.15, {int(conf_frames.sum())}/{len(conf_frames)}): embed flip {100*flipc_e/max(t,1):.1f}%  shipping-matcher flip {100*flipc_m/max(t,1):.1f}%")

json.dump({"shipping_flip":flip(M_assign,counts),"argmax_flip":flip(M_argmax,counts),
 "embed_flip":flip(Le,counts),"mean_gap":round(float(GAPS.mean()),3),
 "amb_frac":round(float((GAPS<0.15).mean()),3),"conf_frames":int(conf_frames.sum()),"total_frames":int(len(conf_frames)),
 "conf_embed":round(100*flipc_e/max(t,1),1),"conf_ship":round(100*flipc_m/max(t,1),1),
 "names":names}, open("scratch_review/fair_n8.json","w"),indent=2)
print("saved")
