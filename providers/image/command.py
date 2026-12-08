from providers.adapter import invoke
from PIL import Image


def plate(c, s, path):
    invoke(c, "image", s, path)
    with Image.open(path) as im:
        im.verify()
