"""에어부산 391편 김해공항 기내 화재 - 객실승무원 훈련용 재구성 애니메이션 (1080x1920, 30fps)
render.py(#01)·render_jl516.py(#02)와 같은 세로 레이아웃·상단 자막 스타일을 따르고,
객실 평면도·불·사람 그리기는 render_jl516.py의 함수를 그대로 쓴다.
사실 근거: 항공철도사고조사위원회(ARAIB) 예비보고서(2025. 3), 국립과학수사연구원 감정 결과 발표(2025. 3. 14),
국토교통부 보조배터리 기내 안전관리 표준안(2025. 3. 1 시행). 승객 증언과 항공사 설명이 다른 부분은 둘 다 표시한다.
사용법: python3 render_bx391.py out.mp4
"""
import math, random, subprocess, sys
from PIL import Image, ImageDraw
from render_jl516 import (W, H, FPS, F, FB, FBo, FR, YEL, WHT, RED, GRN, GRY, ORG, BASE, BG_TOP, BG_BOT,
                          ease, lerp, clamp01, text, caption, bottom, note, overlay,
                          fire, person, cabin, flow, door_xy, FY0, FY1)

OUT = sys.argv[1] if len(sys.argv) > 1 else "bx391_training.mp4"
SOURCE = "출처 항철위 예비보고서(2025)"

def footer(img):
    text(img, (W / 2, 1855), "교육용 재구성 애니메이션 · 실제 사고 영상 아님 · " + SOURCE,
         F(FR, 26), GRY, 0.9)

BIN_X, BIN_Y = 300, FY0 + 22     # 후방 좌측 선반(30열 부근)

def bin_mark(img, t, k=1.0):
    d = ImageDraw.Draw(img)
    pulse = 0.5 + 0.5 * math.sin(t * 6)
    d.rounded_rectangle([BIN_X - 46, BIN_Y - 14, BIN_X + 46, BIN_Y + 14], 6,
                        fill=(60, 66, 80, 255), outline=RED + (int(255 * k * (0.5 + 0.5 * pulse)),), width=4)

def smoke_puffs(img, t, k, x=BIN_X, y=BIN_Y):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(12):
        p = (t * 0.35 + i / 12) % 1
        r = 18 + 60 * p
        px = x + 70 * math.sin(i * 1.7) * p; py = y - 10 + 120 * p
        d.ellipse([px - r, py - r * .7, px + r, py + r * .7], fill=(70, 74, 84, int(235 * k * (1 - p))))
    img.alpha_composite(lay)

def embers(d, t, k):
    rnd = random.Random(9)
    for i in range(14):
        p = (t * 0.8 + rnd.random()) % 1
        x = BIN_X + rnd.uniform(-40, 40); y = BIN_Y + 10 + 90 * p
        d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=ORG + (int(255 * k * (1 - p)),))

def clock(img, s, a, y=458, col=YEL):
    overlay(img, lambda d: d.rounded_rectangle([170, y - 40, 910, y + 40], 40, fill=(0, 0, 0, int(150 * a)), outline=col + (int(255 * a),), width=3))
    text(img, (W / 2, y), s, F(FB, 38), WHT, a)

def extinguisher(d, x, y):
    d.rounded_rectangle([x - 9, y - 22, x + 9, y + 18], 5, fill=RED + (255,), outline=(0, 0, 0, 255), width=2)
    d.rectangle([x - 4, y - 30, x + 6, y - 22], fill=(40, 40, 40, 255))

# ================= 장면 =================
def s_title(img, t, T):
    a = ease(t / 0.8)
    text(img, (W / 2, 560), "AIR BUSAN 391", F(FB, 104), YEL, a, stroke=6)
    text(img, (W / 2, 800), "에어부산 391편\n기내 화재", F(FB, 84), WHT, a, stroke=5, spacing=20)
    text(img, (W / 2, 1010), "2025. 1. 28 · 김해국제공항", F(FBo, 40), GRY, ease((t - 0.6) / 0.8))
    aa = ease((t - 1.2) / 0.8)
    if aa > 0:
        overlay(img, lambda d: d.rounded_rectangle([250, 1110, 830, 1190], 40, fill=YEL + (int(255 * aa),)))
        text(img, (W / 2, 1150), "객실승무원 안전훈련 사례", F(FB, 38), (20, 20, 20), aa)
    text(img, (W / 2, 1450), "탑승자 176명 전원 탈출 · 기체 전소", F(FR, 36), WHT, ease((t - 2.2) / 1.0) * 0.85)

