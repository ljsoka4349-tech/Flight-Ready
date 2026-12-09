"""사례 #02 다큐 재연 영상(render_jl516_doc.py) 음향. 사람 목소리·비명은 넣지 않는다.
  0– 6 제목     : 낮은 드론
  6–20 충돌     : 착륙 엔진음, 12.6초 충격·불길, 긴 마찰음
 20–30 객실     : 먹먹한 객실, 바닥 연기, 둔한 펄스(서로 외치는 승무원)
 30–38 R4 창    : 가까운 불 소리, 꺼지지 않은 엔진 고음
 38–48 L4       : 심장박동, 43.7초 문 열림과 바깥 바람
 48–60 탈출     : 불 소리, 52.6초 L4 슬라이드 팽창, 발걸음
 60–89 결과·교훈·마무리 : 잔잔한 패드와 종소리
사용법: python3 soundtrack_jl516_doc.py out.wav
"""
import sys
import numpy as np
import sndlib as S

S.make(89.0, 516)
SR = S.SR
def seg(start, dur, lo, hi, gain, a=1.0, r=1.0, pan=0.0, tilt=0.0):
    n = int(dur * SR); S.add(S.noise_band(dur, lo, hi, tilt) * S.env(n, a, r), start, gain, pan)

S.add(S.pad(6.5, [S.hz(36), S.hz(43)], a=2.5, r=1.5, lfo=0.05), 0.0, 0.12)
seg(5.8, 7.0, 100, 1500, 0.08, a=1.5, r=0.2, tilt=-0.5)
n = int(7.0 * SR); q = np.arange(n) / SR
S.add(np.sin(2 * np.pi * np.cumsum(1800 - 300 * q / 7) / SR) * 0.15 + S.noise_band(7.0, 200, 1200) * 0.4, 5.8, 0.06)
m = int(3.5 * SR); q = np.arange(m) / SR
S.add(np.sin(2 * np.pi * np.cumsum(90 * np.exp(-q * 1.2) + 28) / SR) * np.exp(-q * 1.3) * 0.9 + S.noise_band(3.5, 30, 3000, -0.8) * np.exp(-q * 2.2) * 0.8, 12.6, 0.85)
m = int(6.5 * SR); q = np.arange(m) / SR
S.add(S.noise_band(6.5, 1200, 6000) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 7 * q))) * S.env(m, 0.3, 2.5) * np.exp(-q * 0.3), 13.0, 0.14, pan=0.2)
S.fire_roar(13.1, 7.0, 0.16, 0.0)
# 객실
seg(20.0, 10.0, 60, 450, 0.08, a=0.5, r=0.5)
S.add(S.pad(10.0, [S.hz(33), S.hz(40), S.hz(43)], a=1.5, r=0.6, lfo=0.15), 20.0, 0.1)
S.fire_roar(20.0, 10.0, 0.06, 0.0)
tb = 25.3
while tb < 29.6:
    S.add(S.click(160, 0.35, 9), tb, 0.1, pan=S.rng.uniform(-0.6, 0.6)); tb += 0.8
# R4 창
S.fire_roar(30.0, 8.0, 0.2, 0.7)
n = int(8.0 * SR); q = np.arange(n) / SR
S.add(np.sin(2 * np.pi * np.cumsum(2100 + 30 * np.sin(q * 3)) / SR) * S.env(n, 0.8, 0.8), 30.0, 0.035, pan=0.8)
# L4
S.add(S.pad(10.0, [S.hz(36), S.hz(43), S.hz(46)], a=0.8, r=1.0, lfo=0.2), 38.0, 0.11)
S.fire_roar(38.0, 10.0, 0.07, 0.5)
tb = 38.3
while tb < 43.4:
    beat = S.click(48, 0.25, 18); S.add(beat, tb, 0.33); S.add(beat * 0.6, tb + 0.18, 0.33); tb += max(0.55, 0.95 - (tb - 38.3) * 0.06)
S.add(S.click(180, 0.4, 8) + S.noise_band(0.4, 400, 3000) * 0.3, 43.7, 0.12, pan=-0.6)
seg(43.9, 4.0, 100, 1500, 0.08, a=0.3, r=1.0, pan=-0.5, tilt=-0.4)
# 바깥 탈출
S.fire_roar(48.0, 12.0, 0.17, 0.3)
seg(48.0, 12.0, 100, 1200, 0.06, tilt=-0.5)
S.hiss_inflate(52.6, -0.4)
tf = 48.6
while tf < 59.5:
    S.add(S.click(110, 0.15, 26), tf, 0.06, pan=S.rng.uniform(-0.7, 0.3)); tf += S.rng.uniform(0.2, 0.45)
# 결과·교훈·마무리
S.add(S.pad(29.0, [S.hz(50), S.hz(57), S.hz(62), S.hz(65)], a=2.5, r=3.0, lfo=0.06), 60.0, 0.09)
S.add(S.pad(29.0, [S.hz(38)], a=3.0, r=3.0), 60.0, 0.06)
for k in range(4):
    for f, off in ((S.hz(74), 0), (S.hz(81), 0.09)):
        m = int(1.8 * SR); q = np.arange(m) / SR
        S.add((np.sin(2 * np.pi * f * q) + 0.3 * np.sin(2 * np.pi * f * 2.76 * q)) * np.exp(-q * 2.5), 68.3 + k * 4.0 + off, 0.05)
S.write(sys.argv[1] if len(sys.argv) > 1 else "soundtrack_jl516_doc.wav", 87.8)
print("완료")
