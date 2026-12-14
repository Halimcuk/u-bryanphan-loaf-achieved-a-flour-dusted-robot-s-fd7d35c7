#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted robot proudly lifts its first sourdough.
Procedural raster drawing, stdlib only (zlib+struct PNG writer)."""
import math, os, struct, zlib

W = H = 1024
buf = bytearray(W * H * 3)

def clamp(v): return 0 if v < 0 else 255 if v > 255 else int(v)

def blend(x, y, col, a=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 1.0:
            buf[i], buf[i+1], buf[i+2] = col[0], col[1], col[2]
        else:
            buf[i]   = clamp(buf[i]   * (1-a) + col[0] * a)
            buf[i+1] = clamp(buf[i+1] * (1-a) + col[1] * a)
            buf[i+2] = clamp(buf[i+2] * (1-a) + col[2] * a)

def shade(col, f):
    return (clamp(col[0]*f), clamp(col[1]*f), clamp(col[2]*f))

def lerp(c1, c2, t):
    return tuple(clamp(c1[k] + (c2[k]-c1[k])*t) for k in range(3))

def vgrad(y0, y1, c1, c2):
    for y in range(max(0,y0), min(H,y1)):
        c = lerp(c1, c2, (y-y0)/max(1,(y1-y0)))
        row = bytes(c) * W
        buf[y*W*3:(y+1)*W*3] = row

def ellipse(cx, cy, rx, ry, col, a=1.0, ang=0.0, light=0.22, flat=False):
    ca, sa = math.cos(ang), math.sin(ang)
    R = int(math.hypot(rx, ry)) + 2
    for y in range(int(cy-R), int(cy+R)+1):
        for x in range(int(cx-R), int(cx+R)+1):
            dx, dy = x-cx, y-cy
            u = (dx*ca + dy*sa) / rx
            v = (-dx*sa + dy*ca) / ry
            d = u*u + v*v
            if d <= 1.0:
                if flat:
                    blend(x, y, col, a)
                else:
                    f = 1.0 + light*(-u*0.6 - v*0.8) - 0.10*d
                    blend(x, y, shade(col, f), a)

def capsule(x1, y1, x2, y2, r, col, a=1.0):
    vx, vy = x2-x1, y2-y1
    L2 = vx*vx + vy*vy or 1
    for y in range(int(min(y1,y2)-r-2), int(max(y1,y2)+r+3)):
        for x in range(int(min(x1,x2)-r-2), int(max(x1,x2)+r+3)):
            t = max(0.0, min(1.0, ((x-x1)*vx + (y-y1)*vy)/L2))
            px, py = x1+vx*t, y1+vy*t
            d = math.hypot(x-px, y-py)
            if d <= r:
                # round shading across the limb: highlight toward upper-left
                off = ((x-px)*(-0.5) + (y-py)*(-0.86)) / r
                f = 0.78 + 0.34*max(-1.0, min(1.0, off)) + 0.10*(1-d/r)
                blend(x, y, shade(col, f), a)

def polygon(pts, col, a=1.0, light=0.16):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(pts)
    for y in range(y0, y1+1):
        nodes = []
        for i in range(n):
            x1, yy1 = pts[i]; x2, yy2 = pts[(i+1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                nodes.append(x1 + (y-yy1)*(x2-x1)/(yy2-yy1))
        nodes.sort()
        t = (y-y0)/max(1,(y1-y0))
        c = shade(col, 1.0 + light*(0.5-t))
        for i in range(0, len(nodes)-1, 2):
            for x in range(int(nodes[i]), int(nodes[i+1])+1):
                blend(x, y, c, a)

def rrect(x0, y0, x1, y1, r, col, a=1.0, light=0.14):
    for y in range(int(y0), int(y1)+1):
        for x in range(int(x0), int(x1)+1):
            qx = max(x0+r, min(x1-r, x)); qy = max(y0+r, min(y1-r, y))
            if math.hypot(x-qx, y-qy) <= r or (x0+r <= x <= x1-r) or (y0+r <= y <= y1-r):
                if x0 <= x <= x1 and y0 <= y <= y1:
                    t = (y-y0)/max(1,(y1-y0))
                    blend(x, y, shade(col, 1.0 + light*(0.5-t)), a)

def arc(cx, cy, rx, ry, a0, a1, r, col, alpha=1.0):
    steps = max(24, int(abs(a1-a0) * max(rx, ry)))
    for i in range(steps+1):
        t = a0 + (a1-a0)*i/steps
        ellipse(cx+rx*math.cos(t), cy+ry*math.sin(t), r, r, col, alpha, flat=True)

def speckles(seed, cx, cy, rx, ry, count, col, rmax=5, a=0.85):
    s = seed
    for _ in range(count):
        s = (s*1103515245 + 12345) & 0x7fffffff; u = s/0x7fffffff
        s = (s*1103515245 + 12345) & 0x7fffffff; v = s/0x7fffffff
        s = (s*1103515245 + 12345) & 0x7fffffff; w = s/0x7fffffff
        ang = u*6.28318; rad = math.sqrt(v)
        ellipse(cx+rx*rad*math.cos(ang), cy+ry*rad*math.sin(ang),
                1.5+w*rmax, 1.2+w*rmax*0.7, col, a, flat=True)

# ---------- palette ----------
TEAL_D=(24,74,70); TEAL=(38,110,102); CREAM=(250,232,196); HALO=(255,214,150)
WOOD=(122,76,44); WOOD_D=(84,50,28); INK=(38,34,40)
METAL=(226,214,188); METAL_D=(168,158,138); SAGE=(126,168,150)
FACE=(30,52,58); AMBER=(255,190,64); PINK=(244,150,130)
APRON=(252,246,230); LOAF=(196,118,52); LOAF_L=(232,164,84); SCORE=(250,226,178)
WHITE=(255,253,246)

# ---------- background: cosy kitchen ----------
vgrad(0, 850, TEAL, TEAL_D)
# warm halo behind the hero (focal point)
for y in range(0, 960):
    for x in range(20, 1004):
        d = math.hypot(x-512, (y-470)/0.95) / 480.0
        if d < 1.0:
            blend(x, y, HALO, 0.34 * (1-d) * (1-d))
# window, top-left, morning light
rrect(40, 150, 214, 392, 18, (250,220,160))
rrect(55, 165, 199, 377, 12, (255,238,196))
capsule(127, 165, 127, 377, 6, WOOD); capsule(55, 272, 199, 272, 6, WOOD)
ellipse(92, 212, 26, 26, (255,200,96), flat=True)          # sun
ellipse(162, 205, 34, 13, WHITE, 0.8, flat=True)            # cloud
# shelf, top-right, with jars
capsule(792, 392, 990, 392, 11, WOOD)
for jx, jc, jh in [(826,(214,120,80),58),(884,(240,220,180),74),(946,(150,190,170),52)]:
    rrect(jx-24, 392-jh, jx+24, 388, 10, jc)
    rrect(jx-26, 392-jh-13, jx+26, 392-jh+2, 6, WOOD_D)
# hanging utensils, right
capsule(884, 440, 884, 505, 6, METAL_D); ellipse(884, 526, 19, 25, METAL)
capsule(940, 440, 940, 498, 6, METAL_D); ellipse(940, 522, 14, 28, WOOD)

# ---------- arms (behind board, in front of wall) ----------
for sx, ex, hx, hy in [(352, 238, 296, 286), (672, 792, 736, 258)]:
    capsule(sx, 640, ex, 478, 34, INK)
    capsule(sx, 640, ex, 478, 27, SAGE)
    capsule(ex, 478, hx, hy, 30, INK)
    capsule(ex, 478, hx, hy, 23, METAL)
    ellipse(ex, 478, 35, 35, METAL_D)
    ellipse(ex, 478, 15, 15, AMBER, flat=True)

# ---------- body ----------
ellipse(512, 745, 212, 205, INK)                        # silhouette outline
ellipse(512, 738, 202, 196, METAL)                      # rounded torso
ellipse(512, 700, 150, 130, (240,230,205), 0.55)        # belly light
# shoulder caps
ellipse(352, 640, 56, 56, METAL_D); ellipse(672, 640, 56, 56, METAL_D)
ellipse(352, 640, 24, 24, AMBER, flat=True); ellipse(672, 640, 24, 24, AMBER, flat=True)
# apron (flour-dusted white)
polygon([(408,596),(616,596),(668,902),(356,902)], INK)
polygon([(416,604),(608,604),(656,894),(368,894)], APRON, light=0.10)
capsule(452, 604, 470, 540, 13, APRON); capsule(572, 604, 554, 540, 13, APRON)  # straps
rrect(452, 724, 572, 826, 16, (238,228,204))            # pocket
arc(512, 726, 60, 10, 0.15, 2.99, 4, (196,182,150))
ellipse(512, 676, 17, 17, (214,120,80), flat=True)      # apron button / heart-ish badge
ellipse(512, 676, 9, 9, AMBER, flat=True)
speckles(41, 512, 730, 130, 140, 90, WHITE, 7, 0.75)    # flour dust on apron
speckles(97, 430, 640, 60, 50, 30, WHITE, 6, 0.8)

# ---------- head ----------
ellipse(512, 448, 196, 172, INK)
ellipse(512, 440, 186, 162, METAL)
ellipse(512, 392, 130, 84, (246,238,216), 0.6)          # dome highlight
# ear dials
ellipse(322, 452, 30, 42, METAL_D); ellipse(702, 452, 30, 42, METAL_D)
ellipse(322, 452, 14, 20, AMBER, flat=True); ellipse(702, 452, 14, 20, AMBER, flat=True)
# face screen
ellipse(512, 462, 152, 118, (18,36,42))
ellipse(512, 456, 144, 111, FACE)
ellipse(462, 402, 78, 34, (90,140,146), 0.35, ang=-0.25)   # screen sheen
# BIG glowing squinting eye (pride) + happy arc eye
ellipse(452, 446, 52, 40, (255,150,40), 0.45, flat=True)    # glow halo
ellipse(452, 448, 42, 23, AMBER, flat=True)
ellipse(452, 448, 16, 15, INK, flat=True)                   # pupil
ellipse(445, 441, 7, 6, WHITE, flat=True)                   # sparkle
arc(452, 440, 46, 26, 3.30, 6.10, 11, FACE)                  # upper lid: squint
arc(452, 454, 46, 26, 0.30, 2.85, 9, FACE)                  # lower lid
arc(584, 452, 34, 26, 3.45, 5.95, 10, AMBER)                # ^ happy eye
# proud open smile + cheeks
arc(512, 492, 40, 30, 0.25, 2.90, 10, AMBER)
ellipse(512, 512, 22, 13, (120,52,44), flat=True)
ellipse(512, 518, 14, 7, PINK, flat=True)
ellipse(398, 506, 30, 17, PINK, 0.75, flat=True)
ellipse(626, 506, 30, 17, PINK, 0.75, flat=True)
# flour smears on face/head: it lost the fight with the flour bag
speckles(13, 660, 352, 46, 30, 26, WHITE, 7, 0.9)
speckles(29, 372, 520, 44, 60, 34, WHITE, 8, 0.85)
ellipse(664, 384, 28, 16, WHITE, 0.8, ang=0.5, flat=True)
ellipse(360, 548, 26, 15, WHITE, 0.8, ang=-0.4, flat=True)

# ---------- board + lopsided loaf (the punchline, held high) ----------
# board, tilted
polygon([(252,300),(788,244),(800,282),(264,340)], INK)
polygon([(258,296),(782,242),(792,274),(268,330)], (196,146,92), light=0.12)
capsule(300, 306, 740, 258, 3, (160,112,64), 0.7)
capsule(320, 322, 720, 276, 3, (160,112,64), 0.6)
# hands gripping board edge
for hx, hy in [(296, 300), (736, 262)]:
    ellipse(hx, hy, 34, 30, INK); ellipse(hx, hy-4, 29, 25, METAL)
    for f in (-18, 0, 18):
        capsule(hx+f, hy-18, hx+f, hy+8, 8, METAL_D)
# loaf: huge, lopsided, sagging to the right, about to slide off
ellipse(548, 168, 272, 122, INK, ang=-0.10)                 # outline
ellipse(548, 160, 262, 114, LOAF, ang=-0.10, light=0.30)
ellipse(500, 118, 190, 66, LOAF_L, 0.75, ang=-0.10)         # golden top light
ellipse(728, 208, 94, 64, LOAF, ang=0.45, light=0.24)       # sagging droop lobe
ellipse(716, 192, 60, 40, LOAF_L, 0.55, ang=0.42)
ellipse(330, 150, 74, 62, LOAF, ang=-0.2, light=0.26)       # fat left cheek
arc(656, 168, 34, 62, 4.2, 5.9, 7, (146,80,36), 0.65)
# flour dusting on crust
speckles(53, 520, 104, 190, 40, 70, WHITE, 8, 0.8)
ellipse(452, 92, 88, 24, WHITE, 0.55, ang=-0.10, flat=True)
# scoring slashes (cream, curved, following the tilt)
for i, (sx, sy) in enumerate([(392,128),(512,108),(632,104)]):
    arc(sx, sy+34, 62, 40, 3.55, 5.85, 13, (146,80,36))
    arc(sx, sy+30, 62, 40, 3.55, 5.85, 10, SCORE)
# flour cloud bursting around the loaf + falling specks
for cx, cy, r in [(240,238,36),(826,196,40),(858,268,30),(286,120,28)]:
    for ox, oy, s_ in [(0,0,1.0),(-r*0.7,r*0.25,0.65),(r*0.7,r*0.2,0.7),(-r*0.25,-r*0.45,0.6),(r*0.35,-r*0.4,0.55)]:
        ellipse(cx+ox, cy+oy, r*s_, r*s_*0.72, WHITE, 0.80, flat=True)
speckles(71, 512, 300, 330, 130, 110, WHITE, 5, 0.85)
speckles(83, 512, 560, 380, 260, 70, WHITE, 4, 0.5)

# counter front (robot stands behind it)
for y in range(852, 1024):
    c = lerp((150,96,58), WOOD_D, (y-852)/172)
    buf[y*W*3:(y+1)*W*3] = bytes(c)*W
capsule(0, 854, 1024, 854, 9, (182,124,76))
for i in range(5):
    capsule(0, 898+i*28, 1024, 894+i*28, 2, (96,58,34), 0.55)
ellipse(512, 872, 260, 22, (60,36,20), 0.30, flat=True)
# ---------- counter props ----------
# flour sack, bottom-right, spilled
polygon([(806,1024),(820,900),(842,878),(934,878),(954,902),(968,1024)], (226,204,168))
polygon([(842,878),(934,878),(942,916),(834,916)], (196,172,134))
ellipse(888, 880, 52, 17, WHITE, flat=True)
ellipse(888, 968, 40, 40, (196,96,72), flat=True)
capsule(888, 994, 888, 946, 4, CREAM)
for wy in (954, 966, 978):
    capsule(888, wy+8, 874, wy-4, 4, CREAM); capsule(888, wy+8, 902, wy-4, 4, CREAM)
speckles(101, 887, 960, 46, 52, 18, WHITE, 5, 0.7)
ellipse(830, 1006, 74, 20, WHITE, 0.85, flat=True)          # spill
# mixing bowl + rolling pin, bottom-left
ellipse(168, 962, 104, 56, INK); ellipse(168, 954, 98, 52, (196,96,72))
ellipse(168, 930, 88, 22, (246,236,214), flat=True)         # dough
capsule(226, 924, 286, 884, 8, WOOD); ellipse(292, 880, 16, 11, WOOD, ang=-0.6, flat=True)
ellipse(150, 920, 40, 14, WHITE, 0.8, flat=True)
capsule(96, 1012, 330, 986, 17, (214,168,110))
capsule(78, 1016, 104, 1010, 10, WOOD); capsule(322, 988, 352, 982, 10, WOOD)
# soft shadow under robot on counter
speckles(113, 512, 940, 300, 44, 60, WHITE, 5, 0.55)        # flour all over counter

# ---------- write PNG ----------
def chunk(tag, data):
    c = struct.pack(">I", len(data)) + tag + data
    return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

raw = bytearray()
for y in range(H):
    raw.append(0)
    raw += buf[y*W*3:(y+1)*W*3]
png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
       + chunk(b"IEND", b""))
out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
os.makedirs(out_dir, exist_ok=True)
path = os.path.join(out_dir, "entry.png")
with open(path, "wb") as f:
    f.write(png)
os.chmod(path, 0o644)
print(path, len(png))
