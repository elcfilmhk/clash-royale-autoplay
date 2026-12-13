"""Are the two guessers actually independent? Print matcher and CNN opinions side by side for a few tiles."""
import glob
import os

import numpy as np
import torch
from PIL import Image

from autoplay import cards_hist
from train_hand_cnn2 import SIZE, Net

deck_img = Image.open("autoplay/deck1.png").convert("RGB")
tpl = [cards_hist._template_features(n, deck_img, c, r) for n, _, c, r in cards_hist.DECK]
names = [n for n, _, _, _ in cards_hist.DECK]
ck = torch.load("data/hand_cnn2.pt", map_location="cpu")
cl = ck["classes"]
net = Net(len(cl))
net.load_state_dict(ck["state"])
net.eval()

for p in sorted(glob.glob("data/litrec_A/*.png"))[:8]:
    im = Image.open(p).convert("RGB")
    q = cards_hist._art_features(im)
    s = np.array([cards_hist._feature_score(q, t) for t in tpl])
    o = s.argsort()[::-1]
    t = np.asarray(im.resize((SIZE, SIZE)), np.float32) / 255.0
    with torch.no_grad():
        pr = net(torch.from_numpy(t.transpose(2, 0, 1)).unsqueeze(0)).softmax(1)[0].numpy()
    top = sorted(zip(cl, pr), key=lambda z: -z[1])[:3]
    print(os.path.basename(p),
          "| matcher:", [(names[i], round(float(s[i]), 2)) for i in o[:2]],
          "| cnn:", [(a, round(float(b), 2)) for a, b in top])