def s_overview(img, t, T):
    caption(img, [("사고 ", WHT), ("개요", YEL)], ease(t / 0.5))
    rows = [("기종", "에어버스 A321-200"), ("구간", "김해 → 홍콩 (출발 지연 대기)"), ("탑승", "176명 (승객 170 · 승무원 6)"),
            ("발화", "후방 좌측 선반 (30열 부근)"), ("장소", "지상 계류장 · 밤 10시 14분경"), ("결과", "176명 전원 탈출 · 기체 전소")]
    for i, (k, v) in enumerate(rows):
        a = ease((t - 0.4 - i * 0.45) / 0.5)
        if a <= 0: continue
        y = 470 + i * 150; dx = (1 - a) * 60
        overlay(img, lambda d: d.rounded_rectangle([110 + dx, y, 970 + dx, y + 120], 24, fill=(255, 255, 255, int(28 * a))))
        text(img, (170 + dx, y + 60), k, F(FB, 42), {"결과": GRN, "발화": RED}.get(k, YEL), a, anchor="lm")
        text(img, (330 + dx, y + 60), v, F(FBo, 40), WHT, a, anchor="lm")
    note(img, "승객 170명에는 탑승 정비사 1명 포함", ease((t - 3.4) / 0.5))

def s_bin(img, t, T):
    caption(img, [("선반 속 ", WHT), ("연기", RED)])
    cabin(img, t=t, smoke=0.35 * clamp01((t - BIN_PAUSE) / 6), smoke_x=300)
    bin_mark(img, t)
    smoke_puffs(img, t, ease((t - 0.8) / 1.0))
    d = ImageDraw.Draw(img)
    text(img, (BIN_X + 150, BIN_Y - 120), "타닥 타닥", F(FB, 40), ORG, ease((t - 0.8) / 0.4) * (0.6 + 0.4 * math.sin(t * 9)), stroke=3)
    text(img, (BIN_X, BIN_Y - 70), "후방 선반", F(FBo, 26), RED, ease((t - 0.4) / 0.4))
    clock(img, "22:14 조종실에 '화장실 연기' 경고", ease((t - 1.6) / 0.5))
    if t < BIN_PAUSE + 0.3:
        bottom(img, "출발이 늦어져 계류장에서 대기 중\n후방 선반에서 소리가 나고 연기가 샘", ease((t - 0.3) / 0.5))
    else:
        u = t - BIN_PAUSE - 0.3
        k = ease(u / 2.2)
        cx, cy = lerp(215, BIN_X - 10, k), lerp(820, 820, k)
        person(d, cx, cy, YEL); extinguisher(d, cx + 22, cy + 4)
        text(img, (W / 2, 1300), "승무원 → 기장에게 화재 보고", F(FB, 40), YEL, ease((u - 0.4) / 0.5), stroke=3)
        bottom(img, "객실승무원이 후방 화재를 발견해\n기장에게 보고 · 소화기를 들고 선반으로", ease(u / 0.5), YEL)
BIN_T, BIN_PAUSE = 12.0, 5.0

def s_decide(img, t, T):
    caption(img, [("진화냐 ", WHT), ("탈출이냐", YEL)])
    cabin(img, t=t, smoke=0.55 + 0.35 * clamp01(t / T), smoke_x=300)
    bin_mark(img, t)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    fire(ld, BIN_X, BIN_Y - 4, 0.6 + 0.3 * clamp01(t / T), 11 + int(t * 5) % 3, spread=50, n=8, size=(8, 20))
    embers(ld, t, 1.0)
    img.alpha_composite(lay)
    d = ImageDraw.Draw(img)
    person(d, BIN_X - 10, 820, YEL); extinguisher(d, BIN_X + 12, 824)
    if t < DEC_PAUSE + 0.3:
        bottom(img, "연기가 이미 자욱하고 선반에서 불똥이 떨어짐\n선반 안은 보이지 않음 · 기체는 지상", ease((t - 0.3) / 0.5))
    else:
        u = t - DEC_PAUSE - 0.3
        clock(img, "22:15 기장 \"Evacuate\" 탈출 지시", ease(u / 0.4), col=GRN)
        bottom(img, "소화기를 쓰지 않고 선반도 열지 않은 채\n기장에게 보고 → 유압·연료 차단 후 탈출", ease((u - 0.3) / 0.5), YEL)
        note(img, "항공사 설명: 연기가 자욱해 진화보다 탈출을 우선 판단", ease((u - 1.6) / 0.5))
