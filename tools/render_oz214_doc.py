"""아시아나항공 214편 샌프란시스코 착륙 사고 - 다큐멘터리 재연 톤 (사례 #01 영상 v2)
세로(1080x1920)와 가로(1920x1080)를 한 번에 만든다. 공통 도구는 doclib.py.
사실 근거: NTSB 항공사고 보고서 AAR-14/01. 사망·부상 장면은 직접 보여 주지 않는다.
사용법: python3 render_oz214_doc.py 세로.mp4 가로.mp4 [--range a,b]   (--plan, --still 초,초)
"""
import math, random, sys
from PIL import Image, ImageDraw, ImageFilter
from doclib import *

FOOT = "재연 영상 · 실제 사고 영상 아님 · 출처 NTSB 항공사고 보고서 AAR-14/01"

def rot_paste(img, spr, cx, cy, deg, alpha=1.0):
    r = spr.rotate(deg, resample=Image.BICUBIC, expand=True)
    paste(img, r, cx, cy, alpha)

# ---------- 낮 바다와 방파제 ----------
SEAWALL_X, RWY_Y, WATER_Y = 1600, 1150, 1290
def bay_world():
    img = vgrad(WW, WH, (122, 148, 176), (206, 212, 216)).convert("RGBA")
    d = ImageDraw.Draw(img)
    hz = 880
    rnd = random.Random(2)
    pts = [(0, hz)]
    x = 0
    while x < WW:   # 멀리 보이는 언덕
        x += rnd.uniform(80, 220); pts.append((x, hz - rnd.uniform(10, 70)))
    pts += [(WW, hz), (WW, hz + 5), (0, hz + 5)]
    d.polygon(pts, fill=(140, 150, 162, 255))
    water = vgrad(WW, WH - hz, (108, 128, 142), (64, 80, 92)).convert("RGBA")
    img.alpha_composite(water, (0, hz))
    d = ImageDraw.Draw(img)
    for i in range(260):   # 잔물결
        y = hz + 10 + (rnd.random() ** 1.6) * (WH - hz - 10)
        x = rnd.uniform(0, WW); w = rnd.uniform(20, 90) * (0.5 + (y - hz) / 900)
        d.line([(x, y), (x + w, y)], fill=(170, 186, 198, rnd.randint(40, 110)), width=2)
    # 방파제와 활주로 (옆에서 본 모습: 수면 위 낮은 벽, 그 위가 활주로)
    d.polygon([(SEAWALL_X - 30, WATER_Y + 8), (SEAWALL_X, RWY_Y), (WW, RWY_Y), (WW, WH), (SEAWALL_X - 30, WH)], fill=(112, 108, 100, 255))
    rock = Image.new("RGBA", (WW, WH), (0, 0, 0, 0)); rd = ImageDraw.Draw(rock)
    for i in range(160):
        x = SEAWALL_X - 40 + rnd.uniform(-20, 40); y = rnd.uniform(RWY_Y + 10, WATER_Y + 20); r = rnd.uniform(8, 22)
        rd.ellipse([x - r, y - r * .7, x + r, y + r * .7], fill=(rnd.randint(80, 120),) * 3 + (255,))
    img.alpha_composite(rock)
    d = ImageDraw.Draw(img)
    d.rectangle([SEAWALL_X, RWY_Y - 6, WW, RWY_Y + 10], fill=(72, 72, 76, 255))
    for x in range(SEAWALL_X + 200, WW, 260): d.rectangle([x, RWY_Y - 6, x + 110, RWY_Y - 2], fill=(235, 235, 235, 255))
    d.rectangle([SEAWALL_X, RWY_Y + 10, WW, RWY_Y + 80], fill=(98, 104, 80, 255))         # 활주로 옆 풀밭
    # 물 위 접근등 기둥
    for x in range(400, SEAWALL_X, 140):
        d.rectangle([x - 4, RWY_Y - 26, x + 4, WATER_Y + 40], fill=(70, 70, 74, 255))
        d.ellipse([x - 9, RWY_Y - 36, x + 9, RWY_Y - 18], fill=(255, 230, 200, 255))
    return img

AC_S = 1500
AC777 = aircraft_side(AC_S, night=False, tail=(70, 74, 84), doors=B777_DOORS, eng=1.35)
SPLIT = int(0.215 * AC_S)
AC_TAIL = AC777.crop((0, 0, SPLIT, AC777.height)); AC_BODY = AC777.crop((SPLIT, 0, AC777.width, AC777.height))
def gear_off(L): return 0.3475 * L - AC777.height / 2      # 중심에서 바퀴 바닥까지

BAY = bay_world()

def dust(img, x, y, t, k, seed=0, rate=6, life=3.0, spread=(240, 140), up=200):
    n = int(t * rate)
    for i in range(max(0, n - int(rate * life)), n + 1):
        age = t - i / rate
        if age < 0: continue
        r = random.Random(seed * 1000 + i); u = min(1.0, age / life)
        px = x + r.uniform(-1, 1) * spread[0] * (0.3 + u)
        py = y - up * u + r.uniform(-1, 1) * spread[1] * 0.3
        paste(img, smoke(i, lerp(120, 520, u), light=True), px, py, alpha=k * 0.75 * (1 - u) ** 0.7)

