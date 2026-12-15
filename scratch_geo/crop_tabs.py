from PIL import Image
im = Image.open("/Users/jerryho/.hermes/cache/scratch/cra/shots/cd2.png")
im.crop((0, 1230, 800, 1340)).resize((1600, 220)).save(
    "/Users/jerryho/.hermes/cache/scratch/cra/shots/tabs.png")