DEC_T, DEC_PAUSE = 11.0, 4.5

EVAC_DOORS = ["L1", "L2", "R2", "L3", "R3", "L4", "R4"]
def s_evac(img, t, T):
    caption(img, [("슬라이드 ", WHT), ("7개", YEL), ("로 탈출", WHT)])
    open_t = EV_PAUSE + 0.5
    st = {k: "open" for k in EVAC_DOORS} if t >= open_t else {}
    cabin(img, doors=st, t=t, smoke=0.9, smoke_x=300)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    fire(ld, BIN_X, BIN_Y - 4, 0.95, 21 + int(t * 5) % 3, spread=80, n=12, size=(8, 22))
    img.alpha_composite(lay)
    d = ImageDraw.Draw(img)
    if t < open_t:
        rnd = random.Random(4)
        for i in range(16):   # 통로에 일어선 승객
            x = rnd.uniform(200, 840); person(d, x + 6 * math.sin(t * 3 + i), 860, WHT, 11)
        bottom(img, "\"불이야!\" 승객들이 일어나 통로로\n기내방송은 없었다는 승객 증언", ease((t - 0.3) / 0.5))
    else:
        u = t - open_t
        for k in EVAC_DOORS: flow(d, k, u, rate=1.0, n=4)
        x, y = door_xy(1, "R"); text(img, (x, y + 75), "미사용", F(FBo, 24), GRY)
        bottom(img, "R1을 뺀 7개 출구에서 슬라이드 탈출\n일부 비상구는 비상구 좌석 승객이 개방", ease(u / 0.5), YEL)
        note(img, "항공사: 승무원 요청에 따른 개방  ·  일부 승객: 승객이 먼저 열었다", ease((u - 1.4) / 0.5))
        if u > 4.2:
            text(img, (W / 2, 1385), "22:17 소방차 도착 · 전원 탈출 확인", F(FB, 40), GRN, ease((u - 4.2) / 0.4), stroke=3)
EVAC_T, EV_PAUSE = 13.0, 3.8

def s_result(img, t, T):
    caption(img, [("176명 ", YEL), ("전원 탈출", WHT)])
    rows = [("22:04", "출입문 닫힘 · 출발 지연 대기", GRY), ("22:14", "'화장실 연기' 경고 · 승무원 화재 보고", RED),
            ("22:15", "기장 탈출 지시", YEL), ("22:17", "소방차 도착 · 전원 탈출 확인", GRN),
            ("22:20", "진화 시작", WHT), ("23:31", "진화 완료 · 기체 전소", GRY)]
    d = ImageDraw.Draw(img)
    d.line([(250, 470), (250, 470 + 135 * (len(rows) - 1))], fill=(90, 100, 120, 255), width=6)
    for i, (tm, s, c) in enumerate(rows):
        a = ease((t - 0.3 - i * 0.4) / 0.4)
        if a <= 0: continue
        y = 470 + i * 135
        overlay(img, lambda dd: dd.ellipse([234, y - 16, 266, y + 16], fill=c + (int(255 * a),)))
        text(img, (110, y), tm, F(FB, 36), c, a, anchor="lm")
        text(img, (300, y), s, F(FBo, 36), WHT, a, anchor="lm")
    bottom(img, "연기 경고 약 3분 뒤 전원 탈출 확인\n기장은 객실을 확인하고 마지막으로 탈출", ease((t - 2.8) / 0.5))