# ---------- 객실 (낮) ----------
CABIN_DAY = cabin_world(dim=1.0, day=True)
CABIN_DUST = cabin_world(dim=0.86, day=True)

def window_quads(side, zfrom=1.6, zto=29.6):
    out = []; z = zto - 0.4
    while z > zfrom + 0.3:
        out.append([proj(side * 1.89, -.35, z), proj(side * 1.89, -.05, z), proj(side * 1.89, -.05, z - .22), proj(side * 1.89, -.35, z - .22)])
        z -= 0.8
    return out
WIN_L, WIN_R = window_quads(-1), window_quads(1)

def window_water(img, t, low=0.55):
    """창 아래쪽에 가까운 수면이 빠르게 흘러감"""
    d = ImageDraw.Draw(img)
    for q in WIN_L + WIN_R:
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = q
        ya = lerp(y1, y0, low); yb = lerp(y2, y3, low)
        d.polygon([(x0, y0), (x0, ya), (x3, yb), (x3, y3)], fill=(46, 72, 90, 255))
        for k in range(3):
            f = ((t * 2.2 + k / 3) % 1)
            xx = lerp(x0, x3, f); yy = lerp(lerp(ya, y0, .4), lerp(yb, y3, .4), f)
            d.line([(xx, yy), (xx + (x3 - x0) * 0.25, yy)], fill=(222, 232, 238, 200), width=3)

def window_fire(img, t, k):
    """오른쪽(화면 왼쪽) 창밖 불빛과 연기 — 날개·엔진 근처 창"""
    for i, q in enumerate(WIN_L):
        z = 29.2 - i * 0.8
        if not (7 < z < 14): continue
        cx = sum(p[0] for p in q) / 4; cy = sum(p[1] for p in q) / 4
        fl = 0.65 + 0.35 * math.sin(t * 11 + i * 1.7)
        paste(img, glow(max(10, int(900 / z)), (255, 130, 40), 1.4), cx, cy, k * fl)
        paste(img, glow(max(20, int(2600 / z)), (255, 110, 40), 2.4), cx, cy, k * 0.35)

def tint_haze(img, k, col=(150, 136, 116)):
    if k <= 0: return
    lay = Image.new("RGBA", (WW, WH), col + (int(120 * k),))
    img.alpha_composite(lay)

def debris(img):
    d = ImageDraw.Draw(img)
    for (x, z) in ((-1.4, 6.0), (1.3, 9.5), (-1.2, 13), (1.4, 4.2)):
        a, b = proj(x, .2, z), proj(x * 0.82, -.05, z - .3)
        c = proj(x * 0.62, .2, z - .5)
        d.polygon([a, b, c], fill=(176, 170, 158, 255))           # 떨어져 내려온 천장 패널

# ---------- 안쪽으로 부푼 슬라이드 ----------
def inflated_slide(img, k, pop=0.0):
    """2R 문(화면 왼쪽 앞)에서 객실 쪽으로 부풀어 오른 슬라이드: 길쭉한 공기 튜브 여러 겹"""
    if k <= 0: return
    s = k * (1 - pop)
    if s < 0.06: return
    tubes = [(-1.5, -1.35, 3.0, 0.95, .3, -14), (-1.3, -0.98, 3.1, 1.2, .28, -3), (-1.35, -0.6, 3.25, 0.85, .3, 11),
             (-1.55, -0.3, 3.0, 0.7, .26, -20), (-0.95, -1.1, 3.7, 0.75, .26, 5), (-1.1, -0.35, 3.5, 0.6, .24, 24)]
    for (x, y, z, rx, ry, rot) in sorted(tubes, key=lambda q: -q[2]):
        cx, cy = proj(x, y, z); w, h = max(6, FOC * rx * s / z), max(4, FOC * ry * (0.4 + 0.6 * s) / z)
        W_, H_ = int(2 * w) + 6, int(2 * h) + 6
        m = Image.new("L", (W_, H_), 0); ImageDraw.Draw(m).rounded_rectangle([3, 3, 2 * w, 2 * h], int(h), fill=255)
        g = np.linspace(1.15, 0.62, H_)[:, None, None]
        col = np.zeros((H_, W_, 3), np.float32); col[:] = (214, 166, 60); col *= g
        sp = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB").convert("RGBA"); sp.putalpha(m)
        sd = ImageDraw.Draw(sp)
        sd.line([(h, h * .45), (2 * w - h, h * .45)], fill=(250, 224, 150, 200), width=max(2, int(h * .12)))   # 윗면 반사
        sd.line([(h * .8, h * 1.15), (2 * w - h * .8, h * 1.15)], fill=(150, 110, 40, 140), width=max(1, int(h * .06)))   # 이음선
        rot_paste(img, sp, cx, cy, rot)

