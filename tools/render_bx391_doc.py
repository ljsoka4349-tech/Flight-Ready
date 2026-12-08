"""에어부산 391편 기내 화재 - 다큐멘터리 재연 톤 (사례 #03 영상 v2)
세로(1080x1920)와 가로(1920x1080)를 한 번에 만든다.
사실 근거: 항공철도사고조사위원회 예비보고서(2025. 3), 국과수 감정 결과(2025. 3. 14),
국토교통부 보조배터리 기내 안전관리 표준안(2025. 3. 1). 승객 증언과 항공사 설명이 다른 부분은 둘 다 적는다.
사용법: python3 render_bx391_doc.py 세로.mp4 가로.mp4   (--plan: 타이밍만 출력, --still 초: 정지 화면 확인)
"""
import math, random, sys
from PIL import Image, ImageDraw
from doclib import *

FOOT = "재연 영상 · 실제 사고 영상 아님 · 출처 항공철도사고조사위원회 예비보고서(2025)"

# ---------- 배경 미리 만들기 ----------
APRON = apron_world(); AC_TOP = place_aircraft(APRON)
CABIN = cabin_world(dim=0.82)
CABIN_DARK = cabin_world(dim=0.55)
BIN = bin_point(1, 6.5)
DOORS_L = {n: door_point(AC_X0, AC_TOP, AC_L, n) for n in (1, 2, 3, 4)}
ROOF_Y = AC_TOP + 0.22 * AC_L - 0.105 * AC_L / 2

def haze(img, k, top_only=True):
    """천장 쪽부터 내려오는 연기층"""
    if k <= 0: return
    a = np.zeros((WH, 1), np.float32)
    edge = 300 + 1200 * k
    ys = np.arange(WH)[:, None]
    a = np.clip(1 - (ys - 0) / edge, 0, 1) ** 1.2 * 210 * min(1, k * 1.3)
    lay = Image.new("RGBA", (1, WH), (62, 60, 58, 0)); lay.putalpha(Image.fromarray(a.astype(np.uint8)))
    img.alpha_composite(lay.resize((WW, WH)))

def cabin_smoke(img, t, rate=4.0, life=6.0, seed=1):
    """선반에서 나와 천장을 따라 앞으로 번지는 연기"""
    rnd = random.Random(seed)
    n = int(t * rate)
    for i in range(max(0, n - int(rate * life)), n):
        born = i / rate; age = t - born
        if age < 0: continue
        r2 = random.Random(seed * 1000 + i)
        u = age / life
        x = lerp(1.05, r2.uniform(-0.4, 0.9), u); y = lerp(0.36, r2.uniform(0.45, 0.6), min(1, u * 2))
        z = lerp(6.5, r2.uniform(2.6, 4.0), u)
        px, py = proj(x, y, z)
        size = FOC * lerp(0.6, 1.8, u ** 0.7) / z
        paste(img, smoke(i, size * 1.25), px, py, alpha=min(1.0, 1.0 * ease(age / 0.6) * (1 - 0.2 * u)))

def fire_glow(img, t, k):
    fl = 0.7 + 0.3 * math.sin(t * 17) * math.sin(t * 5.3)
    paste(img, glow(220, (255, 120, 40), 2.0), BIN[0], BIN[1] + 10, k * 0.55 * fl)
    paste(img, glow(60, (255, 190, 90), 1.5), BIN[0], BIN[1] + 6, k * fl)

def embers(img, t, k, n=18):
    d = ImageDraw.Draw(img)
    for i in range(n):
        r = random.Random(i)
        p = (t * 0.55 + r.random()) % 1
        x = BIN[0] + r.uniform(-50, 30) + 14 * math.sin(t * 3 + i)
        y = BIN[1] + 20 + 420 * p * p
        a = int(255 * k * (1 - p))
        d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(255, 170, 70, a))

