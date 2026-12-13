
from PIL import Image
a=Image.open("scratch_geo/fr_011630_1_web.mp4_25.png").convert("RGB")
a.crop((60,540,410,704)).resize((350*3,164*3),Image.LANCZOS).save("scratch_geo/video_hand_3x.png")