def door_frame_left(img, open_k):
    """2R 문틀(화면 왼쪽 벽, 가까운 곳) — 열리면 바깥 햇빛"""
    q = [proj(-1.9, -1.55, 3.6), proj(-1.9, .15, 3.6), proj(-1.9, .15, 2.6), proj(-1.9, -1.55, 2.6)]
    d = ImageDraw.Draw(img)
    d.polygon(q, fill=(150, 146, 136, 255), outline=(96, 92, 86, 255))
    if open_k > 0:
        d.polygon(q, fill=(int(lerp(150, 236, open_k)), int(lerp(146, 236, open_k)), int(lerp(136, 226, open_k)), 255))
    x, y = proj(-1.9, .32, 3.1); w = FOC * 0.16 / 3.1
    d.rectangle([x - w, y - w * .35, x + w, y + w * .35], fill=(70, 210, 120, 255))   # 비상구 표시등

# ---------- 바깥 탈출 장면 (낮, 꼬리 없는 기체, 기수 왼쪽 = 왼쪽 문이 보임) ----------
GROUND = 1330
def runway_world():
    img = vgrad(WW, WH, (130, 154, 180), (210, 214, 216)).convert("RGBA")
    d = ImageDraw.Draw(img)
    hz = 930
    d.rectangle([0, hz, WW, WH], fill=(96, 102, 84, 255))
    img.alpha_composite(vgrad(WW, WH - hz, (120, 124, 104), (78, 84, 66)).convert("RGBA"), (0, hz))
    d = ImageDraw.Draw(img)
    d.polygon([(0, 1180), (WW, 1160), (WW, 1520), (0, 1560)], fill=(84, 84, 88, 255))      # 활주로
    for x in range(100, WW, 300): d.polygon([(x, 1356), (x + 150, 1354), (x + 150, 1366), (x, 1368)], fill=(220, 220, 220, 255))
    rnd = random.Random(5)
    for i in range(60):   # 멀리 공항 건물
        x = rnd.uniform(0, WW); w = rnd.uniform(40, 160); h = rnd.uniform(10, 50)
        d.rectangle([x, hz - h, x + w, hz], fill=(150, 156, 164, 255))
    return img
RWY = runway_world()
L2 = 2300
AC_REST = aircraft_side(L2, night=False, tail=(70, 74, 84), doors=B777_DOORS, eng=1.35)
AC_REST = AC_REST.crop((int(0.215 * L2), 0, AC_REST.width, AC_REST.height)).transpose(Image.FLIP_LEFT_RIGHT)
REST_X0 = 420                       # 뒤집은 기체(꼬리 없음) 왼쪽 끝 = 기수
REST_TOP = int(GROUND - (0.22 * L2 + 0.105 * L2 / 2) - 18)   # 착륙장치 없이 배가 땅에 닿음
Y0R, HR = REST_TOP + 0.22 * L2, 0.105 * L2
def door_x(n): return REST_X0 + (1 - B777_DOORS[n]) * L2
def door_open_rest(img, n, k):
    if k <= 0: return
    x = door_x(n); w = 0.0085 * L2
    top, bot = Y0R - 0.33 * HR, Y0R + 0.36 * HR
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x - w, top, x + w, bot], int(w * .4), fill=(40, 36, 32, int(255 * min(1, k * 3))))
    off = ease(k) * w * 2.6; lift = math.sin(min(1, k) * math.pi) * 6
    d.rounded_rectangle([x - w - off, top - lift, x + w - off, bot - lift], int(w * .4), fill=(208, 212, 218, 255), outline=(120, 124, 132, 255), width=3)
def slide_rest(d, n, k):
    x = door_x(n); y = Y0R + 0.36 * HR
    fx, fy = x - 330, GROUND + 140
    bx, by = lerp(x, fx, k), lerp(y, fy, k); wt, wb = 32, lerp(32, 120, k)
    c1 = (236, 186, 58); c2 = tuple(int(v * .72) for v in c1)
    d.polygon([(x - wt, y), (x + wt, y), (bx + wb, by), (bx - wb, by)], fill=c2 + (255,))
    d.polygon([(x - wt * .7, y + 4), (x + wt * .7, y + 4), (bx + wb * .75, by - 10), (bx - wb * .75, by - 10)], fill=c1 + (255,))
    hl = tuple(min(255, int(v * 1.15)) for v in c1)
    d.line([(x - wt, y), (bx - wb, by)], fill=hl + (255,), width=10); d.line([(x + wt, y), (bx + wb, by)], fill=hl + (255,), width=10)
