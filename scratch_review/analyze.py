import os, glob, sys
import numpy as np
os.environ.setdefault("OMP_NUM_THREADS","1")
sys.path.insert(0,"tools"); sys.path.insert(0,".")
from ssl_hand_embed import Encoder, crops, decode_frames, to_tensor
from autoplay import cards, cards_hist
import torch
from PIL import Image
from sklearn.cluster import KMeans

FPS=1.0
CACHE="scratch_review/cache"
os.makedirs(CACHE, exist_ok=True)

allf = sorted(glob.glob(os.path.expanduser("~/.hermes/cra/videos/**/*_web.mp4"), recursive=True))

def clip_frames(clip):
    key = os.path.join(CACHE, os.path.basename(clip)+".npy")
    if os.path.exists(key):
        arrs = np.load(key)
        return list(arrs)  # list of HxWx3
    fr = decode_frames(clip, FPS)
    np.save(key, np.stack(fr))
    return fr

net = Encoder()
net.load_state_dict(torch.load("data/hand_ssl.pt", map_location="cpu")["state"])
net.eval()

deck = Image.open("autoplay/deck1.png").convert("RGB")
tpl = [cards_hist._template_features(n, deck, c, r) for n, _, c, r in cards.DECK]
names = [n for n, _, _, _ in cards.DECK]

def load(clip_list):
    pix, emb, mat, tiles64, meta = [], [], [], [], []
    with torch.no_grad():
        for ci, c in enumerate(clip_list):
            for fi, f in enumerate(clip_frames(c)):
                for si, t in enumerate(crops(f)):
                    t64 = np.asarray(Image.fromarray(t).resize((64,64)), dtype=np.float32)/255.0
                    pix.append(t64.ravel())
                    emb.append(net(to_tensor(t).unsqueeze(0)).numpy().ravel())
                    q = cards_hist._art_features(Image.fromarray(t))
                    mat.append(int(np.argmax([cards_hist._feature_score(q,x) for x in tpl])))
                    tiles64.append(t64)
                    meta.append((ci,fi,si))
    return np.stack(pix), np.stack(emb), np.array(mat), np.stack(tiles64), meta

def flip(labels, clip_frames_count):
    # labels ordered clip-major, frame, slot(4)
    i=0; flips=0; trans=0
    for nf in clip_frames_count:
        prev=None
        for _ in range(nf):
            cur=labels[i:i+4]; i+=4
            if prev is not None:
                flips+=int((cur!=prev).sum()); trans+=4
            prev=cur
    return flips, trans

def run(clip_list, tag):
    P,E,M,T,meta = load(clip_list)
    counts=[len(clip_frames(c)) for c in clip_list]
    out={}
    out["n_tiles"]=int(len(P)); out["n_frames"]=int(sum(counts))
    kp=KMeans(8,n_init=10,random_state=0).fit(P)
    ke=KMeans(8,n_init=10,random_state=0).fit(E)
    out["pixel_sizes"]=np.bincount(kp.labels_,minlength=8).tolist()
    out["embed_sizes"]=np.bincount(ke.labels_,minlength=8).tolist()

    # ---- flip rates ----
    for nm,lab in (("pixels",kp.labels_),("embed",ke.labels_),("matcher",M)):
        f,t=flip(lab,counts); out[f"flip_{nm}"]=[f,t,round(100*f/t,1)]

    # (a) constant single cluster
    const=np.zeros(len(P),dtype=int)
    f,t=flip(const,counts); out["flip_const"]=[f,t,round(100*f/t,1)]

    # (b) copy previous frame's cluster  -> predict cur = prev. trivially 0 flips
    #    implemented as: labels are the *previous* frame's true labels, so cur==prev always.
    out["flip_copy_prev"]=[0, sum((n-1)*4 for n in counts), 0.0]

    # (c) per-slot majority cluster (learned on THIS data - optimistic ceiling for a no-temporal model)
    labels=np.array(ke.labels_)
    maj=[]
    for s in range(4):
        vals=labels[s::4]
        maj.append(int(np.bincount(vals,minlength=8).argmax()))
    pred=np.tile(np.array(maj), len(P)//4)
    f,t=flip(pred,counts); out["flip_slot_majority"]=[f,t,round(100*f/t,1),maj]

    # (c2) per-slot majority of MATCHER
    Mmaj=[]
    for s in range(4):
        vals=M[s::4]; Mmaj.append(int(np.bincount(vals,minlength=len(names)).argmax()))
    predM=np.tile(np.array(Mmaj), len(P)//4)
    f,t=flip(predM,counts); out[f"flip_slot_majority_matcher"]=[f,t,round(100*f/t,1)]

    # ---- within-frame duplicate rate: 4 slots should be 4 DIFFERENT cards ----
    def dup_rate(lab):
        d=0;nframe=0
        for j in range(0,len(lab),4):
            if j+4>len(lab): break
            nframe+=1
            row=lab[j:j+4]
            if len(set(row.tolist()))<4: d+=1
        return d,nframe
    out["dup_embed"]=dup_rate(ke.labels_)
    out["dup_matcher"]=dup_rate(M)
    out["dup_pixels"]=dup_rate(kp.labels_)

    # cluster -> dominant matcher card name
    cl2card={}
    for c in range(8):
        m=M[ke.labels_==c]
        if len(m)==0: cl2card[c]=None; continue
        top=int(np.bincount(m,minlength=len(names)).argmax())
        cl2card[c]=(names[top], round(float((m==top).mean()),2), int(len(m)))
    out["cluster_top_card"]=cl2card

    # save montage: for each embed cluster, mean image + 6 samples
    mont=np.zeros((8*70, 7*70, 3),dtype=np.uint8)
    for c in range(8):
        idx=np.where(ke.labels_==c)[0]
        if len(idx)==0: continue
        mean=(T[idx].mean(0)*255).clip(0,255).astype(np.uint8)
        mont[c*70+3:c*70+67, 3:67]=mean
        pick=idx[np.linspace(0,len(idx)-1,6).astype(int)]
        for j,k in enumerate(pick):
            mont[c*70+3:c*70+67, (j+1)*70+3:(j+1)*70+67]=(T[k]*255).clip(0,255).astype(np.uint8)
    Image.fromarray(mont).resize((7*70*2,8*70*2),Image.NEAREST).save(f"scratch_review/montage_{tag}.png")
    print(f"[{tag}]", {k:v for k,v in out.items() if not k.startswith('cluster')})
    print(f"[{tag}] cluster_top_card", cl2card)
    return out, (P,E,M,T,meta,counts)

if __name__=="__main__":
    n=int(sys.argv[1]) if len(sys.argv)>1 else 8
    clips=allf[-n:]
    o,_=run(clips, f"n{n}")
    import json
    json.dump(o, open(f"scratch_review/out_n{n}.json","w"), indent=2)
