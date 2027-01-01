import sys, math, subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageChops
src = Image.open(sys.argv[1]).convert("RGB")
out = sys.argv[2]
W, H = src.size
bg = src.getpixel((8, 8))
print("size", src.size, "bg", bg, "corners", [src.getpixel(p) for p in [(W-8,8),(8,H-8),(W-8,H-8),(W//2,8)]])

def feather(size, box_inset, blur):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rectangle((box_inset, box_inset, size[0]-box_inset, size[1]-box_inset), fill=255)
    return m.filter(ImageFilter.GaussianBlur(blur))

# layers
EB = (560, 140, 1360, 740)      # emblem box
TB = (520, 740, 1400, 920)      # text box
emblem = src.crop(EB); text = src.crop(TB)
emask = Image.new("L", emblem.size, 0)
ImageDraw.Draw(emask).ellipse((20, -80, emblem.size[0]-20, emblem.size[1]+80), fill=255)
emask = ImageChops.multiply(emask.filter(ImageFilter.GaussianBlur(30)), feather(emblem.size, 30, 20))
tmask = feather(text.size, 30, 18)
# sphere glow layer for the pulse
SC = (960 - EB[0], 430 - EB[1])
glow = Image.new("L", emblem.size, 0)
ImageDraw.Draw(glow).ellipse((SC[0]-130, SC[1]-130, SC[0]+130, SC[1]+130), fill=255)
glow = glow.filter(ImageFilter.GaussianBlur(60))

def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3

def frame(t, total):
    f = Image.new("RGB", (W, H), bg)
    a = ease(t / 1.3)                       # emblem in
    if a > 0:
        ang = (1 - a) * 70
        sc = 0.86 + 0.14 * a
        e = emblem.rotate(ang, resample=Image.BICUBIC, center=SC, fillcolor=bg)
        m = emask.rotate(ang, resample=Image.BICUBIC, center=SC)
        if sc != 1:
            ns = (int(e.size[0]*sc), int(e.size[1]*sc))
            e = e.resize(ns, Image.BICUBIC); m = m.resize(ns, Image.BICUBIC)
        m = m.point(lambda v: int(v * a))
        cx, cy = EB[0] + SC[0], EB[1] + SC[1]
        f.paste(e, (int(cx - SC[0]*sc), int(cy - SC[1]*sc)), m)
        # pulse
        p = 0.5 + 0.5 * math.sin((t - 1.3) * 2 * math.pi / 2.2) if t > 1.3 else 0
        if p > 0:
            g = glow.point(lambda v: int(v * 0.16 * p))
            f.paste(Image.new("RGB", emblem.size, (255, 150, 255)), (EB[0], EB[1]), g)
    b = ease((t - 0.9) / 1.0)               # text in
    if b > 0:
        f.paste(text, (TB[0], TB[1] + int((1 - b) * 26)), tmask.point(lambda v: int(v * b)))
    k = min(1.0, (total - t) / 0.35)        # fade to black at the end
    if k < 1: f = Image.eval(f, lambda v: int(v * max(0, k)))
    return f

def encode(path, size, fps, total, make):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-",
           "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest",
           "-c:v", "libvpx", "-b:v", "6M", "-crf", "8", "-pix_fmt", "yuv420p", "-c:a", "libvorbis", path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(total * fps)
    for i in range(n):
        p.stdin.write(make(i / fps, total).tobytes())
    p.stdin.close(); assert p.wait() == 0

if "--stills" in sys.argv:
    for t in (0.3, 0.8, 1.5, 3.0):
        frame(t, 4.0).resize((960, 540)).save(f"{out}/still_{t}.png")
    sys.exit()

encode(f"{out}/startup.webm", (W, H), 60, 4.0, frame)

# suspend: the emblem shrinks and fades, 450x450, 1 second
sq = src.crop((960-330, 465-330, 960+330, 465+330))
def sus(t, total):
    a = 1 - ease(t / 0.85)
    f = Image.new("RGB", (450, 450), (0, 0, 0))
    s = int(450 * (0.7 + 0.3 * a))
    if s > 2 and a > 0:
        e = Image.eval(sq.resize((s, s), Image.BICUBIC), lambda v: int(v * a))
        f.paste(e, ((450 - s)//2, (450 - s)//2))
    return f
encode(f"{out}/suspend.webm", (450, 450), 60, 1.0, sus)

# boot logo for the earliest boot screen: transparent, so it sits on black
logo = src.crop((520, 170, 1400, 920))
px = logo.load(); lw, lh = logo.size
o = Image.new("RGBA", logo.size); op = o.load()
for y in range(lh):
    for x in range(lw):
        r, g, b = (max(0, c - k) for c, k in zip(px[x, y], bg))
        m = max(r, g, b)
        a = min(255, int(m * 255 / (255 - max(bg)) * 1.0))
        if a < 6: op[x, y] = (0, 0, 0, 0)
        else:
            s = 255 / m
            op[x, y] = (min(255, int(r*s)), min(255, int(g*s)), min(255, int(b*s)), a)
h = 170
o.resize((int(lw * h / lh), h), Image.LANCZOS).save(f"{out}/watermark.png")
chk = Image.new("RGBA", o.size, (0, 0, 0, 255)); chk.alpha_composite(o); chk.resize((440, 375)).save(f"{out}/watermark_on_black.png")
