import sys
from PIL import Image
src = Image.open(sys.argv[1]).convert("RGB"); root = sys.argv[2]
bg = src.getpixel((8, 8))
def cut(box):
    im = src.crop(box); px = im.load(); w, h = im.size
    o = Image.new("RGBA", im.size); op = o.load()
    for y in range(h):
        for x in range(w):
            r, g, b = (max(0, c - k) for c, k in zip(px[x, y], bg))
            m = max(r, g, b); a = min(255, int(m * 255 / (255 - max(bg))))
            if a >= 6:
                s = 255 / m
                op[x, y] = (min(255, int(r*s)), min(255, int(g*s)), min(255, int(b*s)), a)
    return o
emblem = cut((960-300, 462-300, 960+300, 462+300))
import os
for s in (16, 22, 24, 32, 36, 48, 96, 256):
    d = f"{root}/usr/share/icons/hicolor/{s}x{s}"; os.makedirs(d, exist_ok=True)
    emblem.resize((s, s), Image.LANCZOS).save(f"{d}/bazzite-logo-icon.png")
os.makedirs(f"{root}/usr/share/pixmaps", exist_ok=True)
emblem.resize((252, 252), Image.LANCZOS).save(f"{root}/usr/share/pixmaps/system-logo-white.png")
emblem.resize((256, 256), Image.LANCZOS).save(f"{root}/usr/share/pixmaps/refluxos-logo.png")
os.makedirs(f"{root}/usr/share/ublue-os/bazzite", exist_ok=True)
src.resize((1920, 1081), Image.LANCZOS).convert("RGBA").save(f"{root}/usr/share/ublue-os/bazzite/updatelogo.png")
