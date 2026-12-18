import os, glob, sys, json
import numpy as np
os.environ.setdefault("OMP_NUM_THREADS","1")
sys.path.insert(0,"tools"); sys.path.insert(0,".")
from ssl_hand_embed import Encoder, crops, to_tensor
import torch
from PIL import Image
net=Encoder(); net.load_state_dict(torch.load("data/hand_ssl.pt",map_location="cpu")["state"]); net.eval()
allf=sorted(glob.glob(os.path.expanduser("~/.hermes/cra/videos/**/*_web.mp4"),recursive=True))
def cf(c): return list(np.load(os.path.join("scratch_review/cache",os.path.basename(c)+".npy")))
VX=[138,210,283,355]; VY=625; VHW=34; VHH=40
LX=[256,396,540,676]; LY=1190; LHW=70; LHH=78
def emb(t):
    with torch.no_grad(): return net(to_tensor(t).unsqueeze(0)).numpy().ravel()
def cos(a,b): return float(a@b/(np.linalg.norm(a)*np.linalg.norm(b)+1e-9))

# SAME CONTENT at two scales: take video frame, upscale whole frame to (800,1340) then crop live geometry.
# Content is identical except resampling/JPEG, so any embedding divergence is pure encoder scale sensitivity.
sims=[]; sims_ctrl=[]
for c in allf[-4:]:
    for f in cf(c):
        up=np.asarray(Image.fromarray(f).resize((800,1340),Image.BILINEAR))
        for s,cx in enumerate(VX):
            t_v=f[VY-VHH:VY+VHH, cx-VHW:cx+VHW]
            lx=LX[s]
            t_l=up[LY-LHH:LY+LHH, lx-LHW:lx+LHW]
            sims.append(cos(emb(t_v),emb(t_l)))
        # control: same-scale but different slot (should be low) computed across slots
        ev=[emb(f[VY-VHH:VY+VHH, cx-VHW:cx+VHW]) for cx in VX]
        for a in range(4):
            for b in range(a+1,4): sims_ctrl.append(cos(ev[a],ev[b]))
print("SAME-content video-vs-upscaled-live cos: mean %.3f med %.3f min %.3f (n=%d)"%(
    np.mean(sims),np.median(sims),np.min(sims),len(sims)))
print("control different-slot same-scale cos: mean %.3f med %.3f (n=%d)"%(
    np.mean(sims_ctrl),np.median(sims_ctrl),len(sims_ctrl)))

# blank / near-constant tile fraction (empty slot, result screens)
def blank_frac(clips):
    tot=0;bl=0
    for c in clips:
        for f in cf(c):
            for t in crops(f):
                tot+=1
                if float(np.asarray(Image.fromarray(t).convert("L")).std())<12: bl+=1
    return bl,tot
b,t=blank_frac(allf[-8:])
print("near-constant(blank) tile fraction in video eval: %.1f%% (%d/%d)"%(100*b/t,b,t))
json.dump({"same_content":[round(float(np.mean(sims)),3),round(float(np.median(sims)),3),round(float(np.min(sims)),3)],
 "ctrl":[round(float(np.mean(sims_ctrl)),3),round(float(np.median(sims_ctrl)),3)],
 "blank_frac":round(100*b/t,2)},open("scratch_review/samecontent.json","w"),indent=2)
