"""일본항공(JAL) 516편 하네다 활주로 충돌 사고 - 객실승무원 훈련용 재구성 애니메이션 (1080x1920, 30fps)
render.py(사고사례 #01)와 같은 세로 레이아웃·상단 자막 스타일을 따른다.
실제 사고이므로 반전/코믹 요소 없이 교육용으로 구성.
사실 근거: 일본 운수안전위원회(JTSB) 중간보고서(2024. 12. 25, JA722A·JA13XJ).
사용법: python3 render_jl516.py out.mp4
"""
import math, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
OUT = sys.argv[1] if len(sys.argv) > 1 else "jl516_training.mp4"
FB = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
FBo = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FR = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
SOURCE = "출처 JTSB 중간보고서(2024)"
_fc = {}
def F(path, size):
    k = (path, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(path, size, index=1)
    return _fc[k]

YEL = (255, 210, 31); WHT = (255, 255, 255); RED = (235, 70, 60)
GRN = (80, 210, 120); GRY = (150, 160, 175); ORG = (255, 140, 40)
BG_TOP = (10, 18, 34); BG_BOT = (22, 34, 58)

def ease(t): t = max(0, min(1, t)); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def clamp01(t): return max(0.0, min(1.0, t))

def gradient():
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(lerp(a, b, t)) for a, b in zip(BG_TOP, BG_BOT)))
    return im
BASE = gradient()

# ---------- 텍스트 (render.py와 같은 규격) ----------
def text(img, xy, s, font, fill=WHT, alpha=1.0, anchor="mm", stroke=0, align="center", spacing=14):
    if alpha <= 0: return
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.multiline_text(xy, s, font=font, fill=fill + (255,), anchor=anchor, align=align,
                     stroke_width=stroke, stroke_fill=(0, 0, 0, 255), spacing=spacing)
    if alpha < 1:
        a = layer.getchannel("A").point(lambda v: int(v * alpha)); layer.putalpha(a)
    img.alpha_composite(layer)

def caption(img, parts, alpha=1.0, y=230):
    f = F(FB, 66)
    total = sum(f.getlength(s) for s, _ in parts)
    x = (W - total) / 2
    for s, c in parts:
        text(img, (x, y), s, f, c, alpha, anchor="lm", stroke=8)
        x += f.getlength(s)

def bottom(img, s, alpha=1.0, color=WHT):
    text(img, (W / 2, 1560), s, F(FBo, 46), color, alpha, stroke=4, spacing=18)

def note(img, s, alpha=1.0, color=GRY):
    text(img, (W / 2, 1710), s, F(FBo, 31), color, alpha)

def footer(img):
    text(img, (W / 2, 1855), "교육용 재구성 애니메이션 · 실제 사고 영상 아님 · " + SOURCE,
         F(FR, 26), GRY, 0.9)

def paste_rot(img, sprite, cx, cy, deg):
    r = sprite.rotate(deg, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(r, (int(cx - r.width / 2), int(cy - r.height / 2)))

def overlay(img, fn):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); fn(ImageDraw.Draw(lay)); img.alpha_composite(lay)