def aisle_lights(img):
    d = ImageDraw.Draw(img)
    z = 2.2
    while z < 22:
        for s in (-1, 1):
            x, y = proj(s * 0.33, -1.58, z); r = max(1.5, 22 / z)
            d.ellipse([x - r, y - r * .6, x + r, y + r * .6], fill=(255, 250, 235, 255))
        z += 0.9
    for s in (-1, 1):
        for z in (4.0, 11.5, 19):
            x, y = proj(s * 1.3, .05, z)   # 비상구 표시등 (일반 녹색 표지)
            w = FOC * 0.16 / z
            d.rectangle([x - w, y - w * .4, x + w, y + w * .4], fill=(70, 210, 120, 255))

Y0F, HF = AC_TOP + 0.22 * AC_L, 0.105 * AC_L
def door_open(img, n, k):
    """출입문 열림: 문짝이 바깥으로 나와 기수 쪽(왼쪽)으로 동체를 따라 젖혀지고, 안쪽 불빛이 보인다."""
    if k <= 0: return
    x = DOORS_L[n][0]; w = 0.0085 * AC_L
    top, bot = Y0F - 0.33 * HF, Y0F + 0.36 * HF
    d = ImageDraw.Draw(img)
    a = int(255 * min(1, k * 3))
    d.rounded_rectangle([x - w, top, x + w, bot], int(w * .4), fill=(24, 20, 18, a))
    warm = (255, 160, 80) if n >= 3 else (255, 214, 160)
    paste(img, glow(int(w * 1.6), warm, 1.6), x, (top + bot) / 2, 0.55 * min(1, k * 2))
    d = ImageDraw.Draw(img)
    off = ease(k) * w * 2.6
    lift = math.sin(min(1, k) * math.pi) * 6
    d.rounded_rectangle([x - w - off, top - lift, x + w - off, bot - lift], int(w * .4), fill=(208, 212, 218, 255), outline=(120, 124, 132, 255), width=3)
    d.line([(x + w - off, top - lift + 6), (x + w - off, bot - lift - 6)], fill=(90, 92, 98, 255), width=5)   # 문 두께

def slide(d, n, k, smoky=0.0):
    x, y = DOORS_L[n]
    gy = 1330 + 150
    L = k
    bx, by = lerp(x, x - 400, L), lerp(y, gy, L)
    wt, wb = 30, lerp(30, 115, L)
    c1 = tuple(int(lerp(a, b, smoky)) for a, b in zip((236, 186, 58), (150, 130, 80)))
    c2 = tuple(int(v * 0.72) for v in c1)
    d.polygon([(x - wt, y), (x + wt, y), (bx + wb, by), (bx - wb, by)], fill=c2 + (255,))
    d.polygon([(x - wt * .7, y + 4), (x + wt * .7, y + 4), (bx + wb * .75, by - 10), (bx - wb * .75, by - 10)], fill=c1 + (255,))
    hl = tuple(min(255, int(v * 1.15)) for v in c1)
    d.line([(x - wt, y), (bx - wb, by)], fill=hl + (255,), width=10); d.line([(x + wt, y), (bx + wb, by)], fill=hl + (255,), width=10)