def sliders_rest(img, n, t, rate=1.1):
    d = ImageDraw.Draw(img)
    x = door_x(n); y = Y0R + 0.36 * HR; w = 0.0085 * L2
    top, bot = Y0R - 0.33 * HR, Y0R + 0.36 * HR
    fx, fy = x - 330, GROUND + 140
    ang = math.atan2(fy - y, fx - x)
    for i in range(int(t * rate) + 1):
        age = t - i / rate
        if age < 0: continue
        r = random.Random(n * 100 + i)
        col = r.choice([(96, 90, 86, 255), (74, 80, 92, 255), (110, 96, 84, 255), (120, 60, 52, 255), (64, 88, 110, 255)])
        if age < 0.45:
            u = age / 0.45
            lay = Image.new("RGBA", (int(4 * w), int(bot - top) + 40), (0, 0, 0, 0))
            put_person(lay, lay.width / 2 + lerp(w * 0.6, 0, u), lay.height - 20, (bot - top) * 0.92, n * 7 + i, phase=age * 1.8, shade=lerp(0.5, 0.95, u))
            m = Image.new("L", lay.size, 0); ImageDraw.Draw(m).rectangle([lay.width / 2 - w, 0, lay.width / 2 + w, lay.height], fill=255)
            lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.getchannel("A")), np.asarray(m))))
            img.alpha_composite(lay, (int(x - lay.width / 2), int(bot - lay.height + 20)))
        elif age < 0.7:
            slider_silhouette(d, x + 10, y - 10, 150, ang, col=col, rim=(255, 240, 210, 255))
        elif age < 1.9:
            u = (age - 0.7) / 1.2; u = u * u * (1.6 - 0.6 * u)
            slider_silhouette(d, lerp(x, fx, u) + 10, lerp(y + 8, fy - 20, u) - 10, 150, ang, col=col, rim=(255, 240, 210, 255))
        else:
            u = age - 1.9
            px, py = fx + r.choice([-1, 1]) * r.uniform(60, 140) * u, fy + 60 * u
            if py < WH + 50:
                put_person(img, px, py, lerp(160, 200, min(1, u / 3)), n * 7 + i, phase=u * 1.8, shade=1.0)
                d = ImageDraw.Draw(img)
                if r.random() < 0.5:   # 짐을 든 승객
                    d.rounded_rectangle([px + 18, py - 95, px + 52, py - 60], 4, fill=(50, 46, 44, 255))

def fire_behind(img, t, k):
    """기체 오른쪽(보이지 않는 쪽) 엔진 부근에서 올라오는 연기와 불빛 — 동체 뒤에 그림"""
    x = REST_X0 + 0.32 * L2
    paste(img, glow(320, (255, 120, 40), 2.2), x, Y0R - 40, 0.4 * k)
    n = int(t * 3)
    for i in range(max(0, n - 24), n + 1):
        age = t - i / 3
        if age < 0: continue
        r = random.Random(77 + i); u = min(1.0, age / 8)
        paste(img, smoke(i, lerp(250, 1100, u)), x + r.uniform(-200, 200) + 500 * u, Y0R - 80 - 900 * u, alpha=k * (1 - u) ** 0.6)

def trucks_day(img, t, k):
    d = ImageDraw.Draw(img)
    for x0 in (2620, 2980):
        x = x0 + 600 * (1 - ease(t / 3))
        d.rounded_rectangle([x, 1400, x + 420, 1560], 14, fill=(196, 196, 60, int(255 * k)))   # 공항 소방차 (노란색)
        d.rectangle([x + 290, 1350, x + 420, 1410], fill=(180, 180, 56, int(255 * k)))
        d.rectangle([x + 300, 1360, x + 400, 1395], fill=(60, 70, 80, int(255 * k)))
        for wx in (x + 70, x + 200, x + 350): d.ellipse([wx - 38, 1520, wx + 38, 1596], fill=(20, 20, 20, int(255 * k)))
        on = int(t * 4) % 2
        paste(img, glow(50, (255, 60, 40) if on else (80, 130, 255), 1.6), x + 355, 1345, k)

# ---------- 장면 ----------
def sc_open():
    def card(img, fmt, t, T):
        a = fade(t, T, 1.0, 0.8)
        title_card(img, fmt, [("2013년 7월 6일 오전", "sans", 40, (210, 205, 195)),
                              ("샌프란시스코 국제공항", "serif", 76, (245, 240, 230)),
                              ("아시아나항공 214편 · 착륙 사고", "sans", 38, AMBER)], a)
        b = fade(t - 2.4, T - 2.4, 0.8, 0.8); W, H = img.size
        ImageDraw.Draw(img).text((W / 2, H * (0.78 if fmt == "p" else 0.8)), "이 영상은 공개된 조사 자료를 바탕으로 재연한 것입니다. 희생자 세 분의 명복을 빕니다.",
                                 font=font("sans", "Regular", 26 if fmt == "p" else 26), fill=(170, 166, 158, int(255 * b)), anchor="mm")
    return dict(T=6.0, card=card)

def ac_pose_approach(t):
    """접근 장면 기체 중심 위치(10초 동안)"""
    return lerp(200, 1250, t / 10), lerp(700, 880, t / 10)

def sc_approach():
    def draw(t, T):
        img = BAY.copy()
        cx, cy = ac_pose_approach(t)
        rot_paste(img, AC777, cx, cy, 7)
        paste(img, glow(40, (255, 255, 255), 1.4), cx + 0.03 * AC_S, cy + 0.02 * AC_S, 0.6 * (int(t * 1.2) % 2))   # 착륙등
        return img
    def cam(t, T, fmt):
        cx, cy = ac_pose_approach(t)
        return (max(1300, cx + 300), 980, 2700) if fmt == "l" else (cx + 380, 960, 1012)
    def text(t, T):
        if t < 5: return ("11:27 · 샌프란시스코 국제공항 28L 활주로 최종 접근", "속도가 목표보다 크게 줄었고, 비행기는 정상 경로보다 낮게 내려왔다.", fade(t, 5.2), fade(t - .3, 5.0))
        return ("11:27 · 샌프란시스코 국제공항 28L 활주로 최종 접근", "기수는 높이 들려 있었다. 다시 상승하려는 시도는 충돌 직전에야 이뤄졌다.", 1, fade(t - 5, T - 5))
    return dict(T=10.0, draw=draw, cam=cam, text=text, warm=0.0)

