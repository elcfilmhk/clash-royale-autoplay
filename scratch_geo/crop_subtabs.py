from PIL import Image
im = Image.open("/Users/jerryho/.hermes/cache/scratch/cra/shots/d1.png")
im.crop((0, 90, 800, 230)).resize((1600, 280)).save(
    "/Users/jerryho/.hermes/cache/scratch/cra/shots/subtabs.png")