def sliders(d, n, t, k):
    """문 안(객실)에서 나와 → 문턱에 앉고 → 앉은 자세(두 다리·두 팔 앞으로)로 내려와 → 땅에서 일어나 걸어서 멀어진다"""
    if k < 1: return
    img = d._image
    x, y = DOORS_L[n]; gy = 1480
    fx, fy = x - 400, gy
    ang = math.atan2(fy - y, fx - x)
    w = 0.0085 * AC_L; top, bot = Y0F - 0.33 * HF, Y0F + 0.36 * HF
    T_DOOR, T_SIT, T_SLIDE = 0.45, 0.25, 1.8
    for i in range(int(t * 1.3) + 1):
        age = t - i / 1.3
        if age < 0: continue
        r = random.Random(n * 100 + i)
        col = r.choice([(96, 90, 86, 255), (74, 80, 92, 255), (110, 96, 84, 255), (120, 60, 52, 255), (64, 88, 110, 255)])
        if age < T_DOOR:                       # 문 안에서 문턱으로 걸어 나옴 (문틀 밖은 가려짐)
            u = age / T_DOOR
            lay = Image.new("RGBA", (int(4 * w), int(bot - top) + 40), (0, 0, 0, 0))
            hh = (bot - top) * 0.92
            put_person(lay, lay.width / 2 + lerp(w * 0.6, 0, u), lay.height - 20, hh, n * 7 + i, back=False,
                       phase=age * 1.8, shade=lerp(0.35, 0.8, u))
            m = Image.new("L", lay.size, 0)
            ImageDraw.Draw(m).rectangle([lay.width / 2 - w, 0, lay.width / 2 + w, lay.height], fill=255)
            lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.getchannel("A")), np.asarray(m))))
            img.alpha_composite(lay, (int(x - lay.width / 2), int(bot - lay.height + 20)))
        elif age < T_DOOR + T_SIT:             # 문턱에 앉음
            slider_silhouette(d, x + 10, y - 10, 150, ang, col=col, rim=(255, 226, 170, 255))
        elif age < T_DOOR + T_SIT + T_SLIDE:   # 앉아서 내려옴
            u = (age - T_DOOR - T_SIT) / T_SLIDE
            u = u * u * (1.6 - 0.6 * u)        # 처음엔 천천히, 점점 빨라짐
            px, py = lerp(x, fx, u), lerp(y + 8, fy - 20, u)
            slider_silhouette(d, px + 10, py - 10, 150, ang, col=col, rim=(255, 226, 170, 255))
        else:                                  # 일어나 걸어서 멀어짐
            u = age - T_DOOR - T_SIT - T_SLIDE
            dirx = r.choice([-1, 1]) * r.uniform(60, 140)
            px, py = fx + dirx * u, gy + 60 * u
            if py < WH + 50:
                put_person(img, px, py, lerp(150, 190, min(1, u / 3)), n * 7 + i, back=False, phase=u * 1.8, shade=0.85)

def roof_smoke(img, t, k, rate=3.0, life=7.0, seed=5, big=1.0):
    n = int(t * rate)
    for i in range(max(0, n - int(rate * life)), n):
        age = t - i / rate
        r = random.Random(seed * 1000 + i)
        u = min(1.0, max(0.0, age / life))
        if age < 0: continue
        x0 = r.uniform(2050, 2600)
        px = x0 + 500 * u ** 1.2 + 60 * math.sin(age + i)
        py = ROOF_Y - 1000 * u
        size = big * lerp(180, 900, u ** 0.8)
        paste(img, smoke(i, size, light=(i % 3 == 0)), px, py, alpha=min(1.0, k * 1.15 * ease(age / 0.7) * (1 - u) ** 0.5))

def window_glow(img, k, t):
    if k <= 0: return
    for i in range(18):
        x = 2050 + i * 36
        fl = 0.7 + 0.3 * math.sin(t * 9 + i)
        paste(img, glow(34, (255, 130, 50), 1.2), x, AC_TOP + 0.22 * AC_L - 0.014 * AC_L, k * fl)
    paste(img, glow(260, (255, 110, 40), 2.2), 2350, ROOF_Y + 40, k * 0.35)

def trucks(d_img, t, k):
    d = ImageDraw.Draw(d_img)
    for (x0, flip) in ((2650, 1), (80, -1)):
        d.rounded_rectangle([x0, 1380, x0 + 470, 1560], 16, fill=(58, 22, 20, int(255 * k)))
        d.rectangle([x0 + 10, 1470, x0 + 460, 1484], fill=(190, 180, 120, int(200 * k)))   # 반사띠
        d.rectangle([x0 + (330 if flip > 0 else 0), 1320, x0 + (470 if flip > 0 else 140), 1390], fill=(22, 22, 24, int(255 * k)))
        for wx in (x0 + 70, x0 + 200, x0 + 400):
            d.ellipse([wx - 40, 1530, wx + 40, 1610], fill=(10, 10, 10, int(255 * k)))
        on = (int(t * 4) + (0 if flip > 0 else 1)) % 2
        paste(d_img, glow(70, (255, 50, 40) if on else (60, 110, 255), 1.6), x0 + 235, 1370, k * 0.9)
        paste(d_img, glow(160, (255, 60, 40) if on else (60, 110, 255), 2.4), x0 + 235, 1370, k * 0.35)

