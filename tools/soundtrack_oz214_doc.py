"""사례 #01 다큐 재연 영상(render_oz214_doc.py) 음향. 사람 목소리·비명은 넣지 않는다.
  0– 6 제목     : 낮은 드론
  6–16 접근     : 바람, 엔진 소리(점점 낮아짐)
 16–25 객실 창  : 객실 공조음, 22초부터 엔진 출력이 급히 커짐
 25–34 충돌     : 26.4초 충격, 27.3초 두 번째 충격(꼬리), 긴 마찰음, 먼지
 34–44 정지     : 먹먹한 정적, 36.6초부터 바깥 불 소리
 44–54 슬라이드 : 문 열림, 슬라이드 팽창(안쪽), 51.4초 터지는 소리
 54–66 탈출     : 바깥 바람, 불 소리, 60초부터 소방차 경고 톤(일반 톤)
 66–95 결과·교훈·마무리 : 잔잔한 패드와 종소리
사용법: python3 soundtrack_oz214_doc.py out.wav
"""
import sys
import numpy as np
import sndlib as S

S.make(95.0, 214)
SR = S.SR
def seg(start, dur, lo, hi, gain, a=1.0, r=1.0, pan=0.0, tilt=0.0):
    n = int(dur * SR); S.add(S.noise_band(dur, lo, hi, tilt) * S.env(n, a, r), start, gain, pan)

S.add(S.pad(6.5, [S.hz(36), S.hz(43)], a=2.5, r=1.5, lfo=0.05), 0.0, 0.12)
# 접근: 바람 + 엔진(낮아짐)
seg(5.8, 10.5, 100, 1200, 0.07, a=1.5, r=0.5, tilt=-0.5)
n = int(10.5 * SR); q = np.arange(n) / SR
S.add(np.sin(2 * np.pi * np.cumsum(180 - 40 * q / 10.5) / SR) * 0.4 + S.noise_band(10.5, 200, 900) * 0.4, 5.8, 0.06)
# 객실: 공조음 + 22초부터 엔진 출력 급상승
seg(15.8, 9.5, 60, 500, 0.06, a=0.8, r=0.3, tilt=-0.4)
n = int(4.2 * SR); q = np.arange(n) / SR
S.add((S.noise_band(4.2, 150, 2500, -0.3) * 0.7 + np.sin(2 * np.pi * np.cumsum(140 + 160 * q / 4.2) / SR) * 0.3) * np.minimum(1, q / 3.5), 22.0, 0.2)
# 충돌
for t0, g in ((26.4, 0.85), (27.3, 0.6)):
    m = int(3.0 * SR); q = np.arange(m) / SR
    S.add(np.sin(2 * np.pi * np.cumsum(80 * np.exp(-q * 1.2) + 26) / SR) * np.exp(-q * 1.4) * 0.9 + S.noise_band(3.0, 30, 3000, -0.8) * np.exp(-q * 2.2) * 0.8, t0, g)
m = int(6.5 * SR); q = np.arange(m) / SR
S.add(S.noise_band(6.5, 1000, 6000) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 6 * q))) * S.env(m, 0.2, 2.5) * np.exp(-q * 0.25), 27.4, 0.14, pan=0.3)
seg(26.6, 7.0, 80, 700, 0.16, a=0.1, r=3.0)
# 정지 후 정적, 불
seg(34.0, 10.0, 60, 400, 0.05, a=0.5, r=0.5)
S.add(S.pad(10.0, [S.hz(33), S.hz(40)], a=2.0, r=0.5, lfo=0.1), 34.0, 0.08)
S.fire_roar(36.6, 7.5, 0.08, -0.6)
# 슬라이드: 문 열림 → 안쪽 팽창 → 터짐
S.add(S.click(180, 0.4, 8) + S.noise_band(0.4, 400, 3000) * 0.3, 44.4, 0.12, pan=-0.6)
S.hiss_inflate(44.9, -0.5)
m = int(0.6 * SR); q = np.arange(m) / SR
S.add(S.noise_band(0.6, 200, 6000) * np.exp(-q * 7) + np.sin(2 * np.pi * 70 * q) * np.exp(-q * 9) * 0.6, 51.4, 0.4, pan=-0.4)
seg(51.5, 1.5, 1500, 8000, 0.08, a=0.05, r=1.4, pan=-0.4)
# 바깥 탈출
seg(54.0, 12.0, 100, 1000, 0.07, tilt=-0.5)
S.fire_roar(54.0, 12.0, 0.12, 0.5)
tf = 55.0
while tf < 65.5:
    S.add(S.click(110, 0.15, 26), tf, 0.07, pan=S.rng.uniform(-0.6, 0.6)); tf += S.rng.uniform(0.25, 0.5)
for k in range(5):
    S.add(S.click(700, 0.45, 3) * 0.6, 60.2 + k * 1.2, 0.03, pan=0.7)
    S.add(S.click(560, 0.45, 3) * 0.6, 60.8 + k * 1.2, 0.03, pan=0.7)
# 결과·교훈·마무리
S.add(S.pad(29.0, [S.hz(50), S.hz(57), S.hz(62), S.hz(65)], a=2.5, r=3.0, lfo=0.06), 66.0, 0.09)
S.add(S.pad(29.0, [S.hz(38)], a=3.0, r=3.0), 66.0, 0.06)
for k in range(4):
    for f, off in ((S.hz(74), 0), (S.hz(81), 0.09)):
        m = int(1.8 * SR); q = np.arange(m) / SR
        S.add((np.sin(2 * np.pi * f * q) + 0.3 * np.sin(2 * np.pi * f * 2.76 * q)) * np.exp(-q * 2.5), 74.3 + k * 4.0 + off, 0.05)

S.write(sys.argv[1] if len(sys.argv) > 1 else "soundtrack_oz214_doc.wav", 93.8)
print("완료")