def s_cause(img, t, T):
    caption(img, [("원인 ", WHT), ("보조배터리", YEL), (" 추정", WHT)])
    a = ease(t / 0.5)
    def batt(d):
        d.rounded_rectangle([390, 470, 690, 640], 26, fill=(70, 80, 100, int(255 * a)), outline=WHT + (int(255 * a),), width=5)
        d.rectangle([690, 525, 715, 585], fill=WHT + (int(255 * a),))
        d.polygon([(560, 485), (500, 565), (545, 565), (520, 625), (600, 535), (555, 535), (585, 485)], fill=ORG + (int(255 * a),))
    overlay(img, batt)
    rows = ["선반 근처 보조배터리 잔해에서\n전기적으로 녹은 흔적 다수 발견", "배터리 내부 합선(절연파괴)으로\n처음 불이 붙었을 가능성",
            "항공기 배선·조명에서는\n발화 관련 흔적 없음"]
    for i, s in enumerate(rows):
        b = ease((t - 0.6 - i * 0.6) / 0.5)
        if b <= 0: continue
        y = 760 + i * 170
        overlay(img, lambda dd: dd.rounded_rectangle([120, y - 65, 960, y + 65], 26, fill=(255, 255, 255, int(24 * b))))
        text(img, (W / 2, y), s, F(FBo, 36), WHT, b, spacing=10)
    text(img, (W / 2, 1300), "국립과학수사연구원 감정 결과 (2025. 3)", F(FBo, 28), GRY, ease((t - 2.2) / 0.5))
    bottom(img, "2025년 3월부터 보조배터리 선반 보관 금지\n몸에 지니거나 좌석 앞주머니에 보관", ease((t - 3.0) / 0.5), YEL)
    note(img, "단자 절연 · 용량별 반입 제한 (국토교통부 표준안)", ease((t - 4.0) / 0.5))

LESSONS = [
    ("1", "소리·냄새·연기는 즉시 보고", "'타닥' 소리, 타는 냄새, 선반 틈 연기는\n리튬배터리 화재의 신호\n바로 조종실과 동료에게 알린다"),
    ("2", "진화와 탈출을 빠르게 판단", "초기라면 장비를 갖추고 신속히 진화\n연기가 자욱하면 진화를 고집하지 말고\n기장에게 보고해 탈출 준비"),
    ("3", "방송이 없어도 목소리로 지휘", "큰 구령으로 화재 반대쪽 출구 안내\n비상구 좌석 승객에게 개방 협조 지시\n짐은 두고 나가도록 단호하게"),
    ("4", "예방은 탑승 전부터", "보조배터리 선반 보관 금지·단자 절연 안내\n선반 근처 열·냄새를 수시로 확인\n승객 안내가 화재 예방의 첫 단계"),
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
    text(img, (W / 2, 860 + dy), title, F(FB, 56), WHT, a, stroke=3)
    text(img, (W / 2, 1100 + dy), body, F(FBo, 40), (225, 230, 240), a, spacing=24)
    d = ImageDraw.Draw(img)
    for k in range(len(LESSONS)):
        c = YEL if k == i else (90, 100, 120)
        d.ellipse([W / 2 - 75 + k * 45, 1460, W / 2 - 55 + k * 45, 1480], fill=c + (255,))

def s_end(img, t, T):
    a = ease(t / 0.8)
    text(img, (W / 2, 720), "에어부산 391편", F(FB, 64), WHT, a)
    text(img, (W / 2, 830), "즉시 보고 · 빠른 판단 · 육성 지휘 · 예방", F(FBo, 42), YEL, a)
    text(img, (W / 2, 1110), "출처\n항공철도사고조사위원회 예비보고서 (2025. 3)\n국립과학수사연구원 감정 결과 (2025. 3)\n국토교통부 보조배터리 기내 안전관리 표준안",
         F(FR, 34), GRY, ease((t - 0.6) / 0.8), spacing=14)
    text(img, (W / 2, 1390), "공개 자료를 바탕으로 만든 교육용 재구성 애니메이션이며\n실제 영상이 아닙니다. 승객 증언과 항공사 설명이 다른 부분은\n둘 다 표시했고, 최종보고서에서 내용이 바뀔 수 있습니다",
         F(FR, 30), GRY, ease((t - 1.0) / 0.8), spacing=12)

# (장면 함수, 길이초, 앞 페이드, 뒤 페이드)
SCENES = [
    (s_title, 5.0, True, True),
    (s_overview, 6.5, True, True),
    (s_bin, BIN_T, True, False),
    (s_decide, DEC_T, False, True),
    (s_evac, EVAC_T, True, True),
    (s_result, 8.0, True, True),
    (s_cause, 8.0, True, True),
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
    print("impactAt(연기 경고)", round(st["s_bin"] + 1.6, 1),
          "| 퀴즈1", round(st["s_bin"] + BIN_PAUSE, 1),
          "| 퀴즈2", round(st["s_decide"] + DEC_PAUSE, 1),
          "| 퀴즈3", round(st["s_evac"] + EV_PAUSE, 1))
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