def water(img, t, k):
    for (sx, sy, tx, ty) in ((2880, 1350, 2350, ROOF_Y - 20), (320, 1360, 1950, ROOF_Y - 10)):
        cx, cy = (sx + tx) / 2, min(sy, ty) - 380
        for i in range(60):
            u = ((i / 60) + t * 0.8) % 1
            x = (1 - u) ** 2 * sx + 2 * (1 - u) * u * cx + u * u * tx
            y = (1 - u) ** 2 * sy + 2 * (1 - u) * u * cy + u * u * ty
            paste(img, glow(14, (220, 230, 240), 1.2), x, y, k * 0.55)

# ---------- 장면 ----------
# 각 장면: draw(t, T) -> 월드 이미지(또는 None=검은 화면), cam(t, T, fmt) -> (cx, cy, cw), text(t, T) -> (stamp, sub, a_stamp, a_sub), card(img, fmt, t, T)
def sc_open():
    def card(img, fmt, t, T):
        a = fade(t, T, 1.0, 0.8)
        title_card(img, fmt, [("2025년 1월 28일 밤", "sans", 40, (210, 205, 195)),
                              ("김해국제공항", "serif", 84, (245, 240, 230)),
                              ("에어부산 391편 · 기내 화재", "sans", 38, AMBER)], a)
        b = fade(t - 2.4, T - 2.4, 0.8, 0.8)
        W, H = img.size
        ImageDraw.Draw(img).text((W / 2, H * (0.78 if fmt == "p" else 0.8)), "이 영상은 공개된 조사 자료를 바탕으로 재연한 것입니다",
                                 font=font("sans", "Regular", 30 if fmt == "p" else 28), fill=(170, 166, 158, int(255 * b)), anchor="mm")
    return dict(T=6.0, card=card)

def sc_apron():
    def draw(t, T): return APRON.copy()
    def cam(t, T, fmt):
        u = ease(t / T)
        return (1650, 1000, lerp(3200, 2700, u)) if fmt == "l" else (lerp(2150, 2050, u), 980, 1012)
    def text(t, T):
        if t < 4.2: return ("22:04 · 김해국제공항 계류장", "출입문이 닫혔다. 항로 혼잡으로 출발이 늦어져 비행기는 계류장에서 기다리고 있었다.", fade(t, 4.4), fade(t - .4, 4.2))
        return ("22:04 · 김해국제공항 계류장", "홍콩행 A321. 승객 170명과 승무원 6명이 타고 있었다.", 1, fade(t - 4.2, T - 4.2))
    return dict(T=8.0, draw=draw, cam=cam, text=text, warm=0.3)

Q1_AT, Q2_AT, Q3_AT = 7.5, 6.0, 4.0
def sc_cabin():
    def draw(t, T):
        img = CABIN.copy()
        s0 = 3.6
        if t > s0:
            k = ease((t - s0) / 2.5)
            paste(img, smoke(2, FOC * 1.1 / 6.5), BIN[0] - 20, BIN[1] + 10, 0.9 * k)   # 선반 틈에서 나오는 연기 기둥
            cabin_smoke(img, t - s0, rate=4.0)
            haze(img, 0.25 * clamp01((t - s0) / 8))
            fire_glow(img, t, 0.35 * clamp01((t - s0 - 2) / 3))
        return img
    def cam(t, T, fmt):
        u = ease(t / T)
        return (lerp(1600, 1730, u), lerp(860, 820, u), lerp(3200, 2200, u)) if fmt == "l" else (lerp(1650, 1760, u), 860, lerp(1012, 820, u))
    def text(t, T):
        if t < 3.8: return (None, "기내 안전 안내가 끝나고, 승객들은 출발을 기다렸다.", 0, fade(t - .3, 3.6))
        return ("22:14 · 조종실에 '화장실 연기' 경고", "뒤쪽 왼편 선반에서 '타닥' 하는 소리와 함께 연기가 새어 나왔다.", fade(t - 4.0, T - 4.0), fade(t - 4.3, T - 4.3))
    return dict(T=12.0, draw=draw, cam=cam, text=text, warm=0.8)

