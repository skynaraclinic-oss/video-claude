import os, sys, math, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from ai_edge_litert.interpreter import Interpreter

S = os.path.dirname(os.path.abspath(__file__))
FD = S + '/fonts/'
W, H, FPS = 1080, 1920, 30
SRC = S + '/w/p30.mp4'
VID_END = 58.6
END = 59.9
NF = int(round(END * FPS))
rng = np.random.default_rng(3)

def font(n, s): return ImageFont.truetype(FD + n, s)
F_HEAD = 'ArchivoBlack-Regular.ttf'; F_MARK = 'PermanentMarker-Regular.ttf'
F_HAND = 'PatrickHand-Regular.ttf'; F_MONO = 'SpaceMono-Bold.ttf'; F_POP = 'Poppins-Bold.ttf'

# ---------------- board ----------------
def make_board():
    b = np.zeros((H, W, 3), np.float32); b[:] = (0x4D, 0x69, 0x13)  # BGR of #13694D
    yy, xx = np.mgrid[0:H, 0:W]
    v = ((xx - W / 2) / (W * .75)) ** 2 + ((yy - H / 2) / (H * .7)) ** 2
    b *= (1 - 0.45 * np.clip(v, 0, 1))[..., None]
    g = np.zeros((H, W), np.float32); cell = 64
    for k, x in enumerate(range(28, W, cell)):
        g[:, x:x + (3 if k % 4 == 0 else 1)] = 1
    for k, y in enumerate(range(24, H, cell)):
        g[y:y + (3 if k % 4 == 0 else 1), :] = 1
    lc = np.array((0x78, 0x8F, 0x4F), np.float32)
    b = b * (1 - .35 * g[..., None]) + lc * .35 * g[..., None]
    paper = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 3) * 6
    b += paper[..., None]
    return np.clip(b, 0, 255)