# ---------- 위에서 본 비행기 (기수 오른쪽) ----------
def plane_top(L, color, alpha=255):
    h = int(L * 0.95)
    im = Image.new("RGBA", (L, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = color + (alpha,); cy = h / 2; fw = L * 0.055
    d.polygon([(L * .47, cy), (L * .60, cy), (L * .40, cy - h * .47), (L * .34, cy - h * .47)], fill=c)
    d.polygon([(L * .47, cy), (L * .60, cy), (L * .40, cy + h * .47), (L * .34, cy + h * .47)], fill=c)
    d.polygon([(L * .06, cy), (L * .16, cy), (L * .07, cy - h * .17), (L * .03, cy - h * .17)], fill=c)
    d.polygon([(L * .06, cy), (L * .16, cy), (L * .07, cy + h * .17), (L * .03, cy + h * .17)], fill=c)
    d.rounded_rectangle([L * .02, cy - fw, L * .90, cy + fw], int(fw), fill=c)
    d.pieslice([L * .82, cy - fw, L * .98, cy + fw], -90, 90, fill=c)
    eng = tuple(max(0, v - 45) for v in color) + (alpha,)
    for s in (-1, 1):
        y = cy + s * h * .2
        d.rounded_rectangle([L * .46, y - L * .022, L * .56, y + L * .022], int(L * .02), fill=eng)
    return im

JAL = plane_top(300, (238, 240, 246))
DHC = plane_top(130, (210, 214, 222))

def fire(d, cx, cy, k, seed, spread=60, n=16, size=(12, 34)):
    """불덩이: k = 세기(0~1)"""
    if k <= 0: return
    rnd = random.Random(seed)
    for i in range(n):
        r = rnd.uniform(*size) * min(1, k * 1.4)
        x = cx + rnd.uniform(-spread, spread) * 0.6
        y = cy + rnd.uniform(-spread, spread) * 0.45 - k * 18 * rnd.random()
        col = ORG if i % 3 else RED
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (int(210 * min(1, k * 1.8)),))

def person(d, x, y, col, r=13):
    d.ellipse([x - r, y - r, x + r, y + r], fill=col + (255,), outline=(0, 0, 0, 255), width=3)

# ================= 장면 =================
def s_title(img, t, T):
    a = ease(t / 0.8)
    text(img, (W / 2, 560), "JAPAN AIRLINES 516", F(FB, 92), YEL, a, stroke=6)
    text(img, (W / 2, 800), "일본항공 516편\n활주로 충돌 사고", F(FB, 84), WHT, a, stroke=5, spacing=20)
    text(img, (W / 2, 1010), "2024. 1. 2 · 도쿄 하네다공항", F(FBo, 40), GRY, ease((t - 0.6) / 0.8))
    aa = ease((t - 1.2) / 0.8)
    if aa > 0:
        overlay(img, lambda d: d.rounded_rectangle([250, 1110, 830, 1190], 40, fill=YEL + (int(255 * aa),)))
        text(img, (W / 2, 1150), "객실승무원 안전훈련 사례", F(FB, 38), (20, 20, 20), aa)
    text(img, (W / 2, 1450), "해상보안청 항공기 희생자 다섯 분의 명복을 빕니다", F(FR, 36), WHT, ease((t - 2.2) / 1.0) * 0.85)

def s_overview(img, t, T):
    caption(img, [("사고 ", WHT), ("개요", YEL)], ease(t / 0.5))
    rows = [("기종", "에어버스 A350-900"), ("구간", "신치토세 → 하네다"), ("활주로", "C활주로 (34R) 착륙 중"),
            ("탑승", "379명 (승객 367 · 승무원 12)"), ("객실", "객실승무원 9명"), ("결과", "379명 전원 탈출")]
    for i, (k, v) in enumerate(rows):
        a = ease((t - 0.4 - i * 0.45) / 0.5)
        if a <= 0: continue
        y = 470 + i * 150; dx = (1 - a) * 60
        overlay(img, lambda d: d.rounded_rectangle([110 + dx, y, 970 + dx, y + 120], 24, fill=(255, 255, 255, int(28 * a))))
        text(img, (170 + dx, y + 60), k, F(FB, 42), GRN if k == "결과" else YEL, a, anchor="lm")
        text(img, (350 + dx, y + 60), v, F(FBo, 42), WHT, a, anchor="lm")

# ---------- 활주로 충돌 (위에서 본 모습) ----------
RW0, RW1 = 840, 1060
HIT_T = 2.2   # 장면 안 충돌 시점(초)
def runway(img):
    d = ImageDraw.Draw(img)
    d.rectangle([0, RW0 - 90, W, RW1 + 90], fill=(38, 52, 48))       # 잔디
    d.rectangle([0, RW0, W, RW1], fill=(58, 61, 66))
    d.rectangle([0, RW0, W, RW0 + 6], fill=(230, 230, 230)); d.rectangle([0, RW1 - 6, W, RW1], fill=(230, 230, 230))
    for x in range(0, W, 110):
        d.rectangle([x, (RW0 + RW1) / 2 - 4, x + 55, (RW0 + RW1) / 2 + 4], fill=(230, 230, 230))
    text(img, (W / 2, RW1 + 150), "하네다공항 C활주로 (34R)", F(FBo, 30), GRY)

def s_collision(img, t, T):
    runway(img)
    caption(img, [("17:47 ", WHT), ("활주로 충돌", RED)])
    cy = (RW0 + RW1) / 2
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    hx = 430
    if t < HIT_T:
        paste_rot(img, DHC, hx + 40, cy, 0)
        text(img, (hx + 40, RW0 - 50), "해상보안청 항공기\n(활주로 위 정지)", F(FBo, 28), YEL, ease(t / 0.5), spacing=8)
        x = lerp(-180, hx - 90, t / HIT_T)
        paste_rot(img, JAL, x, cy, 0)
        text(img, (x, RW1 + 60), "JAL 516", F(FBo, 28), WHT)
    else:
        u = t - HIT_T
        s = 1 - (1 - clamp01(u / (T - HIT_T - 1.0))) ** 2.2          # 감속
        x = lerp(hx - 90, 820, s); y = cy + 40 * s
        fire(d, hx + 40, cy, 1 - 0.5 * clamp01(u / 6), 7, spread=120, n=26)   # 해상보안청기 잔해 화재
        for k in range(10):                                              # 미끄러진 자국의 불길
            px = lerp(hx, x - 80, k / 10)
            fire(d, px, cy + 20 * (k / 10) * s, 0.5 * (1 - k / 14), 30 + k, spread=40, n=5, size=(8, 20))
        img.alpha_composite(lay); lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        paste_rot(img, JAL, x, y, -6 * s)
        fire(d, x - 10, y - 55, 0.9, 50 + int(u * 6) % 3, spread=70, n=12)
        fire(d, x - 10, y + 60, 0.9, 60 + int(u * 6) % 3, spread=70, n=12)
        if u < 0.4:
            d.rectangle([0, 0, W, H], fill=(255, 255, 255, int(170 * (1 - u / 0.4))))
        text(img, (W / 2, 520), "정지까지 약 47초", F(FB, 52), WHT, ease((u - 1.0) / 0.5), stroke=4)
        text(img, (W / 2, 590), "(시간 압축)", F(FBo, 28), GRY, ease((u - 1.0) / 0.5))
    img.alpha_composite(lay)
    if t < HIT_T + 0.4:
        bottom(img, "해상보안청 항공기가 관제 지시를\n이륙 허가로 오해해 활주로에 들어가 대기", ease((t - 0.3) / 0.5))
    else:
        bottom(img, "착지 직후 충돌 · 화염에 휩싸인 채\n활주로를 미끄러진 뒤 정지", ease((t - HIT_T - 0.6) / 0.5), YEL)
        note(img, "해상보안청 항공기 탑승자 6명 중 5명 사망", ease((t - HIT_T - 3.0) / 0.5))

# ---------- 객실 평면도 (A350, 기수 오른쪽 · 위쪽이 왼편 L) ----------
FX0, FX1, FY0, FY1 = 110, 990, 760, 960
DX = {1: 890, 2: 720, 3: 470, 4: 215}
def door_xy(n, side):
    return DX[n], (FY0 if side == "L" else FY1)

def cabin(img, doors=None, smoke=0.0, fires=(), eng=0.0, t=0.0, hl=None, smoke_x=470):
    """doors: {'L1': 'open'|'block'} · fires: 불이 보이는 문 · eng: 오른쪽 엔진 회전 표시"""
    doors = doors or {}
    d = ImageDraw.Draw(img)
    d.polygon([(560, FY0), (420, 470), (360, 470), (470, FY0)], fill=(70, 82, 105, 255))
    d.polygon([(560, FY1), (420, 1250), (360, 1250), (470, FY1)], fill=(70, 82, 105, 255))
    d.rounded_rectangle((430, 540, 520, 580), 16, fill=(95, 105, 125, 255))
    d.rounded_rectangle((430, 1140, 520, 1180), 16, fill=(95, 105, 125, 255))
    d.polygon([(FX0 + 20, FY0 + 25), (60, 700), (30, 700), (FX0 - 5, FY0 + 30)], fill=(200, 206, 216, 255))
    d.polygon([(FX0 + 20, FY1 - 25), (60, 1020), (30, 1020), (FX0 - 5, FY1 - 30)], fill=(200, 206, 216, 255))
    d.rounded_rectangle([FX0, FY0, FX1 - 60, FY1], 30, fill=(200, 206, 216, 255))
    d.pieslice([FX1 - 160, FY0, FX1, FY1], -90, 90, fill=(200, 206, 216, 255))
    for x in range(160, 860, 26):
        if abs(x - 470) < 24 or abs(x - 720) < 24 or abs(x - 215) < 24: continue
        for y in (790, 815, 845, 870, 905, 930):
            d.rectangle([x, y, x + 14, y + 12], fill=(120, 130, 150, 255))
    text(img, (FX1 + 30, 860), "기수", F(FBo, 26), GRY, anchor="lm") if FX1 + 60 < W else None
    if eng > 0:   # 꺼지지 않은 오른쪽 엔진
        a = int(255 * eng)
        for k in range(3):
            ang = t * 9 + k * 2.1
            d.line([(475, 1160), (475 + 30 * math.cos(ang), 1160 + 30 * math.sin(ang))], fill=WHT + (a,), width=4)
        text(img, (610, 1180), "오른쪽 엔진\n계속 회전", F(FBo, 26), RED, eng, anchor="lm", spacing=6)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    for i, k in enumerate(fires):
        x, y = door_xy(int(k[1]), k[0])
        fire(ld, x, y - 95 if k[0] == "L" else y + 95, 0.85, 100 + i * 7 + int(t * 5) % 3, spread=70, n=12)
    if smoke > 0:   # smoke_x 근처에서 퍼지는 연기 (기본: 3번 문)
        rnd = random.Random(3)
        for i in range(40):
            sx = rnd.uniform(120, 900); sy = rnd.uniform(FY0 + 15, FY1 - 15)
            near = 1 - min(1, abs(sx - smoke_x) / 700)
            a = clamp01(smoke * 1.6 - (1 - near) * 0.9)
            if a > 0:
                r = rnd.uniform(26, 50)
                ld.ellipse([sx - r, sy - r * .6, sx + r, sy + r * .6], fill=(120, 125, 135, int(150 * a)))
    img.alpha_composite(lay)
    d = ImageDraw.Draw(img)
    for n in DX:
        for side in ("L", "R"):
            x, y = door_xy(n, side); key = f"{side}{n}"; st = doors.get(key)
            col = {"open": GRN, "block": RED}.get(st, (40, 50, 70))
            if st == "open":
                sl = -1 if side == "L" else 1
                d.polygon([(x - 18, y), (x + 18, y), (x + 30, y + sl * 150), (x - 30, y + sl * 150)], fill=YEL + (230,))
            d.rectangle([x - 20, y - 8, x + 20, y + 8], fill=col + (255,))
            if st == "block":
                d.line([(x - 14, y - 14), (x + 14, y + 14)], fill=WHT + (255,), width=5)
                d.line([(x - 14, y + 14), (x + 14, y - 14)], fill=WHT + (255,), width=5)
            lab_y = y - 40 if side == "L" else y + 40
            if st == "open": lab_y = y - 190 if side == "L" else y + 190
            text(img, (x, lab_y), key, F(FB if key == hl else FBo, 30 if key == hl else 26),
                 YEL if key == hl else GRY)
    if hl:
        x, y = door_xy(int(hl[1]), hl[0])
        pulse = 0.5 + 0.5 * math.sin(t * 6)
        d.ellipse([x - 40, y - 40, x + 40, y + 40], outline=YEL + (int(140 + 115 * pulse),), width=5)

def flow(d, key, t, rate=1.2, n=5):
    """열린 문의 슬라이드를 따라 내려가는 승객"""
    x, y = door_xy(int(key[1]), key[0]); sl = -1 if key[0] == "L" else 1
    for k in range(n):
        p = (t * rate + k / n) % 1
        person(d, x + 6 * math.sin(k), y + sl * (20 + 160 * p), WHT, 11)

def s_comms(img, t, T):
    caption(img, [("연락이 ", WHT), ("끊기다", RED)])
    cabin(img, t=t)
    d = ImageDraw.Draw(img)
    person(d, 300, 800, YEL); text(img, (300, 690), "후방 승무원", F(FBo, 26), YEL)
    person(d, 860, 800, YEL); text(img, (860, 690), "앞쪽·조종실", F(FBo, 26), YEL)
    for x in range(330, 830, 34):
        d.line([(x, 860), (x + 16, 860)], fill=WHT + (200,), width=4)
    cx = 580
    d.ellipse([cx - 30, 830, cx + 30, 890], fill=RED + (255,))
    d.line([(cx - 13, 847), (cx + 13, 873)], fill=WHT + (255,), width=6); d.line([(cx - 13, 873), (cx + 13, 847)], fill=WHT + (255,), width=6)
    rows = ["인터폰 · 고장", "기내방송 · 작동 안 함", "비상탈출 신호 · 작동 안 함"]
    for i, s in enumerate(rows):
        a = ease((t - 0.5 - i * 0.6) / 0.5)
        if a <= 0: continue
        y = 1130 + i * 95
        overlay(img, lambda dd: dd.rounded_rectangle([200, y - 38, 880, y + 38], 30, fill=(255, 255, 255, int(26 * a))))
        overlay(img, lambda dd: (dd.ellipse([228, y - 22, 272, y + 22], fill=RED + (int(255 * a),)),
                                 dd.line([(240, y - 10), (260, y + 10)], fill=WHT + (int(255 * a),), width=5),
                                 dd.line([(240, y + 10), (260, y - 10)], fill=WHT + (int(255 * a),), width=5)))
        text(img, (300, y), s, F(FBo, 38), WHT, a, anchor="lm")
    if t < COMMS_PAUSE + 0.3:
        bottom(img, "기체가 멈췄지만 앞뒤 승무원 연락 두절\n조종실은 창밖 화재를 볼 수 없음", ease((t - 2.0) / 0.5))
    else:
        u = t - COMMS_PAUSE - 0.3
        for k in range(3):     # 육성 지휘: 소리 파동
            r = 30 + ((u * 60 + k * 40) % 120)
            d.arc([300 - r, 800 - r, 300 + r, 800 + r], -60, 60, fill=YEL + (int(255 * (1 - (r - 30) / 120)),), width=4)
        bottom(img, "뒤쪽 승무원끼리 소리쳐 정보를 주고받고\n각자 담당 문 창밖을 확인", ease(u / 0.5), YEL)
        note(img, "메가폰은 소음에 묻혀 육성으로 지휘 · 기장 지시도 육성으로 전달", ease((u - 1.2) / 0.5))
COMMS_T, COMMS_PAUSE = 11.0, 5.2

FIRE_DOORS = ["L2", "R2", "L3", "R3", "R4"]
def s_doors(img, t, T):
    caption(img, [("창밖에 ", WHT), ("불", RED)])
    beatB, beatC = DOORS_PAUSE + 0.3, 8.0
    st = {}
    if t >= beatB: st.update({k: "block" for k in FIRE_DOORS})
    if t >= beatC: st.update({"L1": "open", "R1": "open"})
    cabin(img, doors=st, fires=FIRE_DOORS if t > 0.8 else (), eng=ease((t - 2.0) / 0.6), t=t, smoke=0.25 * clamp01(t / T))
    d = ImageDraw.Draw(img)
    if t >= beatC:
        flow(d, "L1", t); flow(d, "R1", t)
        text(img, (W / 2, 1385), "정지 후 약 3분 · L1·R1 개방", F(FB, 40), GRN, ease((t - beatC) / 0.4), stroke=3)
    if t < beatB:
        bottom(img, "L2·R2·L3·R3·R4 창밖에 불길\n승객들은 \"문을 열어 달라\"고 외침", ease((t - 1.0) / 0.5))
    elif t < beatC:
        bottom(img, "승무원들은 이 다섯 문을 열지 않고\n문 앞을 지키며 앞쪽 출구로 유도", ease((t - beatB) / 0.5), YEL)
        note(img, "R2·R3는 꺼지지 않은 오른쪽 엔진의 위험구역이기도 했음", ease((t - beatB - 1.0) / 0.5))
    else:
        bottom(img, "앞쪽 두 문으로\n승객 약 340~350명 탈출", ease((t - beatC - 0.5) / 0.5))
DOORS_T, DOORS_PAUSE = 13.0, 4.6

def s_l4(img, t, T):
    caption(img, [("L4", YEL), (", 스스로 내린 판단", WHT)])
    open_t = L4_PAUSE + 0.6
    st = {k: "block" for k in FIRE_DOORS}; st.update({"L1": "open", "R1": "open"})
    if t >= open_t: st["L4"] = "open"
    cabin(img, doors=st, fires=FIRE_DOORS, eng=1.0, t=t, smoke=0.25 + 0.6 * clamp01(t / T), hl="L4")
    d = ImageDraw.Draw(img)
    flow(d, "L1", t); flow(d, "R1", t)
    checks = ["화재 없음", "연료 누출 없음", "슬라이드 펼칠 공간 있음"]
    for i, s in enumerate(checks):
        a = ease((t - 1.6 - i * 0.7) / 0.4)
        if a <= 0: continue
        y = 1300 + i * 55
        d.ellipse([300, y - 16, 332, y + 16], fill=GRN + (int(255 * a),))
        text(img, (346, y), s, F(FBo, 34), WHT, a, anchor="lm")
    text(img, (300, 1238), "L4 창밖 확인", F(FB, 34), YEL, ease((t - 1.2) / 0.4), anchor="lm")
    if t < open_t:
        bottom(img, "앞쪽 소식도, 탈출 지시도 들리지 않음\n연기는 점점 짙어짐", ease((t - 0.3) / 0.5))
    else:
        u = t - open_t
        flow(d, "L4", u, rate=0.9, n=3)
        text(img, (W / 2, 1472), "정지 후 약 7분 · L4 개방", F(FB, 40), GRN, ease(u / 0.4), stroke=3)
        bottom(img, "창밖 조건을 근거로 스스로 판단해 개방\n승객 약 20~30명 탈출", ease((u - 0.4) / 0.5), YEL)
        note(img, "기장은 남은 승객을 확인한 뒤 17:58 마지막으로 L4로 탈출", ease((u - 2.0) / 0.5))
L4_T, L4_PAUSE = 12.0, 4.4

def s_result(img, t, T):
    caption(img, [("379명 ", YEL), ("전원 탈출", WHT)])
    rows = [("L1 · R1", 345, GRN, "약 340~350명"), ("L4", 25, GRN, "약 20~30명"), ("L2·R2·L3·R3·R4", 0, RED, "열지 않음")]
    for i, (k, v, c, lab) in enumerate(rows):
        a = ease((t - 0.4 - i * 0.5) / 0.5)
        if a <= 0: continue
        y = 560 + i * 230
        text(img, (130, y), k, F(FB, 42), c, a, anchor="lm")
        w = 820 * (v / 350) * ease((t - 0.6 - i * 0.5) / 1.2)
        overlay(img, lambda d: d.rounded_rectangle([130, y + 50, 950, y + 110], 20, fill=(255, 255, 255, int(24 * a))))
        if w > 4:
            overlay(img, lambda d: d.rounded_rectangle([130, y + 50, 130 + max(w, 40), y + 110], 20, fill=c + (int(255 * a),)))
        text(img, (950, y), lab, F(FBo, 38), WHT, a, anchor="rm")
    bottom(img, "출구 8개 중 3개만으로\n승객과 승무원 379명 모두 탈출", ease((t - 1.8) / 0.5))
    note(img, "탈출이 끝나고 약 2분 뒤 L3 부근까지 불길 · 기체 전소", ease((t - 3.5) / 0.5), YEL)

LESSONS = [
    ("1", "연락이 끊겨도 판단은 계속", "인터폰·방송이 안 되면 장비에 매달리지 말고\n가까운 승무원과 육성으로 정보 공유\n조종실은 객실 밖을 볼 수 없다"),
    ("2", "창밖이 문을 여닫는 근거", "화재·연료 누출·장애물·공간을 확인\n위험한 문은 승객이 요구해도 열지 않고\n문 앞을 지키며 다른 출구로 유도"),
    ("3", "지시가 없어도 탈출 개시", "생명이 위험하고 출구가 안전하다면\n회사 권한 규정에 따라 스스로 개시\n(소속 항공사 절차 확인)"),
    ("4", "짐 없이, 낮게, 끝까지", "짐은 두고 낮은 자세로 이동\n좌석 근처에 남은 승객까지 확인\n탈출 후 기체에서 멀리 이동"),
]
def s_lessons(img, t, T):
    caption(img, [("객실승무원 ", WHT), ("교훈", YEL)])
    per = T / len(LESSONS)
    i = min(int(t / per), len(LESSONS) - 1); u = t - i * per
    a = ease(u / 0.4) * (1 - ease((u - per + 0.35) / 0.35))
    dy = (1 - ease(u / 0.4)) * 40
    def card(d):
        d.rounded_rectangle([90, 520 + dy, 990, 1380 + dy], 40, fill=(255, 255, 255, int(20 * a)),
                            outline=YEL + (int(255 * a),), width=4)
        d.ellipse([W / 2 - 75, 590 + dy, W / 2 + 75, 740 + dy], fill=YEL + (int(255 * a),))
    overlay(img, card)
    n, title, body = LESSONS[i]
    text(img, (W / 2, 662 + dy), n, F(FB, 90), (20, 20, 20), a)
    text(img, (W / 2, 860 + dy), title, F(FB, 58), WHT, a, stroke=3)
    text(img, (W / 2, 1100 + dy), body, F(FBo, 40), (225, 230, 240), a, spacing=24)
    d = ImageDraw.Draw(img)
    for k in range(len(LESSONS)):
        c = YEL if k == i else (90, 100, 120)
        d.ellipse([W / 2 - 75 + k * 45, 1460, W / 2 - 55 + k * 45, 1480], fill=c + (255,))

def s_end(img, t, T):
    a = ease(t / 0.8)
    text(img, (W / 2, 720), "일본항공 516편", F(FB, 64), WHT, a)
    text(img, (W / 2, 830), "육성 소통 · 창밖 확인 · 스스로 판단", F(FBo, 42), YEL, a)
    text(img, (W / 2, 1120), "출처\n일본 운수안전위원회(JTSB)\n항공사고 조사 중간보고서 (2024. 12. 25)", F(FR, 36), GRY, ease((t - 0.6) / 0.8), spacing=16)
    text(img, (W / 2, 1360), "이 영상은 공개 조사 결과를 바탕으로 만든\n교육용 재구성 애니메이션이며 실제 영상이 아닙니다\n최종보고서에서 일부 내용이 바뀔 수 있습니다",
         F(FR, 32), GRY, ease((t - 1.0) / 0.8), spacing=14)

# (장면 함수, 길이초, 앞 페이드, 뒤 페이드)
SCENES = [
    (s_title, 5.0, True, True),
    (s_overview, 6.5, True, True),
    (s_collision, 11.0, True, True),
    (s_comms, COMMS_T, True, True),
    (s_doors, DOORS_T, True, False),
    (s_l4, L4_T, False, True),
    (s_result, 8.0, True, True),
    (s_lessons, 20.0, True, True),
    (s_end, 5.0, True, True),
]

def starts():
    out, acc = {}, 0.0
    for fn, T, *_ in SCENES:
        out[fn.__name__] = acc; acc += T
    return out, acc

def main():
    st, total = starts()
    print("장면 시작(초):", {k: round(v, 1) for k, v in st.items()}, "총", total)
    print("impactAt", round(st["s_collision"] + HIT_T, 1),
          "| 퀴즈1", round(st["s_comms"] + COMMS_PAUSE, 1),
          "| 퀴즈2", round(st["s_doors"] + DOORS_PAUSE, 1),
          "| 퀴즈3", round(st["s_l4"] + L4_PAUSE, 1))
    if "--plan" in sys.argv: return
    ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                           "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT],
                          stdin=subprocess.PIPE)
    for fn, T, fin, fout in SCENES:
        for i in range(int(T * FPS)):
            t = i / FPS
            img = BASE.convert("RGBA")
            fn(img, t, T)
            footer(img)
            k = 1.0
            if fin: k = min(k, clamp01(t / 0.35))
            if fout: k = min(k, clamp01((T - t) / 0.35))
            if k < 1:
                img = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), img, k)
            ff.stdin.write(img.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait()
    print(f"완료: {OUT} ({total:.1f}초)")

if __name__ == "__main__":
    main()