def sc_bin():
    def draw(t, T):
        img = CABIN.copy()
        tt = t + 8.4
        cabin_smoke(img, tt, rate=5.0)
        haze(img, 0.25 + 0.4 * clamp01(t / T))
        fire_glow(img, t, 0.6 + 0.4 * clamp01(t / T))
        embers(img, t, 0.4 + 0.6 * clamp01(t / 4))
        # 소화기를 든 승무원 (유니폼, 뒷모습으로 통로를 걸어가 선반 앞에 멈춤)
        k = clamp01(t / 2.6)
        z = lerp(3.0, 4.6, k)
        fx, fy = proj(lerp(0.0, 0.38, ease(k)), -1.6, z)
        h = FOC * 1.66 / z
        walking = k < 1
        put_crew_back(img, fx, fy, h, phase=t * 1.7, walking=walking, shade=0.85)
        paste(img, glow(int(h * .45), (255, 120, 40), 2.4), fx + h * .25, fy - h * .7, 0.22)
        return img
    def cam(t, T, fmt):
        u = ease(t / T)
        return (lerp(1720, 1790, u), lerp(820, 790, u), lerp(2000, 1500, u)) if fmt == "l" else (lerp(1760, 1800, u), 860, lerp(1000, 760, u))
    def text(t, T):
        if t < Q2_AT + 0.3: return (None, "승무원이 소화기를 들고 다가갔을 때, 연기는 이미 자욱했고 선반에서 불똥이 떨어지고 있었다.", 0, fade(t - .3, Q2_AT + .2, 0.5, 0.2))
        return (None, "승무원은 선반을 열지 않고 곧바로 기장에게 보고했다. (항공사 설명)", 0, fade(t - Q2_AT - .3, T - Q2_AT - .3))
    return dict(T=11.0, draw=draw, cam=cam, text=text, warm=1.0)

def sc_nose():
    def draw(t, T):
        img = APRON.copy()
        on = (t % 1.1) < 0.12
        bx, by = AC_X0 + 0.2 * AC_L, ROOF_Y - 6
        if on: paste(img, glow(90, (255, 40, 30), 1.6), bx, by, 1.0)
        paste(img, glow(40, (255, 220, 170), 1.5), AC_X0 + 0.055 * AC_L, AC_TOP + 0.22 * AC_L - 0.03 * AC_L, 0.5)
        roof_smoke(img, t + 3, 0.5, rate=1.5)
        return img
    def cam(t, T, fmt):
        u = ease(t / T)
        return (lerp(1000, 1100, u), 1020, lerp(1700, 1500, u)) if fmt == "l" else (lerp(900, 960, u), 1000, 900)
    def text(t, T):
        return ("22:15", "기장은 유압과 연료를 차단하고 \"Evacuate\", 비상탈출을 지시했다.", fade(t, T), fade(t - .3, T - .3))
    return dict(T=5.0, draw=draw, cam=cam, text=text, warm=0.3)

