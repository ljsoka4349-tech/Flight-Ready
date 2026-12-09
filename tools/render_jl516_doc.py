"""일본항공 516편 하네다 활주로 충돌 - 다큐멘터리 재연 톤 (사례 #02 영상 v2)
세로(1080x1920)와 가로(1920x1080)를 한 번에 만든다. 공통 도구는 doclib.py.
사실 근거: 일본 운수안전위원회(JTSB) 중간보고서(2024. 12. 25). 희생자 모습은 보여 주지 않는다.
사용법: python3 render_jl516_doc.py 세로.mp4 가로.mp4 [--range a,b]   (--plan, --still 초,초)
"""
import math, random, sys
from PIL import Image, ImageDraw, ImageFilter
from doclib import *

FOOT = "재연 영상 · 실제 사고 영상 아님 · 출처 JTSB 중간보고서(2024)"
A350_DOORS = {1: 0.875, 2: 0.64, 3: 0.40, 4: 0.175}

def rot_paste(img, spr, cx, cy, deg, alpha=1.0):
    paste(img, spr.rotate(deg, resample=Image.BICUBIC, expand=True), cx, cy, alpha)

# ---------- 밤 활주로 ----------
RY = 1330
def night_runway():
    rnd = random.Random(16)
    img = vgrad(WW, WH, (6, 10, 20), (22, 26, 36)).convert("RGBA")
    d = ImageDraw.Draw(img)
    hz = 960
    img.alpha_composite(vgrad(WW, WH - hz, (20, 22, 26), (10, 11, 13)).convert("RGBA"), (0, hz))
    lights = Image.new("RGBA", (WW, WH), (0, 0, 0, 0)); ld = ImageDraw.Draw(lights)
    for i in range(700):   # 멀리 도시 불빛
        x = rnd.uniform(0, WW); y = hz - rnd.uniform(0, 40) ** 1.1
        c = rnd.choice([(255, 210, 150), (255, 236, 200), (190, 210, 255)])
        r = rnd.uniform(1.0, 2.6); ld.ellipse([x - r, y - r, x + r, y + r], fill=c + (rnd.randint(110, 230),))
    img.alpha_composite(lights.filter(ImageFilter.GaussianBlur(0.8))); img.alpha_composite(lights.filter(ImageFilter.GaussianBlur(5)))
    d = ImageDraw.Draw(img)
    d.polygon([(0, RY - 40), (WW, RY - 46), (WW, RY + 120), (0, RY + 130)], fill=(34, 35, 38, 255))   # 활주로
    for x in range(40, WW, 240): d.rectangle([x, RY + 38, x + 120, RY + 46], fill=(190, 190, 190, 160))
    for x in range(0, WW, 120):   # 활주로 가장자리 등
        for y, c in ((RY - 44, (255, 240, 210)), (RY + 126, (255, 240, 210))):
            paste(img, glow(14, c, 1.3), x, y, 0.9)
    return img
RUNWAY = night_runway()

L_A = 1700
A350 = aircraft_side(L_A, night=True, tail=(170, 30, 36), doors=A350_DOORS, eng=1.25)
DHC = aircraft_side(620, night=False, tail=(30, 60, 110), doors={1: 0.8}, eng=0.6)
def gear_off(L, spr): return 0.3475 * L - spr.height / 2

def flames_under(img, cx, cy, t, k, seed=0, wide=1.0):
    for i in range(7):
        x = cx + (i - 3) * 90 * wide
        flame(img, x, cy, 70 + 30 * math.sin(i * 1.3), t, seed=seed + i, k=k)
    paste(img, glow(int(380 * wide), (255, 120, 40), 2.2), cx, cy - 40, 0.45 * k)

