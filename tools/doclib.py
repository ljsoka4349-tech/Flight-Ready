"""다큐멘터리 재연 톤 영상 공통 도구 (사례 영상 v2)

- 장면은 3200x1800 '월드' 이미지에 그리고, 세로(1080x1920)·가로(1920x1080)는 장면마다 정한 카메라로 잘라 만든다.
- 한 번 렌더링으로 두 형식을 동시에 출력한다.
- 색보정(차분한 영화 톤)·비네트·필름 그레인을 마지막에 입힌다.
- 실제 사진·영상·항공사 로고는 쓰지 않는다. 항공기 도장은 일반 도색(무명)이다.
"""
import math, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

WW, WH = 3200, 1800
FPS = 30
FMT = {"p": (1080, 1920), "l": (1920, 1080)}

FS = "/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc"
FSE = "/usr/share/fonts/opentype/noto/NotoSerifCJK-%s.ttc"
_fc = {}
def font(kind, weight, size):
    path = (FSE if kind == "serif" else FS) % weight
    k = (path, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(path, size, index=1)
    return _fc[k]

def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def clamp01(t): return max(0.0, min(1.0, t))
def fade(t, T, a=0.6, b=0.6): return ease(t / a) * (1 - ease((t - T + b) / b))

# ---------------- 기본 그림 도구 ----------------
def vgrad(w, h, top, bot):
    a = np.linspace(0, 1, h)[:, None, None]
    arr = (np.array(top)[None, None, :] * (1 - a) + np.array(bot)[None, None, :] * a)
    return Image.fromarray(np.repeat(arr, w, axis=1).astype(np.uint8), "RGB")

_glow = {}
def glow(r, color, power=2.2):
    """가운데가 밝고 가장자리가 투명한 원형 빛 (RGBA)"""
    k = (r, color, power)
    if k not in _glow:
        n = 2 * r
        y, x = np.mgrid[0:n, 0:n]
        d = np.sqrt((x - r + .5) ** 2 + (y - r + .5) ** 2) / r
        a = np.clip(1 - d, 0, 1) ** power
        arr = np.zeros((n, n, 4), np.uint8)
        arr[..., :3] = color; arr[..., 3] = (a * 255).astype(np.uint8)
        _glow[k] = Image.fromarray(arr, "RGBA")
    return _glow[k]

def paste(dst, sprite, cx, cy, alpha=1.0):
    if alpha <= 0: return
    s = sprite
    if alpha < 1:
        s = sprite.copy(); s.putalpha(sprite.getchannel("A").point(lambda v: int(v * alpha)))
    x, y = int(cx - s.width / 2), int(cy - s.height / 2)
    # 잘리는 영역 처리
    sx0, sy0 = max(0, -x), max(0, -y)
    sx1, sy1 = min(s.width, dst.width - x), min(s.height, dst.height - y)
    if sx1 <= sx0 or sy1 <= sy0: return
    if (sx0, sy0, sx1, sy1) != (0, 0, s.width, s.height):
        s = s.crop((sx0, sy0, sx1, sy1)); x += sx0; y += sy0
    dst.alpha_composite(s, (x, y))

# 연기 스프라이트: 흐린 노이즈 덩어리 몇 가지를 미리 만든다
def _make_smoke(seed, n=256, tone=(70, 72, 78)):
    rng = np.random.default_rng(seed)
    noise = Image.fromarray((rng.random((n // 8, n // 8)) * 255).astype(np.uint8), "L").resize((n, n), Image.BICUBIC)
    noise = noise.filter(ImageFilter.GaussianBlur(n / 18))
    y, x = np.mgrid[0:n, 0:n]
    d = np.sqrt((x - n / 2) ** 2 + (y - n / 2) ** 2) / (n / 2)
    a = np.clip(1 - d, 0, 1) ** 1.4 * (0.45 + 0.75 * np.asarray(noise) / 255)
    arr = np.zeros((n, n, 4), np.uint8)
    shade = (0.85 + 0.3 * np.asarray(noise) / 255)[..., None]
    arr[..., :3] = np.clip(np.array(tone)[None, None, :] * shade, 0, 255)
    arr[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")
SMOKE = [_make_smoke(s, tone=(48, 48, 52)) for s in range(6)]
SMOKE_LIGHT = [_make_smoke(s + 10, tone=(120, 118, 115)) for s in range(4)]
_sm = {}
def smoke(i, size, light=False):
    src = (SMOKE_LIGHT if light else SMOKE)[i % (4 if light else 6)]
    size = max(8, int(size) // 24 * 24 + 8)
    k = (i % 6, size, light)
    if k not in _sm:
        if len(_sm) > 240: _sm.clear()
        _sm[k] = src.resize((size, size), Image.BILINEAR)
    return _sm[k]

def flame(d_img, cx, cy, s, t, seed=0, k=1.0):
    """불꽃: 아래가 노랗고 위로 갈수록 붉은 빛 덩어리 여러 개"""
    rnd = random.Random(seed)
    for i in range(10):
        ph = rnd.random() * 6.28
        h = s * (0.5 + 0.5 * rnd.random())
        x = cx + rnd.uniform(-0.6, 0.6) * s + 0.12 * s * math.sin(t * 7 + ph)
        y = cy - h * (0.2 + 0.6 * ((t * 1.7 + ph) % 1))
        r = int(s * (0.22 + 0.25 * rnd.random()))
        col = (255, 200, 90) if i % 3 == 0 else ((250, 130, 40) if i % 3 == 1 else (220, 70, 30))
        paste(d_img, glow(max(4, r), col, 1.6), x, y, 0.85 * k)

# ---------------- 항공기 측면 (일반 도색, 기수 오른쪽) ----------------
A321_DOORS = {1: 0.875, 2: 0.635, 3: 0.335, 4: 0.185}
B777_DOORS = {1: 0.875, 2: 0.665, 3: 0.43, 4: 0.17}
def aircraft_side(L, night=True, tail=(28, 62, 92), doors=None, eng=1.0, win_col=None):
    S = 2  # 슈퍼샘플링
    Lp = L * S; h = 0.105 * Lp; y0 = 0.22 * Lp
    w, hh = int(Lp), int(0.36 * Lp)
    im = Image.new("RGBA", (w, hh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    P = lambda fx, dy: (fx * Lp, y0 + dy)
    body = [P(0.0, -0.30 * h), P(0.16, -h / 2), P(0.90, -h / 2), P(0.955, -0.38 * h), P(0.985, -0.12 * h),
            P(1.0, 0.08 * h), P(0.985, 0.30 * h), P(0.95, h / 2), P(0.13, h / 2), P(0.03, -0.05 * h), P(0.0, -0.22 * h)]
    vstab = [P(0.205, -h / 2 + 2), P(0.075, -h / 2 - 0.165 * Lp), P(0.035, -h / 2 - 0.165 * Lp), P(0.012, -0.30 * h)]
    hstab = [P(0.16, -0.02 * h), P(0.05, -0.15 * h), P(0.012, -0.17 * h), P(0.07, 0.05 * h)]
    wing = [P(0.36, 0.38 * h), P(0.60, 0.36 * h), P(0.70, 0.60 * h), P(0.43, 0.66 * h)]
    gy = y0 + h / 2 + 0.075 * Lp
    # 착륙장치
    for fx, n in ((0.47, 2), (0.875, 1)):
        x = fx * Lp
        d.rectangle([x - 0.004 * Lp, y0 + 0.3 * h, x + 0.004 * Lp, gy - 0.02 * Lp], fill=(70, 72, 76, 255))
        for k in range(n):
            wx = x + (k - (n - 1) / 2) * 0.026 * Lp
            r = 0.019 * Lp
            d.ellipse([wx - r, gy - 2 * r, wx + r, gy], fill=(22, 22, 24, 255))
            d.ellipse([wx - r * .45, gy - r * 1.45, wx + r * .45, gy - r * .55], fill=(90, 92, 96, 255))
    d.polygon(hstab, fill=(176, 181, 190, 255))
    # 엔진
    d.polygon([P(0.60, 0.45 * h), P(0.66, 0.45 * h), P(0.665, 0.65 * h), P(0.60, 0.65 * h)], fill=(170, 175, 182, 255))
    e0, e1 = y0 + 0.58 * h, y0 + 0.58 * h + 0.54 * h * eng
    d.rounded_rectangle([0.705 * Lp - 0.15 * Lp * eng, e0, 0.705 * Lp, e1], int(0.25 * h * eng), fill=(214, 217, 222, 255))
    d.ellipse([0.69 * Lp, e0 + 0.02 * h, 0.715 * Lp, e1 - 0.02 * h], fill=(30, 32, 36, 255))
    d.polygon(body, fill=(236, 238, 242, 255))
    d.polygon(vstab, fill=tail + (255,))
    d.polygon(wing, fill=(138, 144, 154, 255))
    d.line([wing[0], wing[1]], fill=(190, 195, 202, 255), width=max(2, int(0.0015 * Lp)))
    # 음영: 위는 밝고 배는 어둡게 (몸체 마스크에만)
    mask = Image.new("L", (w, hh), 0); ImageDraw.Draw(mask).polygon(body, fill=255)
    a = np.zeros((hh, w), np.float32)
    ys = np.arange(hh)[:, None]
    a[:] = np.clip((ys - (y0 - h / 2)) / h, 0, 1) ** 1.6 * 150
    sh = Image.new("RGBA", (w, hh), (20, 24, 34, 0)); sh.putalpha(Image.fromarray(a.astype(np.uint8)).point(lambda v: v).resize((w, hh)))
    sh.putalpha(Image.fromarray(np.minimum(a, np.asarray(mask, np.float32) * 150 / 255).astype(np.uint8)))
    im.alpha_composite(sh)
    d = ImageDraw.Draw(im)
    # 객실 창문 (밤에는 따뜻한 빛)
    win = win_col or ((255, 214, 150, 255) if night else (52, 62, 80, 255))
    doors_fx = list((doors or A321_DOORS).values())
    fx = 0.19
    while fx < 0.86:
        if all(abs(fx - df) > 0.016 for df in doors_fx):
            x = fx * Lp; y = y0 - 0.14 * h
            d.rounded_rectangle([x - 0.0028 * Lp, y - 0.0045 * Lp, x + 0.0028 * Lp, y + 0.0045 * Lp], int(0.002 * Lp), fill=win)
        fx += 0.0112
    # 문 윤곽
    for df in doors_fx:
        x = df * Lp
        d.rounded_rectangle([x - 0.0085 * Lp, y0 - 0.33 * h, x + 0.0085 * Lp, y0 + 0.36 * h], int(0.004 * Lp),
                            outline=(150, 155, 165, 255), width=max(2, int(0.0012 * Lp)))
    # 조종석 창
    d.polygon([P(0.952, -0.33 * h), P(0.972, -0.19 * h), P(0.94, -0.17 * h), P(0.928, -0.29 * h)], fill=(26, 30, 40, 255))
    # 동체 위 윤곽 하이라이트
    d.line([P(0.17, -h / 2 + 3), P(0.9, -h / 2 + 3)], fill=(255, 255, 255, 120), width=max(2, int(0.002 * Lp)))
    return im.resize((L, int(hh / S)), Image.LANCZOS)

def door_point(x0, top, L, n, flip=True, doors=None):
    """월드 좌표의 문 아래(문턱) 위치"""
    fx = (doors or A321_DOORS)[n]
    x = x0 + ((1 - fx) if flip else fx) * L
    y = top + 0.22 * L + 0.105 * L * 0.36
    return x, y

# ---------------- 밤 계류장 ----------------
def apron_world(seed=3):
    rng = random.Random(seed)
    img = vgrad(WW, WH, (8, 12, 22), (24, 28, 38)).convert("RGBA")
    d = ImageDraw.Draw(img)
    hz = 930
    d.rectangle([0, hz, WW, WH], fill=(22, 24, 28, 255))
    ground = vgrad(WW, WH - hz, (30, 32, 36), (14, 15, 18)).convert("RGBA")
    img.alpha_composite(ground, (0, hz))
    # 멀리 보이는 터미널·도시 불빛
    lights = Image.new("RGBA", (WW, WH), (0, 0, 0, 0)); ld = ImageDraw.Draw(lights)
    for i in range(420):
        x = rng.uniform(0, WW); y = hz - rng.uniform(0, 26) ** 1.2
        c = rng.choice([(255, 200, 130), (255, 230, 190), (200, 220, 255), (255, 170, 90)])
        r = rng.uniform(1.2, 3.2)
        ld.ellipse([x - r, y - r, x + r, y + r], fill=c + (rng.randint(120, 230),))
    ld.rectangle([600, hz - 60, 1500, hz], fill=(30, 34, 44, 255))         # 터미널 건물 실루엣
    ld.rectangle([1500, hz - 34, 2300, hz], fill=(26, 30, 38, 255))
    for x in range(620, 1490, 22): ld.rectangle([x, hz - 46, x + 12, hz - 36], fill=(255, 214, 150, 140))
    img.alpha_composite(lights.filter(ImageFilter.GaussianBlur(0.8)))
    img.alpha_composite(lights.filter(ImageFilter.GaussianBlur(6)))
    # 투광등 기둥과 바닥의 빛 웅덩이
    for x in (300, 1650, 3000):
        d = ImageDraw.Draw(img)
        d.rectangle([x - 5, 520, x + 5, 1300], fill=(40, 42, 48, 255))
        d.rectangle([x - 40, 505, x + 40, 530], fill=(70, 72, 80, 255))
        paste(img, glow(160, (255, 220, 160), 2.6), x, 520, 0.9)
        paste(img, glow(60, (255, 245, 220), 1.4), x, 520, 1.0)
        pool = Image.new("RGBA", (1800, 800), (0, 0, 0, 0))
        ImageDraw.Draw(pool).ellipse([250, 250, 1550, 550], fill=(255, 205, 140, 55))
        pool = pool.filter(ImageFilter.GaussianBlur(110))
        paste(img, pool, x, 1420)
    # 지상 유도선
    d = ImageDraw.Draw(img)
    lines = Image.new("RGBA", (WW, WH), (0, 0, 0, 0)); dl = ImageDraw.Draw(lines)
    dl.line([(-200, 1760), (WW + 200, 1640)], fill=(170, 140, 60, 70), width=7)
    dl.line([(0, 1430), (WW, 1415)], fill=(170, 140, 60, 60), width=5)
    img.alpha_composite(lines.filter(ImageFilter.GaussianBlur(1.5)))
    return img

AC_L, AC_X0 = 2300, 450
def place_aircraft(world, night=True):
    ac = aircraft_side(AC_L, night).transpose(Image.FLIP_LEFT_RIGHT)
    gy_local = 0.22 * AC_L + 0.105 * AC_L / 2 + 0.075 * AC_L
    top = int(1330 - gy_local)
    sh = Image.new("RGBA", (AC_L + 400, 220), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([150, 60, AC_L + 250, 160], fill=(0, 0, 0, 170))
    world.alpha_composite(sh.filter(ImageFilter.GaussianBlur(40)), (AC_X0 - 200, 1240))
    refl = ac.transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(10))
    ra = np.asarray(refl.getchannel("A"), np.float32)
    ra *= np.linspace(0.13, 0.0, refl.height)[:, None]
    refl.putalpha(Image.fromarray(ra.astype(np.uint8)))
    world.alpha_composite(refl, (AC_X0, int(1330 + (1330 - top - ac.height) - 0)) if False else (AC_X0, 1330 - 30))
    world.alpha_composite(ac, (AC_X0, top))
    return top

# ---------------- 객실 원근 (승무원 자리에서 뒤쪽을 봄) ----------------
VP = (1600, 760); FOC = 1250
def proj(x, y, z): return (VP[0] + FOC * x / z, VP[1] - FOC * y / z)

def cabin_world(dim=1.0, day=False):
    img = vgrad(WW, WH, (52, 48, 44), (26, 24, 24)).convert("RGBA")
    d = ImageDraw.Draw(img)
    Z0, Z1 = 1.2, 30
    def quad(p, fill): d.polygon([proj(*q) for q in p], fill=fill)
    # 천장, 바닥, 벽 (먼 곳부터)
    quad([(-1.0, .62, Z0), (1.0, .62, Z0), (1.0, .62, Z1), (-1.0, .62, Z1)], (88, 84, 78, 255))
    quad([(-0.35, -1.6, Z0), (0.35, -1.6, Z0), (0.35, -1.6, Z1), (-0.35, -1.6, Z1)], (58, 46, 50, 255))   # 통로 카펫
    quad([(-1.9, -1.6, Z0), (1.9, -1.6, Z0), (1.9, -1.6, Z1), (-1.9, -1.6, Z1)], (40, 34, 38, 255))   # 좌석 쪽 바닥
    for s in (-1, 1):
        zs = np.linspace(Z0, Z1, 40)
        for i in range(len(zs) - 1):   # 벽: 위는 밝고 아래·먼 곳은 어둡게
            k = i / len(zs)
            for (ya, yb, c) in ((-1.6, -0.6, 70), (-0.6, .2, 122)):
                col = int(c * (1 - 0.35 * k))
                quad([(s * 1.9, ya, zs[i]), (s * 1.9, yb, zs[i]), (s * 1.9, yb, zs[i + 1]), (s * 1.9, ya, zs[i + 1])], (col, col - 4, col - 10, 255))
    quad([(-1.9, -1.6, Z1), (1.9, -1.6, Z1), (1.9, .62, Z1), (-1.9, .62, Z1)], (140, 134, 124, 255))     # 뒤쪽 갤리 벽
    # 창문
    for s in (-1, 1):
        z = Z1 - 0.4
        while z > Z0 + 0.3:
            quad([(s * 1.89, -.35, z), (s * 1.89, -.05, z), (s * 1.89, -.05, z - .22), (s * 1.89, -.35, z - .22)], (196, 214, 232, 255) if day else (20, 24, 34, 255))
            if not day: quad([(s * 1.89, -.12, z), (s * 1.89, -.05, z), (s * 1.89, -.05, z - .22), (s * 1.89, -.12, z - .22)], (150, 146, 138, 255))   # 반쯤 내린 창 가리개
            z -= 0.8
    # 선반(오버헤드빈): 아래면·앞면, 줄마다 이음선
    for s in (-1, 1):
        quad([(s * 1.9, .2, Z0), (s * 1.12, .2, Z0), (s * 1.12, .2, Z1), (s * 1.9, .2, Z1)], (150, 144, 134, 255))
        quad([(s * 1.12, .2, Z0), (s * 1.02, .58, Z0), (s * 1.02, .58, Z1), (s * 1.12, .2, Z1)], (196, 190, 178, 255))
        z = Z1
        while z > Z0:
            a, b = proj(s * 1.12, .2, z), proj(s * 1.02, .58, z)
            d.line([a, b], fill=(120, 114, 104, 255), width=max(1, int(18 / z)))
            z -= 1.6
    # 천장 간접조명 (선반 위 가장자리)
    for s in (-1, 1):
        pts = [proj(s * 1.0, .6, z) for z in np.linspace(Z0, Z1, 60)]
        d.line(pts, fill=(255, 226, 180, 255), width=6)
    img = Image.alpha_composite(img, img.filter(ImageFilter.GaussianBlur(14)).point(lambda v: v // 3))
    d = ImageDraw.Draw(img)
    # 선반 아래 승객 서비스 유닛 불빛
    for sd in (-1, 1):
        z = 26.0
        while z > Z0 + .5:
            px, py = proj(sd * 1.35, .2, z); r = max(1, 30 / z)
            d.ellipse([px - r, py - r * .5, px + r, py + r * .5], fill=(255, 236, 200, 255))
            z -= 0.82
    # 좌석과 승객 (먼 줄부터, 멀수록 공기 색으로 흐려짐)
    FOG = (92, 86, 80)
    def fog(c, k): return tuple(int(lerp(c[i], FOG[i], k)) for i in range(3)) + (255,)
    rnd = random.Random(7)
    CLOTH = [(58, 62, 74), (92, 80, 70), (40, 44, 52), (110, 104, 96), (70, 56, 60), (52, 66, 70), (124, 120, 116)]
    z = 25.5
    while z > 2.5:
        k = clamp01((z - 2.5) / 22) * 0.75
        for sd in (-1, 1):
            for n in range(3):
                x0 = sd * (0.3 + n * 0.5); x1 = x0 + sd * 0.47
                xa, xb = min(x0, x1), max(x0, x1)
                rr = max(1, int(FOC * 0.06 / z))
                p1, p2 = proj(xa, -0.5, z), proj(xb, -1.28, z)
                d.rounded_rectangle([p1[0], p1[1], p2[0], p2[1]], rr, fill=fog((46, 60, 92), k))
                h1, h2 = proj(xa + .07, -0.5, z - .01), proj(xb - .07, -0.6, z - .01)
                d.rounded_rectangle([h1[0], h1[1], h2[0], h2[1]], max(1, rr // 2), fill=fog((168, 164, 156), k))
                if rnd.random() < 0.82:
                    cx = (xa + xb) / 2 + rnd.uniform(-.04, .04); zz = z - .3
                    hpx = FOC * 0.9 / zz
                    sp = passenger_fog(rnd.randrange(10), hpx, k)
                    tx, ty = proj(cx, -0.2, zz)
                    img.alpha_composite(sp, (int(tx - sp.width / 2), int(ty))) if 0 <= ty < WH else None
                    d = ImageDraw.Draw(img)
            ax1, ay1 = proj(sd * 1.82, -0.95, z - .3)
        z -= 0.82
    img = img.filter(ImageFilter.GaussianBlur(1.1))
    # 조명: 천장 가운데가 밝고 아래·가장자리로 갈수록 어둡게
    yy, xx = np.mgrid[0:WH, 0:WW]
    m = 1.08 - 0.55 * np.clip(((xx - VP[0]) / (WW * .62)) ** 2 + ((yy - 500) / (WH * .95)) ** 2, 0, 1)
    arr = np.asarray(img, np.float32); arr[..., :3] *= m[..., None]
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(img)
    # 통로 바닥 비상유도등 자리(꺼짐)
    if dim < 1:
        img = Image.blend(Image.new("RGBA", img.size, (0, 0, 0, 255)), img, dim)
    return img

def bin_point(side=1, z=9.0):
    """연기가 나는 선반 위치(화면): 뒤를 보고 있으므로 항공기 왼쪽은 화면 오른쪽(side=1)"""
    return proj(side * 1.08, .35, z)

def person_silhouette(d, x, y, h, col=(14, 14, 16, 255), lean=0.0):
    """서 있는 사람 실루엣: (x,y)=발 위치, h=키(px)"""
    hw = h * 0.13
    d.ellipse([x - h * .07 + lean * h * .1, y - h, x + h * .07 + lean * h * .1, y - h * .84], fill=col)
    d.rounded_rectangle([x - hw + lean * h * .06, y - h * .84, x + hw + lean * h * .06, y - h * .42], int(hw * .6), fill=col)
    d.polygon([(x - hw * .8, y - h * .45), (x + hw * .8, y - h * .45), (x + hw * .5, y), (x - hw * .5, y)], fill=col)

# ---------------- 카메라 ----------------
def crop_world(world, fmt, cx, cy, cw):
    W, H = FMT[fmt]
    ch = cw * H / W
    if ch > WH: ch = WH; cw = ch * W / H
    if cw > WW: cw = WW; ch = cw * H / W
    x0 = min(max(cx - cw / 2, 0), WW - cw); y0 = min(max(cy - ch / 2, 0), WH - ch)
    return world.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR), (x0, y0, cw / W)

# ---------------- 마무리 질감 ----------------
_vig = {}
def vignette(W, H):
    if (W, H) not in _vig:
        y, x = np.mgrid[0:H, 0:W]
        d = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
        _vig[(W, H)] = (1 - 0.42 * np.clip(d - 0.45, 0, 1) ** 1.5)[..., None].astype(np.float32)
    return _vig[(W, H)]
_rng = np.random.default_rng(1)
_gr = {}
def _grain(W, H):
    """고정된 필름 질감(매 프레임 같은 무늬라 영상 용량이 커지지 않는다)"""
    if (W, H) not in _gr:
        g = _rng.normal(0, 4.0 / 255.0, (H // 2, W // 2, 1)).astype(np.float32)
        _gr[(W, H)] = np.repeat(np.repeat(g, 2, 0), 2, 1)
    return _gr[(W, H)]
def grade(img, warm=0.0, grain=5.0):
    a = np.asarray(img.convert("RGB"), np.float32) / 255.0
    lum = a.mean(axis=2, keepdims=True)
    a = lum + (a - lum) * 0.82                       # 채도 낮춤
    a = a * np.array([1.0 + 0.04 * warm, 1.0, 1.0 - 0.05 * warm])        # 따뜻함
    a = a + (1 - lum) * np.array([-0.012, 0.004, 0.022]) * 1.0          # 어두운 곳은 푸르게
    a = np.clip((a - 0.5) * 1.06 + 0.5, 0, 1)                           # 대비
    a *= vignette(img.width, img.height)
    W, H = img.width, img.height
    a = np.clip(a + _grain(W, H) * (grain / 5.0), 0, 1)
    return Image.fromarray((a * 255).astype(np.uint8), "RGB")

# ---------------- 자막 ----------------
AMBER = (232, 176, 84)
def lower_third(img, fmt, stamp=None, sub=None, a_stamp=0.0, a_sub=0.0):
    W, H = img.size
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    if fmt == "p":
        x, ys, yb, fs_s, fs_b, wrap = 90, 1470, 1530, 32, 46, 900
    else:
        x, ys, yb, fs_s, fs_b, wrap = 120, 840, 896, 28, 42, 1400
    if sub and a_sub > 0:   # 아래쪽을 살짝 어둡게 해서 글자가 잘 보이게
        band = np.zeros((H, W), np.float32)
        y0 = ys - 80
        band[y0:, :] = np.linspace(0, 150, H - y0)[:, None] * a_sub
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); sh.putalpha(Image.fromarray(band.astype(np.uint8)))
        img.alpha_composite(sh)
    if stamp and a_stamp > 0:
        d.rectangle([x, ys - 18, x + 6, ys + 18], fill=AMBER + (int(255 * a_stamp),))
        d.text((x + 22, ys), stamp, font=font("sans", "Medium", fs_s), fill=(236, 226, 206, int(255 * a_stamp)), anchor="lm")
    if sub and a_sub > 0:
        f = font("sans", "Medium", fs_b)
        lines = []
        for para in sub.split("\n"):
            line = ""
            for w_ in para.split(" "):
                c = (line + " " + w_).strip()
                if f.getlength(c) <= wrap or not line: line = c
                else: lines.append(line); line = w_
            lines.append(line)
        for i, ln in enumerate(lines):
            y = yb + i * int(fs_b * 1.45)
            d.text((x + 2, y + 3), ln, font=f, fill=(0, 0, 0, int(160 * a_sub)), anchor="la")
            d.text((x, y), ln, font=f, fill=(250, 248, 244, int(255 * a_sub)), anchor="la")
    img.alpha_composite(lay)

def footer(img, fmt, s):
    W, H = img.size
    d = ImageDraw.Draw(img)
    d.text((W / 2, H - (60 if fmt == "p" else 34)), s, font=font("sans", "Regular", 24 if fmt == "p" else 22),
           fill=(170, 168, 162, 200), anchor="mm")

def title_card(img, fmt, lines, alpha=1.0):
    """검은 바탕 위 다큐 타이틀: [(글, 종류, 크기, 색), ...] 가운데 정렬"""
    W, H = img.size
    d = ImageDraw.Draw(img)
    total = sum(int(sz * 1.5) for _, _, sz, _ in lines)
    y = H / 2 - total / 2
    for s, kind, sz, col in lines:
        sc = sz if fmt == "p" else int(sz * 0.92)
        f = font("serif" if kind == "serif" else "sans", "Bold" if kind in ("serif", "bold") else "Regular", sc)
        d.multiline_text((W / 2, y + sc * 0.75), s, font=f, fill=col + (int(255 * alpha),), anchor="mm", align="center", spacing=int(sc * .4))
        y += int(sz * 1.5) * (s.count("\n") + 1)

# ---------------- 출력 ----------------
class Writer:
    def __init__(self, outs):
        self.p = {}
        for fmt, path in outs.items():
            W, H = FMT[fmt]
            self.p[fmt] = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                                            "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path], stdin=subprocess.PIPE)
    def write(self, fmt, img): self.p[fmt].stdin.write(img.convert("RGB").tobytes())
    def close(self):
        for p in self.p.values(): p.stdin.close(); p.wait()

# ---------------- 사실적인 승객 (앉은 상반신, 정면) ----------------
def _passenger_sprite(seed):
    """그림자·윤곽광이 있는 앉은 승객 상반신 (RGBA, 높이 520px 기준). 얼굴 생김새는 그리지 않고 음영만."""
    rnd = random.Random(seed)
    W_, H_ = 360, 520
    im = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    cloth = rnd.choice([(58, 62, 74), (92, 82, 72), (44, 48, 56), (118, 112, 104), (76, 60, 62), (54, 70, 74), (138, 134, 126), (30, 32, 36)])
    skin = rnd.choice([(170, 128, 102), (196, 154, 126), (140, 102, 82), (184, 140, 112)])
    hair = rnd.choice([(28, 22, 20), (40, 30, 24), (60, 46, 36), (22, 20, 20), (96, 92, 88)])
    style = rnd.choice(["short", "short", "long", "bob", "bald"])
    cx = W_ / 2 + rnd.uniform(-8, 8)
    def shaded(shape_fn, base, top_light=0.25, bot_dark=0.45, y0=0, y1=H_):
        m = Image.new("L", (W_, H_), 0); shape_fn(ImageDraw.Draw(m))
        g = np.linspace(1 + top_light, 1 - bot_dark, y1 - y0)
        col = np.zeros((H_, W_, 3), np.float32); col[:] = base
        f = np.ones(H_, np.float32); f[y0:y1] = g; f[y1:] = g[-1]
        col *= f[:, None, None]
        lay = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB").convert("RGBA"); lay.putalpha(m)
        im.alpha_composite(lay)
    # 몸통·어깨 (둥근 어깨선)
    sw = rnd.uniform(120, 138)
    hw, hh = rnd.uniform(54, 60), rnd.uniform(70, 76)
    hy = 205
    if style in ("long", "bob"):   # 머리 뒤로 내려오는 긴 머리
        hm0 = Image.new("L", (W_, H_), 0); hd0 = ImageDraw.Draw(hm0)
        ln = 1.6 if style == "long" else 0.9
        hd0.rounded_rectangle([cx - hw - 12, hy - hh * .6, cx + hw + 12, hy + hh * ln], 40, fill=255)
        hl0 = Image.new("RGBA", (W_, H_), hair + (255,)); hl0.putalpha(hm0.filter(ImageFilter.GaussianBlur(3)))
        im.alpha_composite(hl0)
    def torso(d):
        d.chord([cx - sw, 285, cx + sw, 445], 180, 360, fill=255)
        d.polygon([(cx - sw, 365), (cx + sw, 365), (cx + sw - 14, H_), (cx - sw + 14, H_)], fill=255)
    shaded(torso, cloth, 0.18, 0.5, 285, H_)
    # 목 (짧고 굵게)
    shaded(lambda d: d.rounded_rectangle([cx - 34, hy + hh * .55, cx + 34, 320], 22, fill=255), tuple(int(c * .78) for c in skin), 0.0, 0.3, int(hy + hh * .55), 320)
    # 옷깃
    d = ImageDraw.Draw(im)
    d.polygon([(cx - 38, 300), (cx, 338), (cx + 38, 300), (cx + 24, 294), (cx, 318), (cx - 24, 294)], fill=tuple(int(c * 1.12) for c in cloth) + (255,))
    shaded(lambda d: d.ellipse([cx - hw, hy - hh, cx + hw, hy + hh], fill=255), skin, 0.12, 0.35, int(hy - hh), int(hy + hh))
    # 얼굴 음영: 눈두덩·코 아래 그림자 (윤곽 없이 아주 옅게)
    sh = Image.new("RGBA", (W_, H_), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    sd.ellipse([cx - hw * .75, hy - 10, cx + hw * .75, hy + 14], fill=(40, 24, 20, 60))
    sd.ellipse([cx - 10, hy + 28, cx + 10, hy + 42], fill=(40, 24, 20, 30))
    sd.ellipse([cx - hw, hy + hh * .35, cx + hw, hy + hh * 1.1], fill=(30, 20, 18, 40))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)))
    # 머리카락
    hm = Image.new("L", (W_, H_), 0); hd = ImageDraw.Draw(hm)
    if style != "bald":
        hd.chord([cx - hw - 6, hy - hh - 8, cx + hw + 6, hy + hh * .35], 180, 360, fill=255)
        hd.ellipse([cx - hw - 6, hy - hh - 8, cx + hw + 6, hy - hh * .1], fill=255)
        if style in ("long", "bob"):
            hd.rounded_rectangle([cx - hw - 8, hy - hh * .4, cx - hw + 14, hy + hh * .5], 12, fill=255)
            hd.rounded_rectangle([cx + hw - 14, hy - hh * .4, cx + hw + 8, hy + hh * .5], 12, fill=255)
        hl = Image.new("RGBA", (W_, H_), hair + (255,)); hl.putalpha(hm.filter(ImageFilter.GaussianBlur(1.5)))
        im.alpha_composite(hl)
    # 윤곽광 (뒤쪽 조명이 어깨·머리 가장자리를 비춤)
    a = np.asarray(im.getchannel("A"), np.float32)
    edge = np.asarray(im.getchannel("A").filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(2)), np.float32)
    top = np.clip(1.2 - np.arange(H_) / H_ * 1.6, 0, 1)[:, None]
    rim = np.clip(edge * top * 1.6, 0, 255) * (a > 0)
    rl = Image.new("RGBA", (W_, H_), (255, 226, 186, 0)); rl.putalpha(Image.fromarray(rim.astype(np.uint8)))
    im.alpha_composite(rl)
    return im.filter(ImageFilter.GaussianBlur(1.0))

PASSENGERS = [_passenger_sprite(s) for s in range(10)]
_pf = {}
def passenger_fog(i, h, k, fogc=(92, 86, 80)):
    """멀수록 공기 색으로 흐려진 승객"""
    h = max(6, int(h)); kq = round(k * 10) / 10
    key = (i % 10, h, kq)
    if key not in _pf:
        if len(_pf) > 600: _pf.clear()
        src = PASSENGERS[i % 10]
        im = src.resize((max(2, int(src.width * h / src.height)), h), Image.LANCZOS)
        if kq > 0:
            arr = np.asarray(im, np.float32)
            arr[..., :3] = arr[..., :3] * (1 - kq) + np.array(fogc) * kq
            im = Image.fromarray(arr.astype(np.uint8), "RGBA")
        _pf[key] = im
    return _pf[key]
_ps = {}
def passenger(i, h):
    """높이 h(px)로 줄인 승객 스프라이트"""
    h = max(6, int(h))
    k = (i % 10, h)
    if k not in _ps:
        if len(_ps) > 400: _ps.clear()
        src = PASSENGERS[i % 10]
        _ps[k] = src.resize((max(2, int(src.width * h / src.height)), h), Image.LANCZOS)
    return _ps[k]

def _limb(d, p, q, w, col):
    d.line([p, q], fill=col, width=max(2, int(w)))
    for (x, y) in (p, q): d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=col)

def slider_silhouette(d, x, y, s, ang, col=(18, 17, 18, 255), rim=None):
    """슬라이드를 앉아서 내려가는 자세 (측면). (x,y)=엉덩이, s=크기, ang=내려가는 방향(라디안).
    다리 두 개는 슬라이드를 따라 앞으로 쭉, 상체는 곧게, 두 팔은 앞으로 쭉 뻗는다.
    먼 쪽 다리·팔은 조금 어둡고 살짝 위로 어긋나게 그려 두 개로 보이게 한다."""
    dx, dy = math.cos(ang), math.sin(ang)
    far = tuple(int(c * 0.62) for c in col[:3]) + (col[3],)
    H = (x, y)
    def leg(off_u, off_f, c, w):
        hip = (H[0] + dx * off_f * s, H[1] - off_u * s)
        foot = (hip[0] + dx * 0.86 * s, hip[1] + dy * 0.86 * s)
        _limb(d, hip, foot, w * s, c)
        # 신발: 발끝이 위로
        fx, fy = foot
        d.ellipse([fx - 0.06 * s, fy - 0.1 * s, fx + 0.06 * s, fy + 0.02 * s], fill=c)
        return foot
    sh = (x + dx * 0.07 * s, y - 0.52 * s)
    head = (sh[0] + dx * 0.04 * s, sh[1] - 0.2 * s)
    def arm(off_u, c, w):
        a0 = (sh[0], sh[1] - off_u * s)
        hand = (a0[0] + dx * 0.56 * s, a0[1] + 0.07 * s)
        _limb(d, a0, hand, w * s, c)
        return a0, hand
    # 먼 쪽 다리·팔 (뒤에 깔리게 먼저)
    leg(0.11, 0.05, far, 0.12)
    arm(0.09, far, 0.085)
    # 몸통
    _limb(d, (H[0], H[1] - 0.04 * s), sh, 0.3 * s, col)
    _limb(d, (sh[0] - dx * 0.04 * s, sh[1] + 0.02 * s), (sh[0] + dx * 0.06 * s, sh[1] + 0.02 * s), 0.3 * s, col)
    # 가까운 쪽 다리·팔
    foot = leg(0.0, 0.0, col, 0.13)
    a0, hand = arm(0.0, col, 0.09)
    r = 0.1 * s
    d.ellipse([head[0] - r * .9, head[1] - r, head[0] + r * .9, head[1] + r], fill=col)
    if rim:
        w = max(2, int(0.025 * s))
        d.arc([head[0] - r * .9, head[1] - r, head[0] + r * .9, head[1] + r], 200, 330, fill=rim, width=w)
        d.line([(a0[0], a0[1] - 0.045 * s), (hand[0], hand[1] - 0.045 * s)], fill=rim, width=w)
        d.line([(H[0], H[1] - 0.065 * s), (foot[0], foot[1] - 0.065 * s)], fill=rim, width=w)

# ---------------- 서 있는·걷는 사람 (전신, 정면/뒷모습, 걸음 주기) ----------------
SKINS = [(170, 128, 102), (196, 154, 126), (140, 102, 82), (184, 140, 112)]
HAIRS = [(28, 22, 20), (40, 30, 24), (60, 46, 36), (22, 20, 20), (96, 92, 88)]
CLOTHES = [(58, 62, 74), (92, 82, 72), (44, 48, 56), (118, 112, 104), (76, 60, 62), (54, 70, 74), (138, 134, 126), (150, 60, 50), (60, 90, 120)]
PANTS = [(40, 42, 50), (54, 50, 46), (30, 32, 36), (70, 74, 84), (90, 84, 74)]
NAVY, SCARF = (30, 38, 66), (186, 62, 58)
NPH = 8   # 걸음 주기 단계 수

def _person_sprite(seed, back=False, phase=0.0, walking=True, crew=False):
    """phase 0~1: 한 걸음 주기. 정면·뒷모습에서 걷는 모습 = 발이 번갈아 들리고, 팔이 반대로 흔들리고,
    몸이 위아래·좌우로 조금 흔들린다."""
    rnd = random.Random(seed)
    W_, H_ = 300, 920
    im = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    skin, hair = rnd.choice(SKINS), rnd.choice(HAIRS)
    cloth, pants = (NAVY, NAVY) if crew else (rnd.choice(CLOTHES), rnd.choice(PANTS))
    if crew: hair = (30, 24, 22)
    ang = 2 * math.pi * phase
    lift_l = 58 * max(0.0, math.sin(ang)) if walking else 0
    lift_r = 58 * max(0.0, -math.sin(ang)) if walking else 0
    bob = (10 * abs(math.sin(ang)) - 5) if walking else 0      # 다리가 벌어질 때 몸이 조금 낮아짐
    sway = 7 * math.sin(ang) if walking else 0
    arm_l = 26 * max(0.0, -math.sin(ang)) if walking else 0   # 팔은 다리와 반대로
    arm_r = 26 * max(0.0, math.sin(ang)) if walking else 0
    cx = W_ / 2 + sway
    by = 20 + bob                                               # 상체 기준 높이
    def grad_fill(shape, base, y0, y1, top=0.2, bot=0.45):
        m = Image.new("L", (W_, H_), 0); shape(ImageDraw.Draw(m))
        y0, y1 = int(max(0, y0)), int(min(H_, y1))
        g = np.ones(H_, np.float32); g[y0:y1] = np.linspace(1 + top, 1 - bot, y1 - y0); g[y1:] = 1 - bot
        col = np.zeros((H_, W_, 3), np.float32); col[:] = base; col *= g[:, None, None]
        lay = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB").convert("RGBA"); lay.putalpha(m); im.alpha_composite(lay)
    # 다리: 들린 발은 짧아지고 무릎 쪽이 앞으로 나와 살짝 넓어 보임
    hip = by + 480
    legcol = (150, 120, 104) if crew else pants          # 승무원: 스타킹 다리
    def leg(dd, side, lift):
        x0 = cx + side * 28
        foot = 880 - lift
        dd.polygon([(x0 - 24, hip), (x0 + 24, hip), (x0 + side * 4 + 18 + lift * .15, foot), (x0 + side * 4 - 18 - lift * .15, foot)], fill=255)
    grad_fill(lambda dd: leg(dd, -1, lift_l), legcol, hip, 900, 0.1, 0.35)
    grad_fill(lambda dd: leg(dd, 1, lift_r), legcol, hip, 900, 0.1, 0.35)
    d = ImageDraw.Draw(im)
    for side, lift in ((-1, lift_l), (1, lift_r)):
        fx = cx + side * 32; fy = 880 - lift
        d.ellipse([fx - 30, fy - 14, fx + 30, fy + 22], fill=(22, 20, 20, 255))
    # 상체
    if crew:   # 치마 (무릎 위까지)
        grad_fill(lambda dd: dd.polygon([(cx - 64, by + 450), (cx + 64, by + 450), (cx + 74, by + 640), (cx - 74, by + 640)], fill=255), NAVY, by + 450, by + 640, 0.1, 0.4)
    def torso(dd):
        dd.chord([cx - 86, by + 175, cx + 86, by + 295], 180, 360, fill=255)
        dd.polygon([(cx - 86, by + 235), (cx + 86, by + 235), (cx + (66 if crew else 72), by + 500), (cx - (66 if crew else 72), by + 500)], fill=255)
    grad_fill(torso, cloth, by + 175, by + 500, 0.22, 0.4)
    if crew:
        d = ImageDraw.Draw(im)
        if not back: d.line([(cx, by + 250), (cx, by + 500)], fill=(20, 26, 48, 255), width=3)          # 재킷 여밈
        else: d.line([(cx, by + 420), (cx, by + 500)], fill=(20, 26, 48, 255), width=3)              # 뒤트임
        if not back:
            for k in range(3): d.ellipse([cx - 5, by + 300 + k * 60, cx + 5, by + 310 + k * 60], fill=(200, 180, 120, 255))
            d.polygon([(cx - 30, by + 200), (cx + 30, by + 200), (cx + 10, by + 250), (cx - 10, by + 250)], fill=SCARF + (255,))   # 스카프
            d.rectangle([cx + 30, by + 290, cx + 62, by + 300], fill=(220, 210, 180, 255))                                         # 명찰
        else:
            d.polygon([(cx - 22, by + 192), (cx + 22, by + 192), (cx, by + 214)], fill=SCARF + (255,))
    # 팔 (흔들림: 앞으로 나온 팔은 짧아 보임)
    def arm(dd, side, sw):
        x0 = cx + side * 80
        dd.polygon([(x0 - 14, by + 230), (x0 + 14, by + 230), (x0 + side * 14 + 12, by + 450 - sw), (x0 + side * 14 - 14, by + 450 - sw)], fill=255)
    grad_fill(lambda dd: arm(dd, -1, arm_l), tuple(int(c * .9) for c in cloth), by + 230, by + 460, 0.15, 0.35)
    grad_fill(lambda dd: arm(dd, 1, arm_r), tuple(int(c * .9) for c in cloth), by + 230, by + 460, 0.15, 0.35)
    d = ImageDraw.Draw(im)
    for side, sw in ((-1, arm_l), (1, arm_r)):
        hx = cx + side * 94; hy = by + 456 - sw
        d.ellipse([hx - 17, hy - 16, hx + 17, hy + 22], fill=skin + (255,))
    # 목·머리
    grad_fill(lambda dd: dd.rounded_rectangle([cx - 22, by + 138, cx + 22, by + 200], 14, fill=255), tuple(int(c * .8) for c in skin), by + 138, by + 200, 0, .3)
    hw, hh, hy = 42, 54, by + 98
    if back:
        grad_fill(lambda dd: dd.ellipse([cx - hw, hy - hh, cx + hw, hy + hh], fill=255), hair, hy - hh, hy + hh, 0.25, 0.2)
        if crew: grad_fill(lambda dd: dd.ellipse([cx - 22, hy - 6, cx + 22, hy + 36], fill=255), hair, hy - 6, hy + 36, 0.3, 0.1)   # 쪽진 머리
    else:
        grad_fill(lambda dd: dd.ellipse([cx - hw, hy - hh, cx + hw, hy + hh], fill=255), skin, hy - hh, hy + hh, 0.12, 0.35)
        hm = Image.new("L", (W_, H_), 0); hd = ImageDraw.Draw(hm)
        hd.chord([cx - hw - 5, hy - hh - 6, cx + hw + 5, hy + hh * .35], 180, 360, fill=255)
        hl = Image.new("RGBA", (W_, H_), hair + (255,)); hl.putalpha(hm.filter(ImageFilter.GaussianBlur(1.5))); im.alpha_composite(hl)
        sh = Image.new("RGBA", (W_, H_), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
        sd.ellipse([cx - hw * .75, hy - 6, cx + hw * .75, hy + 12], fill=(40, 24, 20, 55))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)))
    # 윤곽광
    a = np.asarray(im.getchannel("A"), np.float32)
    edge = np.asarray(im.getchannel("A").filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(2)), np.float32)
    top = np.clip(1.3 - np.arange(H_) / H_ * 1.5, 0, 1)[:, None]
    rl = Image.new("RGBA", (W_, H_), (255, 222, 180, 0)); rl.putalpha(Image.fromarray(np.clip(edge * top * 1.4 * (a > 0), 0, 255).astype(np.uint8)))
    im.alpha_composite(rl)
    return im.filter(ImageFilter.GaussianBlur(1.0))

_PS = {}
def _sprite(i, back, ph, walking, crew):
    k = (i % 8, back, ph, walking, crew)
    if k not in _PS:
        _PS[k] = _person_sprite(100 + (i % 8) * 3 + (50 if crew else 0), back, ph / NPH, walking, crew)
    return _PS[k]
_st = {}
def person_img(i, h, back=False, phase=0.0, walking=True, shade=1.0, crew=False):
    """phase: 걸음 주기(연속값). 같은 사람은 같은 i를 쓰면 옷이 유지된다."""
    ph = int(round((phase % 1.0) * NPH)) % NPH if walking else 0
    h = max(8, int(h)); sq = round(shade * 10) / 10
    key = (i % 8, back, ph, walking, crew, h, sq)
    if key not in _st:
        if len(_st) > 900: _st.clear()
        src = _sprite(i, back, ph, walking, crew)
        im = src.resize((max(2, int(src.width * h / src.height)), h), Image.LANCZOS)
        if sq < 1:
            arr = np.asarray(im, np.float32); arr[..., :3] *= sq; im = Image.fromarray(arr.astype(np.uint8), "RGBA")
        _st[key] = im
    return _st[key]

def put_person(img, x, y, h, i, back=False, phase=0.0, walking=True, shade=1.0, crew=False):
    """(x,y)=발 위치"""
    sp = person_img(i, h, back, phase, walking, shade, crew)
    paste(img, sp, x, y - sp.height / 2 + h * 0.02)

def put_standing(img, x, y, h, i, back=False, step=0, shade=1.0):   # 이전 이름 호환
    put_person(img, x, y, h, i, back, step * 0.5, True, shade)

# ---------------- 승무원 뒷모습 (소화기를 오른손에 들고 걷기) ----------------
def _crew_back_sprite(phase, walking=True):
    W_, H_ = 320, 920
    im = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    ang = 2 * math.pi * phase
    lift_l = 46 * max(0.0, math.sin(ang)) if walking else 0
    lift_r = 46 * max(0.0, -math.sin(ang)) if walking else 0
    bob = (8 * abs(math.sin(ang)) - 4) if walking else 0
    sway = 5 * math.sin(ang) if walking else 0
    arm_free = 22 * math.sin(ang) if walking else 0          # 왼팔(빈손)만 크게 흔들림
    arm_hold = 5 * math.sin(ang) if walking else 0           # 소화기 든 오른팔은 거의 고정
    cx = W_ / 2 - 12 + sway; by = 20 + bob
    hair, skin = (34, 26, 22), (176, 134, 108)
    def grad_fill(shape, base, y0, y1, top=0.2, bot=0.45):
        m = Image.new("L", (W_, H_), 0); shape(ImageDraw.Draw(m))
        y0, y1 = int(max(0, y0)), int(min(H_, y1))
        g = np.ones(H_, np.float32); g[y0:y1] = np.linspace(1 + top, 1 - bot, y1 - y0); g[y1:] = 1 - bot
        col = np.zeros((H_, W_, 3), np.float32); col[:] = base; col *= g[:, None, None]
        lay = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB").convert("RGBA"); lay.putalpha(m); im.alpha_composite(lay)
    # 다리 (스타킹, 종아리 곡선)
    stock = (138, 108, 92)
    for side, lift in ((-1, lift_l), (1, lift_r)):
        x0 = cx + side * 22
        def leg(dd, x0=x0, lift=lift, side=side):
            y_top, y_foot = by + 600, 872 - lift
            dd.polygon([(x0 - 19, y_top), (x0 + 19, y_top), (x0 + 22, y_top + 110), (x0 + 12, y_foot - 10),
                        (x0 - 10, y_foot - 10), (x0 - 20, y_top + 110)], fill=255)
        grad_fill(leg, stock, by + 600, 880, 0.15, 0.35)
        d = ImageDraw.Draw(im)
        fy = 872 - lift
        d.polygon([(x0 - 14, fy - 16), (x0 + 14, fy - 16), (x0 + 16, fy + 6), (x0 - 16, fy + 6)], fill=(18, 18, 20, 255))   # 구두 뒤축
        d.rectangle([x0 - 4, fy + 4, x0 + 4, fy + 16], fill=(18, 18, 20, 255))                                               # 낮은 굽
    # 치마 (H라인, 뒤트임)
    grad_fill(lambda dd: dd.polygon([(cx - 60, by + 440), (cx + 60, by + 440), (cx + 64, by + 615), (cx - 64, by + 615)], fill=255), NAVY, by + 440, by + 615, 0.1, 0.35)
    d = ImageDraw.Draw(im); d.line([(cx, by + 560), (cx, by + 615)], fill=(16, 20, 38, 255), width=4)
    # 재킷 (허리선이 들어간 실루엣, 뒷솔기)
    def jacket(dd):
        dd.chord([cx - 76, by + 170, cx + 76, by + 280], 180, 360, fill=255)
        dd.polygon([(cx - 76, by + 225), (cx + 76, by + 225), (cx + 58, by + 360), (cx + 66, by + 470), (cx - 66, by + 470), (cx - 58, by + 360)], fill=255)
    grad_fill(jacket, NAVY, by + 170, by + 470, 0.28, 0.35)
    d = ImageDraw.Draw(im)
    d.line([(cx, by + 200), (cx, by + 470)], fill=(18, 23, 44, 255), width=3)
    d.line([(cx - 58, by + 360), (cx + 58, by + 360)], fill=(22, 28, 52, 255), width=2)
    # 왼팔 (빈손, 흔들림)
    def larm(dd):
        sx, sy = cx - 70, by + 222
        hx, hy = cx - 86 + arm_free * 0.5, by + 450 - abs(arm_free) * 0.6
        dd.polygon([(sx - 14, sy), (sx + 12, sy), (hx + 12, hy), (hx - 12, hy)], fill=255)
    grad_fill(larm, tuple(int(c * .9) for c in NAVY), by + 220, by + 460, 0.2, 0.3)
    d = ImageDraw.Draw(im)
    hx, hy = cx - 86 + arm_free * 0.5, by + 452 - abs(arm_free) * 0.6
    d.ellipse([hx - 14, hy - 8, hx + 14, hy + 24], fill=skin + (255,))
    # 오른팔 + 소화기 (손잡이를 쥐고 몸 옆에 매달림)
    sx, sy = cx + 70, by + 222
    hx, hy = cx + 92 + arm_hold, by + 446
    grad_fill(lambda dd: dd.polygon([(sx - 12, sy), (sx + 14, sy), (hx + 12, hy), (hx - 12, hy)], fill=255), tuple(int(c * .9) for c in NAVY), by + 220, by + 460, 0.2, 0.3)
    d = ImageDraw.Draw(im)
    ex = hx + 6 + arm_hold * 0.6; ey = hy + 22                         # 손 아래로 소화기 몸통
    d.rounded_rectangle([ex - 7, hy - 4, ex + 16, hy + 10], 4, fill=(30, 30, 32, 255))             # 손잡이(레버)
    grad_fill(lambda dd: dd.rounded_rectangle([ex - 18, ey, ex + 18, ey + 190], 16, fill=255), (140, 30, 26), ey, ey + 190, 0.3, 0.45)
    d = ImageDraw.Draw(im)
    d.rectangle([ex - 18, ey + 66, ex + 18, ey + 100], fill=(176, 168, 150, 255))                  # 표시 라벨
    d.line([(ex + 12, hy + 8), (ex + 30, ey + 60), (ex + 22, ey + 120)], fill=(24, 24, 26, 255), width=5)   # 호스
    d.ellipse([hx - 14, hy - 12, hx + 14, hy + 16], fill=skin + (255,))                             # 손잡이를 쥔 손
    # 목·뒤통수·쪽진 머리
    grad_fill(lambda dd: dd.rounded_rectangle([cx - 18, by + 140, cx + 18, by + 196], 12, fill=255), tuple(int(c * .78) for c in skin), by + 140, by + 196, 0, .3)
    d = ImageDraw.Draw(im)
    d.polygon([(cx - 30, by + 186), (cx + 30, by + 186), (cx, by + 206)], fill=SCARF + (255,))     # 깃 사이로 보이는 스카프
    hw, hh, hy0 = 40, 50, by + 96
    grad_fill(lambda dd: dd.ellipse([cx - hw, hy0 - hh, cx + hw, hy0 + hh * 0.9], fill=255), hair, hy0 - hh, hy0 + hh, 0.3, 0.1)
    grad_fill(lambda dd: dd.ellipse([cx - 26, hy0 + 14, cx + 26, hy0 + 62], fill=255), (52, 40, 34), hy0 + 14, hy0 + 62, 0.45, 0.2)   # 쪽
    ImageDraw.Draw(im).arc([cx - 26, hy0 + 14, cx + 26, hy0 + 62], 0, 360, fill=(20, 16, 14, 255), width=3)
    d = ImageDraw.Draw(im)
    for k in range(4):   # 빗어 넘긴 머리결
        d.arc([cx - hw + 6 + k * 6, hy0 - hh + 4, cx + hw - 6 - k * 6, hy0 + hh * .6], 200, 340, fill=(60, 48, 40, 140), width=2)
    d.ellipse([cx - 44, hy0 + 2, cx - 36, hy0 + 18], fill=tuple(int(c * .8) for c in skin) + (255,))   # 귀
    d.ellipse([cx + 36, hy0 + 2, cx + 44, hy0 + 18], fill=tuple(int(c * .8) for c in skin) + (255,))
    # 윤곽광 (앞쪽 불빛이 오른쪽 가장자리를 비춤)
    a = np.asarray(im.getchannel("A"), np.float32)
    edge = np.asarray(im.getchannel("A").filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(2.5)), np.float32)
    right = np.clip((np.arange(W_) - W_ * 0.45) / (W_ * 0.4), 0, 1)[None, :]
    rl = Image.new("RGBA", (W_, H_), (255, 170, 100, 0)); rl.putalpha(Image.fromarray(np.clip(edge * right * 1.6 * (a > 0), 0, 255).astype(np.uint8)))
    im.alpha_composite(rl)
    return im.filter(ImageFilter.GaussianBlur(0.9))

_CB = {}
def put_crew_back(img, x, y, h, phase=0.0, walking=True, shade=1.0):
    ph = int(round((phase % 1.0) * NPH)) % NPH if walking else 0
    h = max(8, int(h)); sq = round(shade * 10) / 10
    key = (ph, walking, h, sq)
    if key not in _CB:
        if len(_CB) > 300: _CB.clear()
        srck = ("src", ph, walking)
        if srck not in _CB: _CB[srck] = _crew_back_sprite(ph / NPH, walking)
        src = _CB[srck]
        im = src.resize((max(2, int(src.width * h / src.height)), h), Image.LANCZOS)
        if sq < 1:
            arr = np.asarray(im, np.float32); arr[..., :3] *= sq; im = Image.fromarray(arr.astype(np.uint8), "RGBA")
        _CB[key] = im
    sp = _CB[key]
    paste(img, sp, x, y - sp.height / 2)