def sc_aisle():
    def draw(t, T):
        img = CABIN_DARK.copy()
        cabin_smoke(img, t + 14, rate=5.0, seed=3)
        haze(img, 0.75 + 0.15 * clamp01(t / T))
        fire_glow(img, t, 0.9)
        aisle_lights(img)
        d = ImageDraw.Draw(img)
        people = []
        for i in range(14):  # 통로에 선 승객들이 앞쪽(카메라 쪽) 출구로 이동
            r = random.Random(i)
            z = r.uniform(3.2, 13.0) - 0.55 * t * (1 if t > 0.8 else 0)
            people.append((z, i, r))
        for z, i, r in sorted(people, reverse=True):   # 먼 사람부터
            if False: pass
            if z < 2.4: continue
            x = r.uniform(-0.2, 0.2)
            fx, fy = proj(x, -1.6, z)
            put_person(img, fx, fy, FOC * r.uniform(1.55, 1.8) / z, i, back=False, phase=t * 1.7 + i * 0.37,
                       walking=t > 0.8, shade=lerp(0.78, 0.5, clamp01((z - 3) / 10)))
        return img
    def cam(t, T, fmt):
        sh = 6 * math.sin(t * 13) * math.sin(t * 7)
        return (1600 + sh, 880 + sh * .5, 2600) if fmt == "l" else (1600 + sh, 880, 1012)
    def text(t, T):
        if t < Q3_AT + 0.3: return (None, "승객들이 일어나 통로로 몰렸다.", 0, fade(t - .2, Q3_AT + .2, 0.5, 0.2))
        return (None, "기내방송은 없었다는 승객 증언과, 대피가 긴박해 방송하지 못했다는 항공사 설명이 엇갈린다.", 0, fade(t - Q3_AT - .3, T - Q3_AT - .3))
    return dict(T=7.0, draw=draw, cam=cam, text=text, warm=1.0)

def sc_exterior():
    def draw(t, T):
        img = APRON.copy()
        window_glow(img, 0.9, t)
        roof_smoke(img, t + 6, 1.0, rate=3.5, big=1.2)
        for i, n in enumerate((1, 2, 3, 4)):
            door_open(img, n, clamp01((t - 0.3 - i * 0.25) / 0.7))      # 문이 먼저 열리고
        d = ImageDraw.Draw(img)
        for i, n in enumerate((1, 2, 3, 4)):
            k = ease((t - 1.1 - i * 0.25) / 1.0)                        # 그다음 슬라이드가 펼쳐진다
            if k > 0: slide(d, n, k, smoky=0.15 * (n >= 3))
        for i, n in enumerate((1, 2, 3, 4)):
            sliders(d, n, t - 2.3 - i * 0.25, 1)
        return img
    def cam(t, T, fmt):
        # 넓은 화면 → 2.5~6.5초 슬라이드 가까이(앉아서 팔을 앞으로 뻗고 내려오는 자세) → 다시 넓게
        zx, zy = DOORS_L[2][0] - 230, 1330
        k = ease((t - 2.0) / 1.2) * (1 - ease((t - 6.6) / 1.4))
        if fmt == "l":
            return (lerp(1650, zx, k), lerp(1050, zy, k), lerp(3100, 1150, k))
        return (lerp(1400, zx, k), lerp(1050, zy, k), lerp(1012, 620, k))
    def text(t, T):
        if 2.4 < t < 6.6: return (None, None, 0, 0)          # 가까이 비추는 동안은 자막 없이 그림으로만
        if t < 6.0: return (None, "R1을 제외한 일곱 개 출구에서 슬라이드가 펼쳐졌다. 일부 비상구는 비상구 좌석 승객이 열었다.", 0, fade(t - .4, 2.4, 0.5, 0.4))
        if t < 6.6: return (None, None, 0, 0)
        return ("22:17", "소방차가 도착해 176명 전원 탈출을 확인했다. 기장은 객실을 확인한 뒤 마지막으로 나왔다.", fade(t - 6, T - 6), fade(t - 6.3, T - 6.3))
    return dict(T=12.0, draw=draw, cam=cam, text=text, warm=0.5)