HIT = 6.6
def sc_collision():
    T = 14.0
    def a_pos(t):
        if t < HIT: return lerp(-300, 1180, t / HIT), lerp(RY - gear_off(L_A, A350) - 140, RY - gear_off(L_A, A350) - 4, ease(t / HIT)), lerp(4, 1, t / HIT)
        u = t - HIT
        x = 1180 + 900 * (1 - math.exp(-u / 2.4)) * 2.4 / 2.4 * 2.2
        return x, RY - gear_off(L_A, A350) + 30 * clamp01(u / 1.5), lerp(1, -2, clamp01(u / 2))
    def draw(t, T):
        img = RUNWAY.copy()
        dx = 1540
        if t < HIT:
            paste(img, DHC, dx, RY - gear_off(620, DHC) - 2)
            if t < 4.5:   # 해상보안청 항공기 위치 표시 (작게)
                pass
        else:
            u = t - HIT
            flames_under(img, dx, RY - 30, t, max(0.25, 1 - u / 10), seed=5, wide=0.8)
            if u < 0.5: img.alpha_composite(Image.new("RGBA", (WW, WH), (255, 220, 170, int(200 * (1 - u / 0.5)))))
        x, y, ang = a_pos(t)
        rot_paste(img, A350, x, y, ang)
        if t >= HIT:
            u = t - HIT
            flames_under(img, x - 0.05 * L_A, y + 0.13 * L_A, t, 0.9, seed=11, wide=1.2)
            n = int(u * 4)
            for i in range(max(0, n - 20), n + 1):
                age = u - i / 4
                if age < 0: continue
                r = random.Random(i)
                paste(img, smoke(i, lerp(200, 900, min(1, age / 5))), x - 300 - 400 * min(1, age / 5) + r.uniform(-100, 100), y - 200 - 500 * min(1, age / 5), 0.7 * (1 - min(1, age / 5)))
        else:
            paste(img, glow(60, (255, 255, 255), 1.3), x + 0.48 * L_A, y + 0.05 * L_A, 0.9)       # 착륙등
        return img
    def cam(t, T, fmt):
        x, y, ang = a_pos(t)
        if fmt == "l": return (clamp01(1) * min(max(x, 1300), 2100), 1080, 3000)
        return (min(max(x + 300, 900), 2500), 1060, 1012)
    def text(t, T):
        if t < HIT - 0.2: return ("17:47 · 도쿄 하네다공항 C활주로", "활주로 위에는 해상보안청 항공기가 관제 지시를 이륙 허가로 오해해 들어와 멈춰 있었다.", fade(t, HIT), fade(t - .5, HIT - .5, .5, .3))
        if t < 10: return ("17:47 · 도쿄 하네다공항 C활주로", "착지 직후 두 항공기가 충돌했다. 해상보안청 항공기에서는 6명 중 5명이 숨졌다.", 1, fade(t - HIT - .6, 10 - HIT - .6, .5, .3))
        return ("17:48", "일본항공 516편은 불길에 휩싸인 채 약 47초를 미끄러진 뒤 멈췄다.", fade(t - 10, T - 10), fade(t - 10, T - 10))
    return dict(T=T, draw=draw, cam=cam, text=text, warm=0.4)

# ---------- 객실 (밤, 뒤쪽 L4 자리에서 앞쪽을 봄: 화면 왼쪽 = 항공기 왼쪽) ----------
CABIN_N = cabin_world(dim=0.62)
def win_quads(side):
    out = []; z = 29.2
    while z > 1.9:
        out.append((z, [proj(side * 1.89, -.35, z), proj(side * 1.89, -.05, z), proj(side * 1.89, -.05, z - .22), proj(side * 1.89, -.35, z - .22)]))
        z -= 0.8
    return out
WQ_L, WQ_R = win_quads(-1), win_quads(1)
def windows_fire(img, t, k, side=1, zr=(2, 30)):
    for i, (z, q) in enumerate(WQ_R if side > 0 else WQ_L):
        if not (zr[0] < z < zr[1]): continue
        cx = sum(p[0] for p in q) / 4; cy = sum(p[1] for p in q) / 4
        fl = 0.6 + 0.4 * math.sin(t * 9 + i * 1.3)
        paste(img, glow(max(8, int(800 / z)), (255, 140, 50), 1.3), cx, cy, k * fl)
def floor_smoke(img, t, k):
    n = int(t * 4)
    for i in range(max(0, n - 30), n + 1):
        age = t - i / 4
        if age < 0: continue
        r = random.Random(500 + i); u = min(1.0, age / 7)
        z = lerp(r.uniform(9, 14), r.uniform(4, 7), u); x = r.uniform(-1.4, 1.4); y = lerp(-1.4, 0.4, u)
        px, py = proj(x, y, z)
        paste(img, smoke(i, FOC * lerp(0.6, 2.0, u) / z), px, py, alpha=k * 0.85 * (1 - u * 0.4))
def haze_n(img, k):
    if k <= 0: return
    img.alpha_composite(Image.new("RGBA", (WW, WH), (40, 38, 38, int(150 * k))))

