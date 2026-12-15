from PIL import Image
im = Image.open("/Users/jerryho/.hermes/cache/scratch/cra/shots/sh3.png")
print(im.size)
im.crop((80, 0, 820, 80)).resize((1480, 160)).save(
    "/Users/jerryho/.hermes/cache/scratch/cra/shots/topbar.png")