def sc_fire():
    def draw(t, T):
        img = APRON.copy()
        window_glow(img, 1.0, t)
        for n in (1, 2, 3, 4): door_open(img, n, 1.0)
        dd = ImageDraw.Draw(img)
        for n in (1, 2, 3, 4): slide(dd, n, 1.0, smoky=0.35)
        trucks(img, t, 1.0)
        for i, x in enumerate(range(1900, 2700, 90)):
            flame(img, x, ROOF_Y + 10, 70 + 30 * math.sin(i), t, seed=i, k=0.9)
        roof_smoke(img, t + 7, 1.0, rate=3.0, big=1.3)
        water(img, t, 0.9)
        return img
    def cam(t, T, fmt):
        u = ease(t / T)
        return (1650, lerp(980, 1000, u), lerp(3200, 3000, u)) if fmt == "l" else (lerp(2250, 2200, u), 1000, 1012)
    def text(t, T):
        return ("22:20 진화 시작 · 23:31 진화 완료", "불은 동체 윗부분으로 번졌고, 진화에는 1시간 넘게 걸렸다. 기체는 전소됐다.", fade(t, T), fade(t - .3, T - .3))
    return dict(T=8.0, draw=draw, cam=cam, text=text, warm=0.6)

def sc_invest():
    rows = ["선반 근처 보조배터리 잔해에서\n전기적으로 녹은 흔적이 다수 발견됐다",
            "배터리 내부 합선(절연파괴)으로\n처음 불이 붙었을 가능성",
            "항공기 배선과 조명에서는\n발화 관련 흔적이 나오지 않았다"]
    def card(img, fmt, t, T):
        W, H = img.size; d = ImageDraw.Draw(img)
        a = fade(t, T, 0.6, 0.6)
        p = fmt == "p"
        y0 = 360 if p else 170
        d.text((W / 2, y0), "조사", font=font("serif", "Bold", 72 if p else 60), fill=(245, 240, 230, int(255 * a)), anchor="mm")
        d.text((W / 2, y0 + (80 if p else 64)), "국립과학수사연구원 감정 결과 · 2025년 3월", font=font("sans", "Regular", 30 if p else 26), fill=(170, 166, 158, int(255 * a)), anchor="mm")
        d.line([(W / 2 - 60, y0 + (130 if p else 104)), (W / 2 + 60, y0 + (130 if p else 104))], fill=AMBER + (int(255 * a),), width=3)
        for i, s in enumerate(rows):
            b = a * ease((t - 0.6 - i * 0.7) / 0.6)
            y = (y0 + 300 + i * 230) if p else (y0 + 230 + i * 150)
            d.multiline_text((W / 2, y), s, font=font("sans", "Medium", 40 if p else 34), fill=(236, 232, 224, int(255 * b)), anchor="mm", align="center", spacing=14)
        c = a * ease((t - 3.4) / 0.6)
        yb = 1480 if p else 900
        d.multiline_text((W / 2, yb), "2025년 3월부터 보조배터리는 기내 선반에 둘 수 없다.\n몸에 지니거나 좌석 앞주머니에 보관한다.",
                         font=font("sans", "Medium", 34 if p else 30), fill=AMBER + (int(255 * c),), anchor="mm", align="center", spacing=12)
    return dict(T=8.0, card=card)

