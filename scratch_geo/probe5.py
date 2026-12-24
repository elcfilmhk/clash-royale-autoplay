
from PIL import Image
im=Image.open("shots/btl40.jpg").convert("RGB")
im.crop((170,1080,760,1290)).resize((590*3,210*3), Image.LANCZOS).save("scratch_geo/hand_zoom.png")
im.resize((400,670), Image.LANCZOS).save("scratch_geo/full_small.png")