Q1_AT, Q2_AT, Q3_AT = 6.5, 6.0, 4.5
def sc_window():
    def draw(t, T):
        img = CABIN_DAY.copy()
        window_water(img, t, low=lerp(0.35, 0.8, t / T))
        return img
    def cam(t, T, fmt):
        sh = 10 * math.sin(t * 23) * math.sin(t * 7) * clamp01((t - 3.5) / 3) + 34 * math.sin(t * 41) * clamp01((t - 8.2) / 0.3)
        return (lerp(1100, 900, t / T) + sh, 820 + sh, lerp(2300, 1700, t / T)) if fmt == "l" else (lerp(760, 680, t / T) + sh, 840, lerp(1000, 860, t / T))
    def text(t, T):
        if t < Q1_AT + 0.3: return (None, "창밖 수면이 평소보다 훨씬 가까웠다. 엔진 소리가 갑자기 커졌다.", 0, fade(t - .3, Q1_AT + .1, 0.5, 0.2))
        return (None, "충돌 직전까지 객실에는 충격 대비 안내가 없었다.", 0, fade(t - Q1_AT - .3, T - Q1_AT - .3))
    return dict(T=9.0, draw=draw, cam=cam, text=text, warm=0.2)

HIT = 1.4; TAIL_HIT = 2.3; V = 830

def ejected_crew(img, u, ox, oy):
    """꼬리 쪽 점프싯 승무원 4명이 좌석에 앉은 채 꼬리와 함께 밖으로 튕겨 나가 활주로에 떨어짐 (모두 생존)"""
    if u <= 0: return
    d = ImageDraw.Draw(img)
    for i in range(4):
        r = random.Random(40 + i)
        vx, vy = 60 + i * 110 + r.uniform(-30, 30), r.uniform(-280, -120)
        tt = min(u, 1.15 + 0.1 * i)
        x = ox + r.uniform(-30, 30) + vx * tt
        y = oy + vy * tt + 520 * tt * tt
        y = min(y, RWY_Y - 8)
        landed = y >= RWY_Y - 8
        ang = (r.uniform(-1, 1) * 540 * tt if not landed else r.choice([-20, 10, 0, 25])) * math.pi / 180
        s_ = 62
        # 점프싯 등받이 + 안전벨트를 맨 채 앉은 자세
        bx, by = x - math.sin(ang) * s_ * 0.3, y - math.cos(ang) * s_ * 0.3
        d.line([(x - math.cos(ang) * s_ * .15, y + math.sin(ang) * s_ * .15),
                (x - math.cos(ang) * s_ * .15 + math.sin(ang) * s_ * .75, y + math.sin(ang) * s_ * .15 - math.cos(ang) * s_ * .75)],
               fill=(60, 60, 64, 255), width=int(s_ * .14))
        slider_silhouette(d, x, y, s_, ang, col=(34, 42, 72, 255), rim=(230, 230, 236, 200))
        if landed and u > 1.3: dust(img, x, y, u - 1.3, 0.4, seed=60 + i, rate=4, life=1.5, spread=(40, 20), up=50)
