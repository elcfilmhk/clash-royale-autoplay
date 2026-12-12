"""ONNX unit detector (ClashRoyaleBuildABot's `unit.onnx`) as a second opinion for enemy troops.

Why: the HP-bar detector in `senses.py` measured **0-1 enemy units** on frames that clearly contained a
P.E.K.K.A and a Musketeer, so `engine.decide` saw "their units 0" and cycled at the back instead of
defending. This module runs the 416x416 YOLOv8-style detector shipped in ClashRoyaleBuildABot 1.2.0
(MIT, 16 classes) and returns enemy troop positions in screen pixels.

It is deliberately additive: `senses.read` keeps its elixir/hand/bar logic and only *adds* detections
when `CRA_ONNX_UNITS=1`. The model does not know Firecracker (not in its 16 classes), so it is a supplement,
not a replacement.
"""
import os
import glob

import numpy as np

MODEL_CANDIDATES = [
    # Restored 2026-12-13: the bab-venv that used to hold these was deleted, so unit.onnx/side.onnx were gone and
    # enemy detection silently returned nothing (the "threats=0 in every frame" mystery). They now live in a stable
    # directory outside any venv, and are backed up to ~/.hermes/cra/model-backups.
    os.path.expanduser("~/.hermes/cra/models/unit.onnx"),
    os.path.expanduser("~/.hermes/cache/scratch/bab-venv/lib/python3.13/site-packages/"
                       "clashroyalebuildabot/data/unit.onnx"),
]
MODEL_PATH = os.environ.get("CRA_UNIT_MODEL") or next(
    (p for p in MODEL_CANDIDATES if os.path.exists(p)), None)

SCREEN_W, SCREEN_H = 800, 1340
RIVER_Y = 700
BACK_ROW_Y = 330        # below the opponent's tower row; above this the towers read as units            # engine.py: river ~700, towers ~838 -- above this line is their half
CONF = float(os.environ.get("CRA_UNIT_CONF", "0.35"))
NMS_IOU = 0.45

_session = None
_names = None


def _load():
    global _session, _names
    if _session is not None:
        return _session
    import ast
    import onnxruntime as ort
    _session = ort.InferenceSession(MODEL_PATH, providers=["CPUExecutionProvider"])
    meta = _session.get_modelmeta().custom_metadata_map
    _names = ast.literal_eval(meta["names"]) if "names" in meta else {}
    return _session


def detect(img, conf=CONF):
    """img: HxWx3 uint8 screen frame. Returns [(class_name, confidence, x, y, box_w, box_h)]."""
    if MODEL_PATH is None or not os.path.exists(MODEL_PATH):
        return []
    s = _load()
    from PIL import Image
    pil = Image.fromarray(img).convert("RGB").resize((416, 416))
    x = np.asarray(pil, dtype=np.float32).transpose(2, 0, 1)[None] / 255.0
    out = s.run(None, {"images": x})[0][0]              # (4 + n_classes, anchors)
    boxes = out[:4].T
    scores = out[4:].T
    cls = scores.argmax(1)
    sc = scores.max(1)
    keep = sc > conf
    if not keep.any():
        return []
    boxes, cls, sc = boxes[keep], cls[keep], sc[keep]
    cx, cy, w, h = boxes[:, 0], boxes[:, 1], boxes[:, 2], boxes[:, 3]
    x1, y1, x2, y2 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    order = sc.argsort()[::-1]
    kept = []
    while order.size:
        i = order[0]
        kept.append(i)
        xx1 = np.maximum(x1[i], x1[order[1:]])
        yy1 = np.maximum(y1[i], y1[order[1:]])
        xx2 = np.minimum(x2[i], x2[order[1:]])
        yy2 = np.minimum(y2[i], y2[order[1:]])
        inter = np.clip(xx2 - xx1, 0, None) * np.clip(yy2 - yy1, 0, None)
        a1 = (x2[i] - x1[i]) * (y2[i] - y1[i])
        a2 = (x2[order[1:]] - x1[order[1:]]) * (y2[order[1:]] - y1[order[1:]])
        order = order[1:][inter / (a1 + a2 - inter + 1e-9) < NMS_IOU]
    res = []
    sx, sy = SCREEN_W / 416.0, SCREEN_H / 416.0
    for i in kept:
        name = _names.get(int(cls[i]), str(int(cls[i])))
        px, py = float(cx[i] * sx), float(cy[i] * sy)
        pw, ph = float(w[i] * sx), float(h[i] * sy)
        # drop HUD: the arena is the middle band; card bar, elixir bar and top chrome are not units
        if py < 210 or py > 1150 or px < 40 or px > 760:
            continue
        res.append((name, float(sc[i]), px, py, pw, ph))
    return res


_side_session = None


def _side(img, px, py, pw, ph):
    """side.onnx (16x16 crop -> [ours, enemy]). Units in either half need this: position alone cannot
    tell a Goblin that crossed the river from our own Knight."""
    global _side_session
    if MODEL_PATH is None:
        return None, 0.0
    if _side_session is None:
        import onnxruntime as ort
        path = os.path.join(os.path.dirname(MODEL_PATH), "side.onnx")
        if not os.path.exists(path):
            return None, 0.0
        _side_session = ort.InferenceSession(path, providers=["CPUExecutionProvider"])
    x0 = max(0, int(px - pw / 2)); y0 = max(0, int(py - ph / 2))
    x1 = min(img.shape[1], int(px + pw / 2)); y1 = min(img.shape[0], int(py + ph / 2))
    crop = img[y0:y1, x0:x1]
    if crop.size == 0:
        return None, 0.0
    from PIL import Image
    c = np.asarray(Image.fromarray(crop).resize((16, 16)), np.float32)[None] / 255.0
    o = _side_session.run(None, {"input.1": c})[0][0]
    return ("enemy", float(o[1])) if o[1] > o[0] else ("ours", float(o[0]))


def troops(img, min_y=BACK_ROW_Y, max_y=1150, conf=CONF):
    """Every detected troop with its side, in screen pixels.

    `min_y` drops the opponent's back row, where their king/princess towers are reliably misread as a
    Knight or a Giant at y~265 (measured on 35 recorded frames): keeping those would make the bot think a
    Giant is always on the field.
    """
    out = []
    for name, score, x, y, w, h in detect(img, conf):
        if not (min_y <= y <= max_y):
            continue
        side, side_conf = _side(img, x, y, w, h)
        if side is None:
            continue
        out.append(dict(name=name, conf=round(score, 2), side=side, side_conf=round(side_conf, 2),
                        x=int(x), y=int(y), w=int(max(12, w * 0.55)), h=int(h), source="onnx"))
    return out


def enemy_units(img, river_y=RIVER_Y):
    """Enemy troops anywhere in the arena (the ones deeper than the river are the threats)."""
    return [u for u in troops(img) if u["side"] == "enemy"]


if __name__ == "__main__":                    # quick check against recorded frames
    import sys
    from PIL import Image
    pattern = sys.argv[1] if len(sys.argv) > 1 else "/tmp/crframes/f*.jpg"
    print("model:", MODEL_PATH)
    for f in sorted(glob.glob(pattern))[:12]:
        img = np.array(Image.open(f).convert("RGB"))
        det = detect(img)
        print(f.split("/")[-1], f"n={len(det)}", [(d[0], d[1], int(d[2]), int(d[3])) for d in det][:8])
