
import subprocess, numpy as np, cv2
from PIL import Image
V="/Users/jerryho/.hermes/cra/videos/2026-12-13/011630_1_web.mp4"
subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-ss","30","-i",V,"-frames:v","1","scratch_geo/f30.png"],check=True)
a=cv2.cvtColor(np.asarray(Image.open("scratch_geo/f30.png").convert("RGB")),cv2.COLOR_RGB2GRAY).astype(np.float32)
print("video frame", a.shape)
# horizontal edge profile in hand band
band=a[540:700,100:390]
gy=np.abs(cv2.Sobel(band,cv2.CV_32F,0,1,ksize=3)).mean(1)
top=np.argsort(gy)[-8:]
print("y edges:", [(int(t+540), round(float(gy[t]),1)) for t in sorted(top)])
band2=a[580:660,60:400]
gx=np.abs(cv2.Sobel(band2,cv2.CV_32F,1,0,ksize=3)).mean(0)
tp=np.argsort(gx)[-10:]
print("x edges:", [(int(t+60), round(float(gx[t]),1)) for t in sorted(tp)])