def sc_impact():
    def body_pose(t):
        if t < TAIL_HIT:
            return 1645 + V * (t - HIT) if t >= 0 else 1645, lerp(905, 930, clamp01((t - HIT) / 0.9)), 7 - 3 * clamp01((t - HIT) / 0.9)
        u = t - TAIL_HIT
        x = 1645 + V * (TAIL_HIT - HIT) + V * 0.9 * (1 - math.exp(-u / 1.5)) * 1.5
        return x, lerp(930, RWY_Y - 0.06 * AC_S - 30, clamp01(u / 0.8)), lerp(4, -1, clamp01(u / 0.8))
    def draw(t, T):
        img = BAY.copy()
        if t < HIT:
            cx = lerp(1645 - V * HIT * 0.9, 1645, t / HIT); cy = lerp(880, 905, t / HIT)
            rot_paste(img, AC777, cx, cy, 7)
            return img
        bx, by, ang = body_pose(t)
        if t < TAIL_HIT:
            rot_paste(img, AC777, bx, by - 14 * math.sin((t - HIT) * 30), ang + 4 * math.sin((t - HIT) * 22))
        else:
            u = t - TAIL_HIT
            tx, ty = SEAWALL_X - 40 + 120 * min(1, u), lerp(by - 30, RWY_Y - 60, clamp01(u / 0.9))
            rot_paste(img, AC_TAIL, tx, ty, 7 + 40 * ease(u / 1.2))                    # 떨어져 나간 꼬리
            ejected_crew(img, u, tx + 60, ty)
            jit = 3.5 * math.sin(t * 31) * math.sin(t * 13) * clamp01(1 - (t - TAIL_HIT) / 3.5)
            rot_paste(img, AC_BODY, bx + SPLIT / 2, by + 10 * math.sin(t * 27), ang + jit)
            dust(img, bx - AC_S * 0.3, RWY_Y - 20, u, 1.0, seed=3, rate=7, life=2.5, spread=(300, 120), up=160)
        dust(img, SEAWALL_X, RWY_Y - 10, t - HIT, 1.0, seed=1, rate=8, life=3.0, spread=(260, 160), up=260)
        if HIT <= t < HIT + 0.3: tint_haze(img, 1 - (t - HIT) / 0.3, (255, 250, 235))
        return img
    def cam(t, T, fmt):
        amp = 46 * clamp01(1 - (t - HIT) / 3.0) if t >= HIT else 0
        sh, sv = amp * math.sin(t * 37) * math.sin(t * 11), amp * 0.8 * math.sin(t * 29)
        z = ease((t - TAIL_HIT + 0.1) / 0.5) * (1 - ease((t - TAIL_HIT - 2.4) / 0.8))   # 꼬리가 떨어진 곳을 가까이
        if fmt == "l": return (lerp(lerp(1700, 2000, ease((t - 2) / 4)), SEAWALL_X + 120, z) + sh, lerp(1000, RWY_Y - 160, z) + sv, lerp(3100, 1500, z))
        return (lerp(lerp(1750, 2300, ease((t - 1.8) / 3.5)), SEAWALL_X + 140, z) + sh, lerp(1000, RWY_Y - 200, z) + sv, lerp(1012, 760, z))
    def text(t, T):
        if t < 5.0: return ("11:28", "주착륙장치와 꼬리가 방파제에 부딪혀 꼬리가 떨어져 나갔다. 꼬리 쪽 점프싯 승무원 4명이 좌석째 밖으로 튕겨 나갔다. 네 명 모두 살아남았다.",
                fade(t - 1.6, 5.0 - 1.6, .4, .3), fade(t - 2.0, 5.0 - 2.0, .4, .3))
        return ("11:28", "기체는 활주로를 미끄러지며 돌다가 멈췄다.", 1, fade(t - 5.0, T - 5.0))
    return dict(T=9.0, draw=draw, cam=cam, text=text, warm=0.0)

def sc_stopped():
    def draw(t, T):
        img = CABIN_DUST.copy()
        debris(img)
        window_fire(img, t, 0.9 * clamp01((t - 2.6) / 1.5))
        tint_haze(img, 0.45 - 0.15 * clamp01(t / T))
        return img
    def cam(t, T, fmt):
        sh = 26 * math.sin(t * 33) * clamp01(1 - t / 1.4)
        return (lerp(1550, 1450, t / T) + sh, 860 + sh * .6, lerp(3000, 2500, t / T)) if fmt == "l" else (lerp(1300, 1150, t / T) + sh, 860 + sh * .6, 1012)
    def text(t, T):
        if t < 2.8: return ("기체 정지", "기체가 멈췄다. 조종실은 '대피하지 말고 대기하라'고 지시했다.", fade(t, 3), fade(t - .3, 2.6, 0.5, 0.3))
        if t < Q2_AT + 0.3: return ("기체 정지", "오른쪽 창밖, 엔진 쪽에서 불길과 연기가 보였다.", 1, fade(t - 2.8, Q2_AT + .3 - 2.8, 0.4, 0.2))
        return ("정지 후 약 90초", "2L 승무원이 창밖 화재를 보고 탈출을 시작했다.", fade(t - Q2_AT - .3, T - Q2_AT - .3), fade(t - Q2_AT - .3, T - Q2_AT - .3))
    return dict(T=10.0, draw=draw, cam=cam, text=text, warm=0.3)

