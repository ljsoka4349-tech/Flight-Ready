"""사례 #03 다큐 재연 영상(render_bx391_doc.py) 음향. 사람 목소리·비명은 넣지 않는다.
  0– 6 제목   : 낮은 드론
  6–14 계류장 : 바람, 멀리 보조동력장치 웅웅거림
 14–26 객실   : 객실 공조음, 17.6초부터 '타닥' 소리
 26–37 선반   : 커지는 불 소리, 낮은 긴장음
 37–42 조종실 : 탈출 지시를 알리는 낮은 두 음
 42–49 통로   : 둔한 발걸음 펄스, 연기 속 먹먹한 공기
 49–61 탈출   : 슬라이드 팽창 7번, 바깥 바람·화재
 61–69 진화   : 소방차 경고 톤(일반 톤), 물줄기, 큰 불 소리
 69–98 조사·교훈·마무리 : 잔잔한 패드와 종소리
사용법: python3 soundtrack_bx391_doc.py out.wav
"""
import sys
import numpy as np
import sndlib as S

S.make(98.0, 3911)
SR = S.SR
def seg(start, dur, lo, hi, gain, a=1.0, r=1.0, pan=0.0, tilt=0.0):
    n = int(dur * SR); S.add(S.noise_band(dur, lo, hi, tilt) * S.env(n, a, r), start, gain, pan)

# 제목
S.add(S.pad(6.5, [S.hz(36), S.hz(43)], a=2.5, r=1.5, lfo=0.05), 0.0, 0.12)
# 계류장: 바람 + APU
seg(5.8, 8.5, 80, 900, 0.07, a=1.5, r=1.0, tilt=-0.6)
n = int(8.5 * SR); q = np.arange(n) / SR
S.add(np.sin(2 * np.pi * 118 * q) * 0.5 + S.noise_band(8.5, 300, 1200) * 0.3, 5.8, 0.03)
# 객실 공조음
seg(13.8, 23.5, 60, 500, 0.06, a=1.0, r=1.5, tilt=-0.4)
S.add(S.pad(12.0, [S.hz(38), S.hz(45)], a=3.0, r=1.0, lfo=0.06), 14.0, 0.08)
tc = 17.6
while tc < 36.5:          # 타닥 소리: 점점 잦고 커짐
    S.add(S.noise_band(0.04, 1500, 8000) * np.exp(-np.arange(int(0.04 * SR)) / SR * 110), tc,
          0.06 + 0.12 * min(1, (tc - 17.6) / 15), pan=0.45)
    tc += max(0.09, S.rng.uniform(0.2, 0.6) - (tc - 17.6) * 0.02)
# 선반 불
S.fire_roar(26.5, 11.0, 0.12, 0.4)
S.add(S.pad(11.0, [S.hz(33), S.hz(36), S.hz(40)], a=2.0, r=0.6, lfo=0.2), 26.0, 0.1)
# 탈출 지시
for k in range(3):
    S.add(S.click(330, 0.35, 5) + S.click(247, 0.35, 5), 37.6 + k * 0.6, 0.1)
seg(37.0, 5.0, 80, 900, 0.05, tilt=-0.6)
# 통로: 먹먹한 공기 + 발걸음
seg(42.0, 7.0, 60, 400, 0.08, a=0.5, r=0.8)
tf = 42.5
while tf < 48.8:
    S.add(S.click(90, 0.18, 22), tf, 0.12, pan=S.rng.uniform(-0.5, 0.5)); tf += S.rng.uniform(0.22, 0.45)
S.fire_roar(42.0, 7.0, 0.08, 0.5)
# 바깥 탈출
seg(49.0, 12.0, 80, 900, 0.07, tilt=-0.6)
S.fire_roar(49.5, 12.0, 0.13, 0.6)
for k, pan in enumerate((-0.7, -0.3, 0.2, 0.6, 0.8, -0.5, 0.4)):
    S.hiss_inflate(49.6 + k * 0.17, pan)
# 진화
S.fire_roar(61.0, 8.0, 0.18, 0.3)
seg(61.2, 7.6, 2000, 7000, 0.05, a=0.8, r=1.0, pan=-0.2)          # 물줄기
for k in range(6):           # 일반 경고 톤(실제 사이렌 흉내 아님)
    S.add(S.click(700, 0.45, 3) * 0.6, 61.3 + k * 1.2, 0.03, pan=0.7)
    S.add(S.click(560, 0.45, 3) * 0.6, 61.9 + k * 1.2, 0.03, pan=0.7)
# 조사·교훈·마무리
S.add(S.pad(29.0, [S.hz(50), S.hz(57), S.hz(62), S.hz(65)], a=2.5, r=3.0, lfo=0.06), 69.0, 0.09)
S.add(S.pad(29.0, [S.hz(38)], a=3.0, r=3.0), 69.0, 0.06)
for k in range(4):
    for f, off in ((S.hz(74), 0), (S.hz(81), 0.09)):
        m = int(1.8 * SR); q = np.arange(m) / SR
        bell = (np.sin(2 * np.pi * f * q) + 0.3 * np.sin(2 * np.pi * f * 2.76 * q)) * np.exp(-q * 2.5)
        S.add(bell, 77.3 + k * 4.0 + off, 0.05)

S.write(sys.argv[1] if len(sys.argv) > 1 else "soundtrack_bx391_doc.wav", 96.8)
print("완료")