BOARD = make_board()
GRAIN = [rng.normal(0, 5, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
GRAIN = [cv2.resize(g, (W, H))[..., None] for g in GRAIN]

# ---------------- sprite helpers ----------------
def shadowed(img, off=(10, 14), blur=12, op=.45, pad=40):
    w, h = img.size
    c = Image.new('RGBA', (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    a = img.split()[3].point(lambda v: int(v * op))
    sh = Image.new('RGBA', img.size, (0, 0, 0, 255)); sh.putalpha(a)
    c.alpha_composite(sh, (pad + off[0], pad + off[1]))
    c = c.filter(ImageFilter.GaussianBlur(blur))
    c.alpha_composite(img, (pad, pad))
    return c, pad

def tw(f, s): b = f.getbbox(s); return b[2] - b[0]

def fit(fname, size, text, maxw):
    while size > 30 and tw(font(fname, size), text) > maxw: size -= 2
    return font(fname, size)

def wrap(f, text, maxw):
    words, lines, cur = text.split(), [], ''
    for wd in words:
        t = (cur + ' ' + wd).strip()
        if tw(f, t) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = wd
    lines.append(cur); return lines

def spr_label(text, size=120, maxw=950):
    f = fit(F_HEAD, size, text, maxw - 60)
    bb = f.getbbox(text); w = bb[2] - bb[0] + 60; h = int(f.size * 1.0) + 44
    im = Image.new('RGBA', (w, h), (255, 0xDA, 0x4C, 255)); d = ImageDraw.Draw(im)
    d.text((30 - bb[0], (h - (bb[3] - bb[1])) / 2 - bb[1]), text, font=f, fill=(26, 26, 26, 255))
    return shadowed(im, (8, 10), 8, .4)

def spr_tape(text, size=64, maxw=900):
    f = fit(F_MARK, size, text, maxw - 90)
    bb = f.getbbox(text); w = bb[2] - bb[0] + 90; h = f.size + 50
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts = []; n = 7
    for i in range(n + 1): pts.append((18 * (i % 2), i * h / n))
    pts2 = [(w - 18 * ((i + 1) % 2), h - i * h / n) for i in range(n + 1)]
    d.polygon(pts + pts2, fill=(0xEF, 0xED, 0xE8, 255))
    d.text((45 - bb[0], (h - (bb[3] - bb[1])) / 2 - bb[1]), text, font=f, fill=(20, 20, 20, 255))
    return shadowed(im, (6, 8), 6, .35)

def spr_note(text, w=420, h=270, color='yellow', size=62, attach='tape', mono=None):
    im = Image.new('RGBA', (w, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if color == 'yellow':
        for y in range(h):
            k = y / h; c = tuple(int(a + (b - a) * k) for a, b in zip((0xF2, 0xD0, 0x4A), (0xE3, 0xC0, 0x3E)))
            d.line([(0, y + 30), (w, y + 30)], fill=c + (255,))
    else:
        d.rectangle([0, 30, w, h + 30], fill=(250, 249, 245, 255))
    # curled corner shade
    d.polygon([(w - 60, h + 30), (w, h - 30), (w, h + 30)], fill=(0, 0, 0, 40))
    f = font(F_HAND, size)
    lines = wrap(f, text, w - 50)
    while len(lines) * size * 1.05 > h - 50 and size > 34:
        size -= 4; f = font(F_HAND, size); lines = wrap(f, text, w - 50)
    lh = size * 1.05; y0 = 30 + (h - lh * len(lines)) / 2
    for i, ln in enumerate(lines):
        bb = f.getbbox(ln)
        d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], y0 + i * lh - 4), ln, font=f, fill=(34, 34, 34, 255))
    if attach == 'tape':
        t = Image.new('RGBA', (150, 46), (255, 255, 255, 140))
        t = t.rotate(-6, expand=True, resample=Image.BICUBIC)
        im.alpha_composite(t, (w // 2 - t.width // 2, 6))
    elif attach == 'pin':
        d.ellipse([w // 2 - 16, 22, w // 2 + 16, 54], fill=(0xD9, 0x3A, 0x3A, 255))
        d.ellipse([w // 2 - 7, 28, w // 2 + 1, 36], fill=(255, 160, 160, 255))
    return shadowed(im, (8, 14), 10, .5)

def spr_photo(path, w=440, aspect=1.4, caption=None, focus=(.5, .5), size=50):
    src = Image.open(S + '/img/' + path).convert('RGB')
    iw = w - 36; ih = int(iw / aspect)
    sw, sh = src.size
    if sw / sh > aspect: cw, ch = int(sh * aspect), sh
    else: cw, ch = sw, int(sw / aspect)
    x0 = int(min(max(focus[0] * sw - cw / 2, 0), sw - cw)); y0 = int(min(max(focus[1] * sh - ch / 2, 0), sh - ch))
    ph = src.crop((x0, y0, x0 + cw, y0 + ch)).resize((iw, ih), Image.LANCZOS)
    bot = 90 if caption else 30
    im = Image.new('RGBA', (w, ih + 18 + bot + 30), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([0, 30, w, ih + 18 + bot + 30], fill=(250, 249, 245, 255))
    im.paste(ph, (18, 48))
    if caption:
        f = fit(F_HAND, size, caption, w - 40)
        d.text((w / 2, 48 + ih + bot / 2 + 4), caption, font=f, fill=(34, 34, 34, 255), anchor='mm')
    t = Image.new('RGBA', (170, 50), (255, 255, 255, 150)).rotate(4, expand=True, resample=Image.BICUBIC)
    im.alpha_composite(t, (w // 2 - t.width // 2, 4))
    return shadowed(im, (10, 16), 12, .5)

def spr_marker(text, size=80, underline=False, maxw=950, color=(255, 255, 255, 255)):
    f = fit(F_MARK, size, text, maxw)
    bb = f.getbbox(text); w = bb[2] - bb[0] + 20; h = bb[3] - bb[1] + (40 if underline else 16)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((10 - bb[0], 6 - bb[1]), text, font=f, fill=color)
    if underline:
        pts = [(10 + i * (w - 20) / 20, h - 14 + 4 * math.sin(i * .9)) for i in range(21)]
        d.line(pts, fill=color, width=7, joint='curve')
    return shadowed(im, (4, 5), 4, .35, pad=20)

def spr_tag(text, size=34, bg=(26, 26, 26, 255)):
    f = font(F_MONO, size); sp = ' '.join(text) if False else text
    # letter spacing
    xs, x = [], 0
    for ch in text: xs.append(x); x += tw(f, ch) if ch != ' ' else size * .45; x += size * .12
    w = int(x + 44); h = int(size * 1.6)
    im = Image.new('RGBA', (w, h), bg); d = ImageDraw.Draw(im)
    for ch, cx in zip(text, xs): d.text((22 + cx, h / 2), ch, font=f, fill=(255, 255, 255, 255), anchor='lm')
    return shadowed(im, (5, 6), 5, .35, pad=20)

def spr_stroke(points_list, w, h, color, width=14):
    im = np.zeros((h, w, 4), np.uint8)
    for pts in points_list:
        p = np.array(pts, np.int32).reshape(-1, 1, 2)
        cv2.polylines(im, [p], False, color, width, cv2.LINE_AA)
    return shadowed(Image.fromarray(im), (3, 4), 3, .3, pad=16)

def spr_tick():
    return spr_stroke([[(12, 60), (40, 92), (108, 14)]], 120, 106, (0x1E, 0x6B, 0x4A, 255), 18)

def spr_cross():
    return spr_stroke([[(14, 14), (110, 106)], [(110, 14), (14, 106)]], 124, 120, (0xD9, 0x3A, 0x3A, 255), 18)

def spr_arrow(p0, p1, bend=80):
    xs = [p0[0], p1[0]]; ys = [p0[1], p1[1]]
    ox, oy = min(xs) - 60 - abs(bend), min(ys) - 60
    w = int(max(xs) - ox + 60 + abs(bend)); h = int(max(ys) - oy + 60)
    a = np.array(p0, float) - (ox, oy); b = np.array(p1, float) - (ox, oy)
    m = (a + b) / 2; n = np.array([-(b - a)[1], (b - a)[0]]); n /= np.linalg.norm(n); c = m + n * bend
    pts = [tuple((1 - t) ** 2 * a + 2 * (1 - t) * t * c + t * t * b) for t in np.linspace(0, 1, 30)]
    d = b - np.array(pts[-4]); d /= np.linalg.norm(d); nn = np.array([-d[1], d[0]])
    head = [tuple(b - d * 34 + nn * 24), tuple(b), tuple(b - d * 34 - nn * 24)]
    s, pad = spr_stroke([pts, head], w, h, (255, 255, 255, 255), 9)
    return (s, pad), (ox, oy)

# ---------------- elements ----------------
class El:
    def __init__(self, sp, t, x, y, rot=0, reveal=None, sfx='pop', dur=.22):
        self.img = np.array(sp[0]).astype(np.float32); self.pad = sp[1]
        self.t, self.x, self.y, self.rot, self.reveal, self.sfx, self.dur = t, x, y, rot, reveal, sfx, dur
        self.cache = None
        self.h, self.w = self.img.shape[:2]

def ease_back(p):
    c1 = 1.70158; c3 = c1 + 1; return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2

def warp(img, scale, rot, cx, cy):
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, scale)
    M[0, 2] += cx - w / 2; M[1, 2] += cy - h / 2
    corners = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], float) @ M.T
    x0, y0 = np.floor(corners.min(0)).astype(int); x1, y1 = np.ceil(corners.max(0)).astype(int)
    x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, W), min(y1, H)
    if x1 <= x0 or y1 <= y0: return None
    M2 = M.copy(); M2[0, 2] -= x0; M2[1, 2] -= y0
    out = cv2.warpAffine(img, M2, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    return out, x0, y0

def blend(frame, patch, x0, y0, op=1.0):
    h, w = patch.shape[:2]
    a = patch[..., 3:4] / 255. * op
    roi = frame[y0:y0 + h, x0:x0 + w]
    roi[:] = roi * (1 - a) + patch[..., 2::-1] * a  # RGBA -> BGR

def draw_el(frame, e, t, t_exit):
    if t < e.t: return
    p = min(1, (t - e.t) / e.dur)
    img = e.img
    if e.reveal:
        rp = min(1, (t - e.t) / .4)
        if rp < 1:
            img = img.copy()
            if e.reveal == 'x': img[:, int(e.pad + (e.w - 2 * e.pad) * rp):, 3] = 0
            else: img[int(e.pad + (e.h - 2 * e.pad) * rp):, :, 3] = 0
        scale, rot, op = 1, e.rot, 1
        p = rp
    else:
        scale = 1.15 + (1 - 1.15) * ease_back(p) if p < 1 else 1
        rot = e.rot + 5 * (1 - ease_back(p)) if p < 1 else e.rot
        op = min(1, p * 2.5)
    cx = e.x + e.w / 2 - e.pad; cy = e.y + e.h / 2 - e.pad
    ex = 0
    if t > t_exit:
        q = min(1, (t - t_exit) / .2); q = q ** 2.2
        ex = (-1 if cx < W / 2 else 1) * 1400 * q
    if p >= 1 and ex == 0:
        if e.cache is None: e.cache = warp(img, 1, rot, cx, cy)
        r = e.cache
    else:
        r = warp(img, scale, rot, cx + ex, cy)
    if r is not None: blend(frame, r[0], r[1], r[2], op)

# ---------------- scenes ----------------
SC = []
def scene(t0, t1, side, els): SC.append(dict(t0=t0, t1=t1, side=side, els=els))

def L(t, x, y, txt, size=120, rot=-2, **k): return El(spr_label(txt, size), t, x, y, rot, sfx='slap', **k)
def T(t, x, y, txt, size=64, rot=2): return El(spr_tape(txt, size), t, x, y, rot, sfx='slap')
def N(t, x, y, txt, rot=-3, **k): return El(spr_note(txt, **k), t, x, y, rot, sfx='pop')
def M(t, x, y, txt, size=80, rot=-2, ul=False): return El(spr_marker(txt, size, ul), t, x, y, rot, reveal='x', sfx='write')
def G(t, x, y, txt, size=34, rot=0, red=False):
    return El(spr_tag(txt, size, (0xD9, 0x3A, 0x3A, 255) if red else (26, 26, 26, 255)), t, x, y, rot, sfx='tick')
def TK(t, x, y): return El(spr_tick(), t, x, y, 0, reveal='x', sfx='tick')
def X(t, x, y): return El(spr_cross(), t, x, y, 0, reveal='x', sfx='tick')
def A(t, p0, p1, bend=80, rev='y'):
    sp, (ox, oy) = spr_arrow(p0, p1, bend)
    return El(sp, t, ox, oy, 0, reveal=rev, sfx='write')
def P(t, x, y, path, rot=3, **k): return El(spr_photo(path, **k), t, x, y, rot, sfx='slap')
def Q(t, x, y, rot): return El(spr_marker('?', 130), t, x, y, rot, sfx='pop')

scene(0.0, 5.85, 'R', [
    L(0.2, 70, 170, 'ECZEMA?', 150, -3),
    T(1.05, 80, 400, 'TAKUT KRIM STEROID?', 66, 2),
    P(1.3, 580, 540, '4.png', 4, w=430, aspect=1.5, focus=(.6, .5)),
    Q(1.9, 610, 930, -12), Q(2.1, 960, 950, 10), Q(2.3, 800, 905, 4),
    M(2.9, 70, 600, 'RAWATAN ECZEMA...', 70),
    N(4.1, 80, 740, 'Tak semestinya perlu steroid!', -3, w=440, h=290),
    G(4.6, 380, 730, 'TAHUKAH ANDA?', 28, 6, red=True),
])
scene(6.0, 12.1, 'L', [
    G(6.2, 70, 180, 'ECZEMA BOLEH SEBABKAN:', 36, -1),
    N(7.2, 70, 300, 'Kulit merah', -3, w=420, h=230),
    N(8.15, 580, 280, 'Kering', 3, w=400, h=230, color='white', attach='pin'),
    N(8.75, 80, 600, 'Gatal', 2, w=400, h=230, color='white', attach='pin'),
    N(9.4, 580, 590, 'Ganggu tidur', -2, w=420, h=230),
    P(10.8, 590, 860, '1.png', 3, w=420, aspect=1.05, caption='Garu sampai berdarah', focus=(.4, .55)),
    G(11.3, 780, 845, 'ALAMAK!', 26, 8, red=True),
])
scene(12.15, 18.1, 'R', [
    M(12.3, 70, 170, 'SEBENARNYA...', 72),
    L(13.0, 60, 300, 'BUKAN SEMUA', 116, -2),
    L(13.9, 90, 450, 'PERLU STEROID', 116, 1),
    G(15.2, 70, 650, 'RAWATAN BERGANTUNG KEPADA:', 30, -1),
    N(16.0, 70, 760, 'Keadaan kulit', -3, w=430, h=230),
    TK(16.45, 390, 740),
    N(17.1, 90, 1060, 'Penilaian doktor', 2, w=430, h=230, color='white', attach='pin'),
    TK(17.55, 410, 1050),
])
scene(18.15, 26.45, 'L', [
    G(18.3, 70, 180, 'ADA PESAKIT YANG PERLUKAN:', 32, -1),
    P(19.9, 70, 280, '3.png', -2, w=500, aspect=1.5, caption='Krim bina balik skin barrier', focus=(.4, .5), size=46),
    G(21.7, 390, 285, 'SKIN BARRIER', 26, 7, red=True),
    M(23.8, 520, 600, 'MANAKALA ADA YANG...', 46, -3),
    A(24.2, (330, 730), (540, 880), 70),
    N(24.9, 570, 820, 'Ubat untuk kawal keradangan', 3, w=440, h=290),
])
scene(26.5, 33.6, 'R', [
    L(26.6, 60, 170, 'KALAU PERLU', 120, -2),
    T(27.3, 90, 330, 'STEROID', 90, 2),
    G(28.3, 70, 520, 'DOKTOR PILIH DENGAN TELITI:', 30, -1),
    P(28.9, 570, 590, '5b.png', 4, w=440, aspect=1.45, focus=(.35, .45)),
    N(29.5, 70, 620, '1. Jenis', -3, w=400, h=200),
    A(30.0, (480, 770), (500, 1010), -70, rev='y'),
    N(30.4, 90, 910, '2. Kekuatan', 2, w=400, h=200),
    A(32.2, (500, 1060), (480, 1300), -70, rev='y'),
    N(32.6, 70, 1200, '3. Cara guna yang betul', -2, w=420, h=230, color='white', attach='pin'),
])
scene(33.68, 38.12, 'L', [
    M(33.9, 70, 190, 'GUNA CARA SALAH?', 84, -2, ul=True),
    L(35.8, 60, 400, 'KESAN SAMPINGAN', 110, 1),
    N(37.1, 580, 640, 'Kulit menipis', 3, w=420, h=240),
    G(37.4, 790, 625, 'AWAS!', 30, 8, red=True),
])
scene(38.2, 42.8, 'R', [
    L(38.3, 60, 170, 'JANGAN...', 130, -2),
    N(38.9, 70, 400, 'Terlalu takut dapatkan rawatan', -3, w=460, h=280),
    X(39.9, 420, 390),
    N(40.9, 80, 760, 'Guna steroid tanpa nasihat doktor', 2, w=460, h=290, color='white', attach='pin'),
    X(41.8, 430, 750),
    P(40.6, 590, 430, '2.png', 4, w=430, aspect=1.5, focus=(.55, .5)),
])
scene(42.88, 52.95, 'L', [
    M(43.95, 60, 170, 'MASIH KERAP BERULANG?', 74, -2),
    M(45.0, 80, 300, 'TAK TERKAWAL?', 74, 1, ul=True),
    L(46.1, 60, 470, 'SKYNARA CLINIC', 112, -2),
    T(47.6, 90, 640, 'PEMERIKSAAN DOKTOR', 64, 2),
    G(49.1, 560, 820, 'KAMI AKAN:', 30, -1),
    N(49.6, 570, 900, 'Nilai keadaan kulit anda', 3, w=430, h=260),
    TK(50.1, 900, 880),
    N(51.3, 580, 1210, 'Bantu tentukan rawatan sesuai', -2, w=430, h=280, color='white', attach='pin'),
    TK(51.8, 910, 1195),
])
scene(53.0, 58.6, 'R', [
    M(53.1, 70, 170, 'INGAT!', 96, -3, ul=True),
    L(53.8, 60, 330, 'BUKAN SEMUA ECZEMA', 100, -2),
    L(54.8, 90, 480, 'PERLU STEROID', 110, 1),
    G(55.9, 70, 680, 'YANG PENTING:', 32, -1),
    N(56.6, 70, 780, 'Diagnosis yang betul', -3, w=420, h=230),
    TK(57.0, 380, 765),
    N(57.6, 90, 1070, 'Rawatan yang betul', 2, w=420, h=230, color='white', attach='pin'),
    TK(58.0, 400, 1060),
])

# ---------------- speaker cutout ----------------
interp = Interpreter(S + '/npm/mediapipe-selfie_segmentation-0.1.1675465747/package/selfie_segmentation.tflite')
interp.allocate_tensors(); IN = interp.get_input_details()[0]['index']; OUT = interp.get_output_details()[0]['index']
CX0, CY0, CS = 60, 520, 960  # square crop of source
CUT = 860  # rows of crop kept (above the skin model)
SSC = 1.12
KER = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (29, 29))
prev_m = None

def cutout(fr):
    global prev_m
    c = fr[CY0:CY0 + CS, CX0:CX0 + CS]
    x = cv2.resize(c, (256, 256))[..., ::-1].astype(np.float32)[None] / 255.
    interp.set_tensor(IN, x); interp.invoke(); m = interp.get_tensor(OUT)[0, ..., 0]
    m = cv2.resize(m, (CS, CS)); m = np.clip((m - .35) / .3, 0, 1)
    if prev_m is not None: m = .55 * m + .45 * prev_m
    prev_m = m
    m = cv2.GaussianBlur(m, (0, 0), 1.5)
    m[CUT:] = 0
    g = cv2.cvtColor(c, cv2.COLOR_BGR2GRAY).astype(np.float32)
    g = np.clip((g - 128) * 1.18 + 136, 0, 255)
    mb = (m > .5).astype(np.uint8)
    ol = cv2.dilate(mb, KER).astype(np.float32); ol = cv2.GaussianBlur(ol, (0, 0), 1.2)
    ol[CUT - 2:] = 0
    sh = cv2.GaussianBlur(ol, (0, 0), 10)
    sz = int(CS * SSC)
    return [cv2.resize(a, (sz, sz)) for a in (g, m, ol, sh)]

def place_speaker(frame, parts, side, t, t0, t1):
    g, m, ol, sh = parts; sz = g.shape[0]
    pcx = 440 * SSC
    cx = 360 if side == 'L' else 720
    x0 = int(cx - pcx); y0 = int(H + 20 - CUT * SSC)
    p = min(1, (t - t0) / .28); dy = 0; sc = 1
    if p < 1: sc = .9 + .1 * ease_back(p); dy = (1 - p) * 120
    if t > t1 - .18: dy += 1300 * ((t - (t1 - .18)) / .18) ** 2
    if sc != 1:
        def S_(a): return cv2.resize(a, (int(sz * sc), int(sz * sc)))
        g, m, ol, sh = map(S_, (g, m, ol, sh))
        x0 += int((sz - g.shape[0]) / 2); y0 += int(sz - g.shape[0])
    y0 += int(dy)
    h, w = g.shape
    fx0, fy0 = max(x0, 0), max(y0, 0); fx1, fy1 = min(x0 + w, W), min(y0 + h, H)
    if fx1 <= fx0 or fy1 <= fy0: return
    sl = (slice(fy0 - y0, fy1 - y0), slice(fx0 - x0, fx1 - x0))
    roi = frame[fy0:fy1, fx0:fx1]
    # shadow (offset)
    s = sh[sl][..., None] * .45
    roi[:] = roi * (1 - s)
    o = ol[sl][..., None]
    roi[:] = roi * (1 - o) + 250 * o
    a = m[sl][..., None]
    roi[:] = roi * (1 - a) + g[sl][..., None] * a

# ---------------- end card ----------------
def end_card(t):
    im = Image.new('RGB', (W, H), (255, 255, 255)); d = ImageDraw.Draw(im)
    p = min(1, (t - VID_END) / .3); s = ease_back(p) if p < 1 else 1
    f = font(F_HEAD, int(150 * (.85 + .15 * s)))
    d.text((W / 2, H / 2 - 60), 'SKYNARA', font=f, fill=(26, 26, 26), anchor='mm')
    d.text((W / 2, H / 2 + 100), 'CLINIC', font=f, fill=(26, 26, 26), anchor='mm')
    if t > VID_END + .35:
        f2 = font(F_POP, 44)
        d.rectangle([W / 2 - 330, H / 2 + 210, W / 2 + 330, H / 2 + 290], fill=(255, 0xDA, 0x4C))
        d.text((W / 2, H / 2 + 250), 'Aesthetic & Medical Clinic', font=f2, fill=(26, 26, 26), anchor='mm')
    return np.array(im)[..., ::-1].astype(np.float32)

# ---------------- main ----------------
def scene_at(t):
    for s in SC:
        if s['t0'] <= t < s['t1']: return s
    return None

def render_frame(t, fr, parts):
    if t >= VID_END: return end_card(t)
    f = BOARD + GRAIN[int(t * FPS) % 6]
    f = f.copy()
    s = scene_at(t)
    if s is None: return f
    place_speaker(f, parts, s['side'], t, s['t0'], s['t1'])
    for e in s['els']: draw_el(f, e, t, s['t1'] - .22)
    return f

def frames_src():
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)

def write_sfx():
    sr = 44100; out = np.zeros(int((END + 1) * sr), np.float32)
    def add(t, x, g):
        i = int(t * sr); n = min(len(x), len(out) - i); out[i:i + n] += x[:n] * g
    def tt(d): return np.arange(int(d * sr)) / sr
    a = tt(.09); pop = np.sin(2 * np.pi * np.cumsum(np.linspace(1000, 420, len(a))) / sr) * np.exp(-a * 45)
    a = tt(.12); nz = rng.normal(0, 1, len(a)); slap = cv2.GaussianBlur(nz.reshape(1, -1).astype(np.float32), (0, 0), 1.2).ravel() * np.exp(-a * 40) * 1.6
    a = tt(.03); tick = np.sin(2 * np.pi * 2400 * a) * np.exp(-a * 90)
    a = tt(.35); nz = rng.normal(0, 1, len(a)).astype(np.float32); wr = cv2.GaussianBlur(nz.reshape(1, -1), (0, 0), 3).ravel() * np.sin(np.pi * a / .35) ** 2 * 1.2 * (1 + .5 * np.sin(2 * np.pi * 18 * a))
    a = tt(.3); nz = rng.normal(0, 1, len(a)).astype(np.float32); wh = cv2.GaussianBlur(nz.reshape(1, -1), (0, 0), 6).ravel() * np.sin(np.pi * a / .3) ** 2 * 3
    a = tt(1.2); ding = (np.sin(2 * np.pi * 1318 * a) + .6 * np.sin(2 * np.pi * 1976 * a)) * np.exp(-a * 4)
    lib = dict(pop=(pop, .35), slap=(slap, .45), tick=(tick, .3), write=(wr, .25))
    for s in SC:
        for e in s['els']: add(e.t, *lib[e.sfx])
        add(s['t1'] - .24, wh, .35)
    add(VID_END + .02, ding, .25)
    out = np.clip(out, -1, 1)
    import wave
    w = wave.open(S + '/w/sfx.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((out * 32767).astype(np.int16).tobytes()); w.close()

if __name__ == '__main__':
    tests = os.environ.get('TEST')
    if tests:
        ts = [float(x) for x in tests.split(',')]
        need = {int(t * FPS) for t in ts}
        res = {}
        for i, fr in enumerate(frames_src()):
            t = i / FPS
            if t > max(ts) + .1: break
            if any(abs(i - n) < 4 for n in need):
                parts = cutout(fr)
                if i in need: res[i] = render_frame(t, fr, parts)
        for t in ts:
            if t >= VID_END: res[int(t * FPS)] = end_card(t)
        tiles = [cv2.resize(np.clip(res[int(t * FPS)], 0, 255).astype(np.uint8), (360, 640)) for t in ts]
        for im, t in zip(tiles, ts): cv2.putText(im, f'{t:.1f}', (8, 30), 0, .9, (0, 0, 255), 2)
        while len(tiles) % 5: tiles.append(np.zeros_like(tiles[0]))
        rows = [np.hstack(tiles[i:i + 5]) for i in range(0, len(tiles), 5)]
        cv2.imwrite(S + '/w/test.jpg', np.vstack(rows)); sys.exit()
    write_sfx()
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-crf', '19', '-preset', 'medium', '-pix_fmt', 'yuv420p', S + '/w/video.mp4'], stdin=subprocess.PIPE)
    n = 0; parts = None
    for i, fr in enumerate(frames_src()):
        t = i / FPS
        if t >= VID_END: break
        parts = cutout(fr)
        enc.stdin.write(np.clip(render_frame(t, fr, parts), 0, 255).astype(np.uint8).tobytes()); n += 1
        if n % 150 == 0: print(n, flush=True)
    while n < NF:
        enc.stdin.write(np.clip(render_frame(n / FPS, None, parts), 0, 255).astype(np.uint8).tobytes()); n += 1
    enc.stdin.close(); enc.wait(); print('done', n)