def sc_slide():
    POP = 7.4
    def draw(t, T):
        img = CABIN_DUST.copy()
        debris(img)
        tint_haze(img, 0.25)
        door_frame_left(img, clamp01((t - 0.4) / 0.5))
        k = ease((t - 0.9) / 1.0); pop = ease((t - POP) / 0.35)
        # 문 앞 승무원 (정면 유니폼) — 슬라이드에 눌림
        fx, fy = proj(-0.95 + 0.25 * ease((t - POP - .3) / 1.0), -1.6, 3.35)
        put_person(img, fx, fy, FOC * 1.65 / 3.35, 4, back=False, phase=0, walking=False, shade=0.95, crew=True)
        inflated_slide(img, k, pop)
        if POP <= t < POP + 0.25: tint_haze(img, 1 - (t - POP) / 0.25, (255, 245, 220))
        # 동료 승무원이 통로를 걸어와 슬라이드를 터뜨림
        if t > Q3_AT + 0.4:
            u = clamp01((t - Q3_AT - 0.4) / 2.2)
            z = lerp(7.5, 3.9, u); x = lerp(0.0, -0.45, u)
            px, py = proj(x, -1.6, z)
            put_person(img, px, py, FOC * 1.72 / z, 5, back=False, phase=t * 1.8, walking=u < 1, shade=0.9, crew=True)
            if u >= 1 and t < POP + 0.2:   # 손에 든 칼
                d = ImageDraw.Draw(img); h = FOC * 1.72 / z
                d.line([(px - h * .1, py - h * .5), (px - h * .2, py - h * .6)], fill=(210, 214, 220, 255), width=max(3, int(h * .015)))
        return img
    def cam(t, T, fmt):
        return (1300, 980, 2600) if fmt == "l" else (1050, 980, 1012)
    def text(t, T):
        if t < Q3_AT + 0.3: return ("1R · 2R", "2R 슬라이드가 문 밖이 아니라 객실 안쪽으로 부풀었다. 문 앞 승무원이 슬라이드에 깔렸다.", fade(t - .6, Q3_AT, 0.4, 0.2), fade(t - 1.6, Q3_AT + .3 - 1.6, 0.4, 0.2))
        return ("1R · 2R", "동료가 칼과 도끼로 슬라이드를 터뜨려 구출했다. 1R에서도 같은 일이 있었다.", 1, fade(t - Q3_AT - .3, T - Q3_AT - .3))
    return dict(T=10.0, draw=draw, cam=cam, text=text, warm=0.2)

def sc_exterior():
    def draw(t, T):
        img = RWY.copy()
        fire_behind(img, t + 6, 1.0)
        img.alpha_composite(AC_REST, (REST_X0, REST_TOP))
        for i, n in enumerate((1, 2)): door_open_rest(img, n, 1.0)
        d = ImageDraw.Draw(img)
        for n in (1, 2): slide_rest(d, n, 1.0)
        for i, n in enumerate((1, 2)): sliders_rest(img, n, t + 0.3 * i)
        if t > 6: trucks_day(img, t - 6, 1.0)
        return img
    def cam(t, T, fmt):
        u = ease(t / T)
        return (lerp(1500, 1700, u), 1080, lerp(2900, 3100, u)) if fmt == "l" else (lerp(1000, 1150, u), 1060, 1012)
    def text(t, T):
        if t < 6: return (None, "사용할 수 있는 왼쪽 출구들로 승객들이 슬라이드를 타고 탈출했다. 짐을 들고 나온 승객도 많았다.", 0, fade(t - .4, 5.8, 0.5, 0.4))
        return (None, "소방대가 도착해 불을 끄고, 기체 안에 남아 있던 사람들을 구조했다.", 0, fade(t - 6.2, T - 6.2))
    return dict(T=12.0, draw=draw, cam=cam, text=text, warm=0.0)

def sc_result():
    rows = ["탑승자 307명 가운데 3명이 숨지고 49명이 크게 다쳤다",
            "숨진 3명 중 2명은 좌석벨트를 매지 않아\n기체 밖으로 튕겨 나갔다",
            "꼬리 쪽 점프싯 승무원 4명은 벨트를 맨 채\n기체 밖으로 튕겨 나갔지만 모두 살아남았다"]
    def card(img, fmt, t, T):
        W, H = img.size; d = ImageDraw.Draw(img); p = fmt == "p"; a = fade(t, T, 0.6, 0.6)
        y0 = 360 if p else 170
        d.text((W / 2, y0), "결과", font=font("serif", "Bold", 72 if p else 60), fill=(245, 240, 230, int(255 * a)), anchor="mm")
        d.line([(W / 2 - 60, y0 + (70 if p else 56)), (W / 2 + 60, y0 + (70 if p else 56))], fill=AMBER + (int(255 * a),), width=3)
        for i, s in enumerate(rows):
            b = a * ease((t - 0.6 - i * 0.8) / 0.6)
            y = (y0 + 260 + i * 240) if p else (y0 + 200 + i * 160)
            d.multiline_text((W / 2, y), s, font=font("sans", "Medium", 38 if p else 34), fill=(236, 232, 224, int(255 * b)), anchor="mm", align="center", spacing=14)
        c = a * ease((t - 3.4) / 0.6)
        d.text((W / 2, 1480 if p else 900), "기체가 멈춘 뒤 탈출이 시작되기까지 약 90초", font=font("sans", "Medium", 34 if p else 30), fill=AMBER + (int(255 * c),), anchor="mm")
    return dict(T=8.0, card=card)