Q1_AT, Q2_AT, Q3_AT = 5.0, 4.5, 4.5
def sc_cabin():
    def draw(t, T):
        img = CABIN_N.copy()
        windows_fire(img, t, 0.8, 1, (6, 16)); windows_fire(img, t, 0.8, -1, (6, 16))
        floor_smoke(img, t + 2, 0.8)
        haze_n(img, 0.25 + 0.25 * t / T)
        # 뒤쪽 승무원 둘(정면 유니폼)이 서로 소리치며 정보를 나눔
        for (x, z, i) in ((-0.95, 3.0, 6), (0.95, 3.4, 7)):
            px, py = proj(x, -1.6, z)
            put_person(img, px, py, FOC * 1.66 / z, i, back=True, walking=False, shade=0.6, crew=True)
        return img
    def cam(t, T, fmt):
        return (1600, 880, lerp(3000, 2700, t / T)) if fmt == "l" else (1600, 880, 1012)
    def text(t, T):
        if t < Q1_AT + 0.3: return ("17:48 · 기체 정지", "인터폰도, 기내방송도, 비상탈출 신호도 작동하지 않았다. 앞쪽과의 연락이 끊겼다.", fade(t, Q1_AT + .3, .5, .2), fade(t - .3, Q1_AT, .5, .2))
        return ("17:48 · 기체 정지", "뒤쪽 승무원들은 서로 소리쳐 상황을 주고받고, 각자 맡은 문의 창밖을 살폈다.", 1, fade(t - Q1_AT - .3, T - Q1_AT - .3))
    return dict(T=10.0, draw=draw, cam=cam, text=text, warm=0.6)

def sc_window():
    def draw(t, T):
        img = CABIN_N.copy()
        windows_fire(img, t, 1.0, 1, (1.5, 6))
        d = ImageDraw.Draw(img)
        for i in range(30):   # R4 창밖 뒤로 날리는 불꽃
            r = random.Random(i); p = (t * 1.4 + r.random()) % 1
            x0, y0 = proj(1.9, r.uniform(-.3, -.05), 2.6)
            d.line([(x0 + 300 * p + r.uniform(-30, 30), y0 - 40 * p), (x0 + 300 * p + 40, y0 - 40 * p - 4)], fill=(255, 190, 90, int(255 * (1 - p))), width=4)
        floor_smoke(img, t + 12, 0.9); haze_n(img, 0.45)
        return img
    def cam(t, T, fmt):
        return (lerp(2350, 2500, t / T), 820, lerp(1800, 1500, t / T)) if fmt == "l" else (lerp(2400, 2500, t / T), 840, 900)
    def text(t, T):
        if t < Q2_AT + 0.3: return ("R4", "R4 창밖에 불이 보이고, 불꽃이 뒤로 날렸다. 승객들은 문을 열어 달라고 외쳤다.", fade(t, Q2_AT + .3, .5, .2), fade(t - .3, Q2_AT, .5, .2))
        return ("R4", "승무원은 불이 보이는 문을 끝내 열지 않았다. 다섯 개의 문이 이렇게 닫힌 채 남았다.", 1, fade(t - Q2_AT - .3, T - Q2_AT - .3))
    return dict(T=8.0, draw=draw, cam=cam, text=text, warm=0.8)

def door_left_near(img, k):
    q = [proj(-1.9, -1.55, 3.6), proj(-1.9, .15, 3.6), proj(-1.9, .15, 2.6), proj(-1.9, -1.55, 2.6)]
    d = ImageDraw.Draw(img)
    d.polygon(q, fill=(110, 106, 100, 255), outline=(70, 66, 62, 255))
    if k > 0:
        d.polygon(q, fill=(int(lerp(110, 30, k)), int(lerp(106, 34, k)), int(lerp(100, 46, k)), 255))   # 바깥 밤하늘
        cx = sum(p[0] for p in q) / 4; cy = sum(p[1] for p in q) / 4
        paste(img, glow(120, (120, 150, 200), 2.0), cx, cy, 0.4 * k)
    wq = [proj(-1.89, -.35, 3.25), proj(-1.89, -.05, 3.25), proj(-1.89, -.05, 2.95), proj(-1.89, -.35, 2.95)]
    if k <= 0: d.polygon(wq, fill=(26, 30, 44, 255))         # 문 창 (밖: 불 없음, 어두움)
    x, y = proj(-1.9, .32, 3.1); w = FOC * 0.16 / 3.1
    d.rectangle([x - w, y - w * .35, x + w, y + w * .35], fill=(70, 210, 120, 255))

