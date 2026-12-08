#!/opt/anaconda3/bin/python3
"""Read a Clash Royale collection screenshot with the local qwen36 MLX vision model.

Why this exists: Apple Vision OCR reads the level badges and copy counters exactly but cannot name the cards
(the grid is artwork, no text). Ollama's qwen3-vl invents card names. The MLX qwen36 server gets the names
right in a few seconds but drops digits, so the two are used together: names from the VLM, numbers from OCR.

    ./tools/vlm_collection.py IMAGE [IMAGE ...]
"""
import base64
import json
import subprocess
import sys

ENDPOINT = "http://127.0.0.1:9000/v1/chat/completions"
MODEL = "qwen36-uncensored-mlx"
OCR = "/Users/jerryho/zh-dictation-app/spikes/scope_ocr/vision_ocr"

PROMPT = ("This is a Clash Royale collection grid. List the card tiles in reading order (left to right, top to "
          "bottom). For each: the card's Chinese name, then its level, then its copy counter. One card per line, "
          "format: name | level | copies. No preamble.")


def vlm(path):
    img = base64.b64encode(open(path, "rb").read()).decode()
    payload = {"model": MODEL, "messages": [{"role": "user", "content": [
        {"type": "text", "text": PROMPT},
        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img}"}}]}],
        "max_tokens": 600, "temperature": 0.05}
    req = __import__("urllib.request").request.Request(
        ENDPOINT, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with __import__("urllib.request").request.urlopen(req, timeout=300) as r:
        d = json.load(r)
    return d["choices"][0]["message"]["content"].strip()


def ocr_counts(path):
    """Level badges and copy counters, in screen order — the numbers the VLM tends to drop."""
    try:
        out = subprocess.run([OCR, path], capture_output=True, text=True, timeout=30).stdout
        d = json.loads(out)
    except Exception:
        return []
    rows = []
    for l in d.get("lines", []):
        if l.get("conf", 0) < 0.4:
            continue
        t = l["text"].strip()
        if t.endswith("級") or "/" in t:
            rows.append((round((l["y0"] + l["y1"]) / 2), round((l["x0"] + l["x1"]) / 2), t))
    return sorted(rows)


def main(paths):
    for p in paths:
        print(f"== {p}")
        try:
            print(vlm(p))
        except Exception as e:
            print(f"  VLM error: {type(e).__name__}: {str(e)[:120]}")
        nums = [t for _, _, t in ocr_counts(p)]
        print(f"  OCR numbers: {' '.join(nums)}")
        print()


if __name__ == "__main__":
    main(sys.argv[1:] or ["/tmp/v1.png"])