LESSONS = [
    ("벨트가\n생명을 지킨다", "점프싯 하네스는 끝까지 완전히 체결한다.\n착륙 전 승객 좌석벨트 착용을 철저히 확인한다."),
    ("위험 징후는\n즉시 보고한다", "화재·연기·기체 파손을 보면 바로 조종실에 알린다.\n생명이 위험하면 회사 절차에 따라 탈출을 판단한다."),
    ("문 열기 전\n바깥을 확인한다", "화재·연기·장애물이 있는 출구는 막고\n안전한 출구로 승객을 보낸다. 짐은 두고 나가게 한다."),
    ("슬라이드\n오작동에 대비한다", "슬라이드는 객실 안에서 부풀 수 있다.\n크래시 액스와 칼의 위치를 알고 동료 구조를 훈련한다."),
]
def sc_lessons():
    def card(img, fmt, t, T):
        W, H = img.size; d = ImageDraw.Draw(img); p = fmt == "p"
        per = T / len(LESSONS); i = min(int(t / per), len(LESSONS) - 1); u = t - i * per
        a = fade(u, per, 0.5, 0.5); title, body = LESSONS[i]
        d.text((W / 2, H * (0.33 if p else 0.24)), f"교훈 {i + 1} / {len(LESSONS)}", font=font("sans", "Medium", 30 if p else 26), fill=AMBER + (int(255 * a),), anchor="mm")
        d.multiline_text((W / 2, H * (0.43 if p else 0.42)), title, font=font("serif", "Bold", 68 if p else 60), fill=(245, 240, 230, int(255 * a)), anchor="mm", align="center", spacing=18)
        if p: body = body.replace(". ", ".\n")
        d.multiline_text((W / 2, H * (0.6 if p else 0.66)), body, font=font("sans", "Regular", 34 if p else 30), fill=(214, 210, 202, int(255 * a)), anchor="mm", align="center", spacing=16)
    return dict(T=16.0, card=card)

def sc_end():
    def card(img, fmt, t, T):
        a = fade(t, T, 0.8, 0.8)
        title_card(img, fmt, [("아시아나항공 214편", "serif", 60, (245, 240, 230)),
                              ("벨트 · 즉시 보고 · 출구 확인 · 슬라이드 대응", "sans", 32, AMBER),
                              (" ", "sans", 20, (0, 0, 0)),
                              ("출처  NTSB 항공사고 보고서 AAR-14/01 (2014. 6)", "sans", 26, (170, 166, 158)),
                              (" ", "sans", 20, (0, 0, 0)),
                              ("공개 자료를 바탕으로 한 재연이며 실제 영상이 아닙니다.", "sans", 24, (150, 146, 140))], a)
    return dict(T=5.0, card=card)

SCENES = [sc_open(), sc_approach(), sc_window(), sc_impact(), sc_stopped(), sc_slide(), sc_exterior(), sc_result(), sc_lessons(), sc_end()]
NAMES = ["open", "approach", "window", "impact", "stopped", "slide", "exterior", "result", "lessons", "end"]

def frame(si, t):
    S = SCENES[si]; T = S["T"]; out = {}
    world = S["draw"](t, T) if "draw" in S else None
    for fmt in ("p", "l"):
        W, H = FMT[fmt]
        if world is None:
            img = Image.new("RGBA", (W, H), (8, 9, 11, 255)); S["card"](img, fmt, t, T)
            img = grade(img, grain=4).convert("RGBA")
        else:
            cx, cy, cw = S["cam"](t, T, fmt)
            img, _ = crop_world(world, fmt, cx, cy, cw)
            img = grade(img, warm=S.get("warm", 0), grain=5).convert("RGBA")
            st, sub, a1, a2 = S["text"](t, T)
            lower_third(img, fmt, st, sub, a1, a2)
        k = clamp01(t / 0.4) * clamp01((T - t) / 0.4)
        if si in (2,) and t < 0.4: k = 1.0          # 접근 → 창밖: 바로 이어짐
        if k < 1: img = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), img, k)
        footer(img, fmt, FOOT)
        out[fmt] = img
    return out

def starts():
    acc, res = 0.0, {}
    for n, S in zip(NAMES, SCENES): res[n] = acc; acc += S["T"]
    return res, acc

def at(g):
    acc = 0.0
    for i, S in enumerate(SCENES):
        if g < acc + S["T"]: return i, g - acc
        acc += S["T"]
    return len(SCENES) - 1, SCENES[-1]["T"] - 0.01

if __name__ == "__main__":
    st, total = starts()
    print("장면 시작:", {k: round(v, 1) for k, v in st.items()}, "총", total)
    print("퀴즈1", st["window"] + Q1_AT, "| 퀴즈2", st["stopped"] + Q2_AT, "| 퀴즈3", st["slide"] + Q3_AT, "| 충돌", st["impact"] + HIT)
    if "--plan" in sys.argv: sys.exit()
    if "--still" in sys.argv:
        for g in [float(x) for x in sys.argv[sys.argv.index("--still") + 1].split(",")]:
            i, t = at(g); fr = frame(i, t)
            fr["p"].convert("RGB").save(f"/tmp/still_p_{g}.png"); fr["l"].convert("RGB").save(f"/tmp/still_l_{g}.png")
        sys.exit()
    w = Writer({"p": sys.argv[1], "l": sys.argv[2]})
    rng_ = range(len(SCENES))
    if "--range" in sys.argv:
        a_, b_ = map(int, sys.argv[sys.argv.index("--range") + 1].split(",")); rng_ = range(a_, b_)
    for i in rng_:
        S = SCENES[i]
        for f in range(int(round(S["T"] * FPS))):
            fr = frame(i, f / FPS); w.write("p", fr["p"]); w.write("l", fr["l"])
        print("완료 장면", NAMES[i], flush=True)
    w.close(); print("완료", total)