def sc_l4():
    OPEN = Q3_AT + 1.2
    def draw(t, T):
        img = CABIN_N.copy()
        windows_fire(img, t, 0.8, 1, (4, 16))
        floor_smoke(img, t + 20, 1.0); haze_n(img, 0.5 + 0.15 * t / T)
        door_left_near(img, clamp01((t - OPEN) / 0.8))
        px, py = proj(-1.35, -1.6, 3.7)
        put_person(img, px, py, FOC * 1.66 / 3.7, 2, back=True, walking=False, shade=0.7, crew=True)
        return img
    def cam(t, T, fmt):
        return (lerp(1100, 1000, t / T), 880, 2500) if fmt == "l" else (lerp(760, 700, t / T), 880, 1012)
    def text(t, T):
        if t < Q3_AT + 0.3: return ("L4", "앞쪽 소식도, 탈출 지시도 없었다. 연기는 짙어졌다. L4 창밖에는 불도, 새는 연료도 없었고 슬라이드를 펼칠 공간이 있었다.", fade(t, Q3_AT + .3, .5, .2), fade(t - .3, Q3_AT, .5, .2))
        return ("L4 · 정지 후 약 7분", "승무원은 스스로 판단해 L4를 열었다.", 1, fade(t - Q3_AT - .3, T - Q3_AT - .3))
    return dict(T=10.0, draw=draw, cam=cam, text=text, warm=0.6)

# ---------- 바깥 탈출 (밤, 기수 왼쪽 = 왼쪽 문) ----------
L2 = 2300
A_REST = aircraft_side(L2, night=True, tail=(170, 30, 36), doors=A350_DOORS, eng=1.25).transpose(Image.FLIP_LEFT_RIGHT)
X0 = 450
TOP = int(RY + 60 - (0.22 * L2 + 0.105 * L2 / 2 + 0.075 * L2) + 40)    # 앞바퀴가 꺾여 기수가 숙여진 채 멈춤
Y0R, HR = TOP + 0.22 * L2, 0.105 * L2
def dxr(n): return X0 + (1 - A350_DOORS[n]) * L2
def door_open_r(img, n, k):
    if k <= 0: return
    x = dxr(n); w = 0.0085 * L2; top, bot = Y0R - 0.33 * HR, Y0R + 0.36 * HR
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x - w, top, x + w, bot], int(w * .4), fill=(24, 20, 18, int(255 * min(1, k * 3))))
    off = ease(k) * w * 2.6
    d.rounded_rectangle([x - w - off, top, x + w - off, bot], int(w * .4), fill=(208, 212, 218, 255), outline=(120, 124, 132, 255), width=3)
def slide_r(d, n, k, foot=(-380, 200)):
    x = dxr(n); y = Y0R + 0.36 * HR
    fx, fy = x + foot[0], RY + foot[1]
    bx, by = lerp(x, fx, k), lerp(y, fy, k); wt, wb = 32, lerp(32, 120, k)
    c1 = (236, 186, 58); c2 = tuple(int(v * .72) for v in c1)
    d.polygon([(x - wt, y), (x + wt, y), (bx + wb, by), (bx - wb, by)], fill=c2 + (255,))
    d.polygon([(x - wt * .7, y + 4), (x + wt * .7, y + 4), (bx + wb * .75, by - 10), (bx - wb * .75, by - 10)], fill=c1 + (255,))
    d.line([(x - wt, y), (bx - wb, by)], fill=(255, 214, 80, 255), width=10); d.line([(x + wt, y), (bx + wb, by)], fill=(255, 214, 80, 255), width=10)