LESSONS = [
    ("선반의 소리·냄새·연기는\n즉시 보고한다", "'타닥' 소리, 타는 냄새, 선반 틈 연기는 리튬배터리 화재의 신호다.\n조종실은 객실을 볼 수 없다."),
    ("진화와 탈출을\n빠르게 판단한다", "초기라면 장비를 갖춰 신속히 진화한다.\n연기가 자욱하면 진화를 고집하지 않고 탈출을 준비한다."),
    ("방송이 없어도\n목소리로 지휘한다", "큰 구령과 손짓으로 화재 반대쪽 출구를 가리키고,\n비상구 좌석 승객에게 개방을 맡긴다."),
    ("예방은\n탑승 전부터", "보조배터리 선반 보관 금지와 단자 절연을 안내하고,\n선반 주변의 열과 냄새를 수시로 살핀다."),
]
def sc_lessons():
    def card(img, fmt, t, T):
        W, H = img.size; d = ImageDraw.Draw(img); p = fmt == "p"
        per = T / len(LESSONS); i = min(int(t / per), len(LESSONS) - 1); u = t - i * per
        a = fade(u, per, 0.5, 0.5)
        title, body = LESSONS[i]
        d.text((W / 2, H * (0.33 if p else 0.24)), f"교훈 {i + 1} / {len(LESSONS)}", font=font("sans", "Medium", 30 if p else 26), fill=AMBER + (int(255 * a),), anchor="mm")
        d.multiline_text((W / 2, H * (0.43 if p else 0.42)), title, font=font("serif", "Bold", 68 if p else 60), fill=(245, 240, 230, int(255 * a)), anchor="mm", align="center", spacing=18)
        f = font("sans", "Regular", 34 if p else 30)
        if p: body = body.replace(", ", ",\n").replace(". ", ".\n")
        d.multiline_text((W / 2, H * (0.6 if p else 0.66)), body, font=f, fill=(214, 210, 202, int(255 * a)), anchor="mm", align="center", spacing=16)
    return dict(T=16.0, card=card)

def sc_end():
    def card(img, fmt, t, T):
        a = fade(t, T, 0.8, 0.8)
        title_card(img, fmt, [("에어부산 391편", "serif", 60, (245, 240, 230)),
                              ("즉시 보고 · 빠른 판단 · 목소리 지휘 · 예방", "sans", 32, AMBER),
                              (" ", "sans", 20, (0, 0, 0)),
                              ("출처  항공철도사고조사위원회 예비보고서 (2025. 3)\n국립과학수사연구원 감정 결과 (2025. 3)\n국토교통부 보조배터리 기내 안전관리 표준안", "sans", 26, (170, 166, 158)),
                              (" ", "sans", 20, (0, 0, 0)),
                              ("공개 자료를 바탕으로 한 재연이며 실제 영상이 아닙니다.\n최종 조사보고서에서 내용이 바뀔 수 있습니다.", "sans", 24, (150, 146, 140))], a)
    return dict(T=5.0, card=card)

SCENES = [sc_open(), sc_apron(), sc_cabin(), sc_bin(), sc_nose(), sc_aisle(), sc_exterior(), sc_fire(), sc_invest(), sc_lessons(), sc_end()]
NAMES = ["open", "apron", "cabin", "bin", "nose", "aisle", "exterior", "fire", "invest", "lessons", "end"]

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
            img = grade(img, warm=S.get("warm", 0), grain=6).convert("RGBA")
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
    print("퀴즈1", st["cabin"] + Q1_AT, "| 퀴즈2", st["bin"] + Q2_AT, "| 퀴즈3", st["aisle"] + Q3_AT)
    if "--plan" in sys.argv: sys.exit()
    if "--still" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--still") + 1].split(",")]
        for g in ts:
            i, t = at(g); fr = frame(i, t)
            fr["p"].convert("RGB").save(f"/tmp/still_p_{g}.png"); fr["l"].convert("RGB").save(f"/tmp/still_l_{g}.png")
        sys.exit()
    w = Writer({"p": sys.argv[1], "l": sys.argv[2]})
    rng_ = range(len(SCENES))
    if "--range" in sys.argv:   # 장면 일부만 (병렬 렌더링 후 이어 붙이기용)
        a_, b_ = map(int, sys.argv[sys.argv.index("--range") + 1].split(","))
        rng_ = range(a_, b_)
    for i in rng_:
        S = SCENES[i]
        for f in range(int(round(S["T"] * FPS))):
            fr = frame(i, f / FPS)
            w.write("p", fr["p"]); w.write("l", fr["l"])
        print("완료 장면", NAMES[i], flush=True)
    w.close()
    print("완료", total)