def sliders_r(img, n, t, rate, foot=(-380, 200), start_u=1.0):
    x = dxr(n); y = Y0R + 0.36 * HR; w = 0.0085 * L2; top, bot = Y0R - 0.33 * HR, Y0R + 0.36 * HR
    fx, fy = x + foot[0], RY + foot[1]; ang = math.atan2(fy - y, fx - x)
    for i in range(int(t * rate) + 1):
        age = t - i / rate
        if age < 0: continue
        r = random.Random(n * 100 + i); d = ImageDraw.Draw(img)
        col = r.choice([(96, 90, 86, 255), (74, 80, 92, 255), (110, 96, 84, 255), (64, 88, 110, 255)])
        if age < 0.45:
            u = age / 0.45
            lay = Image.new("RGBA", (int(4 * w), int(bot - top) + 40), (0, 0, 0, 0))
            put_person(lay, lay.width / 2 + lerp(w * 0.6, 0, u), lay.height - 20, (bot - top) * 0.92, n * 7 + i, phase=age * 1.8, shade=lerp(0.35, 0.8, u))
            m = Image.new("L", lay.size, 0); ImageDraw.Draw(m).rectangle([lay.width / 2 - w, 0, lay.width / 2 + w, lay.height], fill=255)
            lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.getchannel("A")), np.asarray(m))))
            img.alpha_composite(lay, (int(x - lay.width / 2), int(bot - lay.height + 20)))
        elif age < 0.7:
            slider_silhouette(d, x + 10, y - 10, 150, ang, col=col, rim=(255, 200, 140, 255))
        elif age < 2.2:
            u = (age - 0.7) / 1.5; u = u * u * (1.6 - 0.6 * u)
            slider_silhouette(d, lerp(x, fx, u) + 10, lerp(y + 8, fy - 20, u) - 10, 150, ang, col=col, rim=(255, 200, 140, 255))
        else:
            u = age - 2.2
            px, py = fx + r.choice([-1, 1]) * r.uniform(60, 140) * u, fy + 60 * u
            if py < WH + 50: put_person(img, px, py, lerp(160, 200, min(1, u / 3)), n * 7 + i, phase=u * 1.8, shade=0.85)

def sc_exterior():
    def draw(t, T):
        img = RUNWAY.copy()
        flames_under(img, X0 + 0.5 * L2, RY + 10, t, 0.6, seed=3, wide=1.6)                   # 동체 뒤쪽 불
        img.alpha_composite(A_REST, (X0, TOP))
        for i in range(14):   # 창마다 비치는 불빛
            paste(img, glow(30, (255, 130, 50), 1.2), X0 + 0.45 * L2 + i * 42, Y0R - 0.014 * L2, 0.6 + 0.3 * math.sin(t * 8 + i))
        flames_under(img, X0 + 0.45 * L2, Y0R + 0.25 * HR + 120, t, 0.95, seed=9, wide=1.5)   # 날개 아래 불
        n = int(t * 3)
        for i in range(max(0, n - 24), n + 1):
            age = t - i / 3
            if age < 0: continue
            r = random.Random(900 + i); u = min(1.0, age / 8)
            paste(img, smoke(i, lerp(260, 1100, u)), X0 + 0.5 * L2 + r.uniform(-300, 300) + 400 * u, Y0R - 120 - 900 * u, 0.85 * (1 - u) ** 0.6)
        door_open_r(img, 1, 1.0); door_open_r(img, 4, clamp01((t - 4.0) / 0.7))
        d = ImageDraw.Draw(img)
        slide_r(d, 1, 1.0)
        if t > 4.6: slide_r(d, 4, ease((t - 4.6) / 1.0))
        sliders_r(img, 1, t + 3, 1.8)
        if t > 5.8: sliders_r(img, 4, t - 5.8, 0.9)
        return img
    def cam(t, T, fmt):
        u = ease(t / T)
        if fmt == "l": return (lerp(1500, 1700, u), 1060, 3100)
        k = ease((t - 3.5) / 1.5)
        return (lerp(dxr(1) - 150, dxr(4) - 150, k), 1080, 1012)
    def text(t, T):
        if t < 4: return (None, "앞쪽 L1·R1이 먼저 열려 승객 대부분이 그쪽으로 빠져나갔다.", 0, fade(t - .3, 4, .5, .4))
        if t < 8.5: return (None, "뒤쪽 L4로도 승객 20~30명이 탈출했다.", 0, fade(t - 4, 4.5, .5, .4))
        return ("17:58", "기장이 남은 사람을 확인하고 마지막으로 나왔다. 379명 모두 탈출했고, 기체는 전소됐다.", fade(t - 8.5, T - 8.5), fade(t - 8.7, T - 8.7))
    return dict(T=12.0, draw=draw, cam=cam, text=text, warm=0.7)

def sc_open():
    def card(img, fmt, t, T):
        a = fade(t, T, 1.0, 0.8)
        title_card(img, fmt, [("2024년 1월 2일 저녁", "sans", 40, (210, 205, 195)),
                              ("도쿄 하네다공항", "serif", 80, (245, 240, 230)),
                              ("일본항공 516편 · 활주로 충돌", "sans", 38, AMBER)], a)
        b = fade(t - 2.4, T - 2.4, 0.8, 0.8); W, H = img.size
        ImageDraw.Draw(img).text((W / 2, H * (0.78 if fmt == "p" else 0.8)), "공개된 조사 자료를 바탕으로 재연했습니다. 해상보안청 항공기 희생자 다섯 분의 명복을 빕니다.",
                                 font=font("sans", "Regular", 24), fill=(170, 166, 158, int(255 * b)), anchor="mm")
    return dict(T=6.0, card=card)

def sc_result():
    rows = ["출구 8개 중 3개(L1·R1·L4)만으로\n379명 모두 탈출했다",
            "인터폰·기내방송·탈출 신호가 모두 멈춘 채\n승무원들은 목소리와 창밖 확인으로 판단했다",
            "다섯 개의 문은 밖에 불이 보여\n끝까지 열지 않았다"]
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
        d.text((W / 2, 1480 if p else 900), "L1·R1 개방 약 3분, L4 개방 약 7분 (기체 정지 후)", font=font("sans", "Medium", 34 if p else 30), fill=AMBER + (int(255 * c),), anchor="mm")
    return dict(T=8.0, card=card)

LESSONS = [
    ("연락이 끊겨도\n판단은 멈추지 않는다", "고장 난 장비에 매달리지 않고\n가까운 승무원과 목소리로 정보를 나눈다."),
    ("창밖이\n문을 여닫는 근거다", "화재·연료·장애물·공간을 확인한다.\n위험한 문은 승객이 요구해도 열지 않는다."),
    ("열 수 없는 문은\n지키고 돌려보낸다", "문 앞을 막고 짧은 구령과 손짓으로\n사용할 수 있는 출구로 승객을 보낸다."),
    ("지시가 없어도\n탈출을 시작할 수 있다", "생명이 위험하고 출구가 안전하면\n소속 항공사의 권한 규정에 따라 개시한다."),
]
def sc_lessons():
    def card(img, fmt, t, T):
        W, H = img.size; d = ImageDraw.Draw(img); p = fmt == "p"
        per = T / len(LESSONS); i = min(int(t / per), len(LESSONS) - 1); u = t - i * per
        a = fade(u, per, 0.5, 0.5); title, body = LESSONS[i]
        d.text((W / 2, H * (0.33 if p else 0.24)), f"교훈 {i + 1} / {len(LESSONS)}", font=font("sans", "Medium", 30 if p else 26), fill=AMBER + (int(255 * a),), anchor="mm")
        d.multiline_text((W / 2, H * (0.43 if p else 0.42)), title, font=font("serif", "Bold", 66 if p else 58), fill=(245, 240, 230, int(255 * a)), anchor="mm", align="center", spacing=18)
        d.multiline_text((W / 2, H * (0.6 if p else 0.66)), body, font=font("sans", "Regular", 34 if p else 30), fill=(214, 210, 202, int(255 * a)), anchor="mm", align="center", spacing=16)
    return dict(T=16.0, card=card)

def sc_end():
    def card(img, fmt, t, T):
        a = fade(t, T, 0.8, 0.8)
        title_card(img, fmt, [("일본항공 516편", "serif", 60, (245, 240, 230)),
                              ("목소리 소통 · 창밖 확인 · 스스로 판단", "sans", 32, AMBER),
                              (" ", "sans", 20, (0, 0, 0)),
                              ("출처  일본 운수안전위원회(JTSB) 중간보고서 (2024. 12)", "sans", 26, (170, 166, 158)),
                              (" ", "sans", 20, (0, 0, 0)),
                              ("공개 자료를 바탕으로 한 재연이며 실제 영상이 아닙니다.\n최종 조사보고서에서 내용이 바뀔 수 있습니다.", "sans", 24, (150, 146, 140))], a)
    return dict(T=5.0, card=card)

SCENES = [sc_open(), sc_collision(), sc_cabin(), sc_window(), sc_l4(), sc_exterior(), sc_result(), sc_lessons(), sc_end()]
NAMES = ["open", "collision", "cabin", "window", "l4", "exterior", "result", "lessons", "end"]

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
    print("퀴즈1", st["cabin"] + Q1_AT, "| 퀴즈2", st["window"] + Q2_AT, "| 퀴즈3", st["l4"] + Q3_AT, "| 충돌", st["collision"] + HIT)
    if "--plan" in sys.argv: sys.exit()
    if "--still" in sys.argv:
        for g in [float(x) for x in sys.argv[sys.argv.index("--still") + 1].split(",")]:
            i, t = at(g); fr = frame(i, t)
            fr["p"].convert("RGB").save(f"/tmp/jst_p_{g}.png"); fr["l"].convert("RGB").save(f"/tmp/jst_l_{g}.png")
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
