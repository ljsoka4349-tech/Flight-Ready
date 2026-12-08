"""사고사례 #02(JAL 516편) 영상용 음향 합성 (외부 음원·저작권 음악 없이 numpy로 직접 생성)

장면 타이밍은 render_jl516.py SCENES와 같다 (세로·가로 영상이 같은 타임라인).
  0.0– 5.0  제목      : 낮고 차분한 패드
  5.0–11.5  개요      : 패드 + 잔잔한 펄스
 11.5–22.5  충돌      : 착륙 엔진음, 13.7초 충격음, 금속 마찰·화재
 22.5–33.5  통신 두절 : 무거운 패드, 끊긴 신호음, 27.7초 뒤 육성 지휘(소리 파동)
 33.5–46.5  출구 판단 : 화재 소리(오른쪽), 꺼지지 않는 엔진 고음, 41.5초 슬라이드 팽창
 46.5–58.5  L4 판단   : 심장박동, 확인 차임 3번, 51.5초 L4 슬라이드 팽창
 58.5–66.5  결과      : 긴장이 풀리는 패드
 66.5–86.5  교훈      : 안정된 패드, 카드마다 차임
 86.5–91.5  마무리    : 페이드아웃
비명·사람 목소리는 넣지 않는다 (교육생 심리 부담 고려).

사용법: python3 soundtrack_jl516.py out.wav
"""
import sys, wave
import numpy as np

SR = 44100
DUR = 91.5
N = int(SR * DUR)
rng = np.random.default_rng(516)
L = np.zeros(N); R = np.zeros(N)
def idx(t): return int(round(t * SR))

def add(sig, start, gain=1.0, pan=0.0):
    """pan: -1 왼쪽 ~ +1 오른쪽"""
    i = idx(start); j = min(N, i + len(sig))
    if j <= i: return
    s = sig[: j - i] * gain
    lg = np.cos((pan + 1) * np.pi / 4); rg = np.sin((pan + 1) * np.pi / 4)
    L[i:j] += s * lg * 1.414; R[i:j] += s * rg * 1.414

def env(n, a, r, sustain=True):
    """a, r: 초. 선형 어택, 끝부분 r초 릴리즈"""
    e = np.ones(n)
    na = max(1, int(a * SR)); nr = max(1, int(r * SR))
    e[:na] = np.linspace(0, 1, na)
    e[-nr:] *= np.linspace(1, 0, nr) if nr <= n else 1
    return e

def noise_band(dur, lo, hi, tilt=0.0):
    n = int(dur * SR)
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    mask = ((f >= lo) & (f <= hi)).astype(float)
    # 경계 부드럽게
    mask = np.convolve(mask, np.hanning(64) / np.hanning(64).sum(), mode="same")
    if tilt:
        mask *= np.where(f > 1, (np.maximum(f, 1.0) / 100.0) ** tilt, 0)
    out = np.fft.irfft(spec * mask, n)
    return out / (np.abs(out).max() + 1e-9)

def tone(dur, freqs, amps=None, detune=0.0):
    n = int(dur * SR); t = np.arange(n) / SR
    amps = amps or [1.0] * len(freqs)
    s = np.zeros(n)
    for f, a in zip(freqs, amps):
        s += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28))
        if detune:
            s += a * 0.6 * np.sin(2 * np.pi * f * (1 + detune) * t)
    return s / (np.abs(s).max() + 1e-9)

def pad(dur, freqs, a=1.5, r=1.5, lfo=0.15):
    n = int(dur * SR); t = np.arange(n) / SR
    s = tone(dur, freqs, detune=0.004)
    s *= 1 + 0.25 * np.sin(2 * np.pi * lfo * t)
    return s * env(n, a, r)

def hz(note):  # MIDI → Hz
    return 440.0 * 2 ** ((note - 69) / 12)

def click(f, dur=0.15, decay=30):
    m = int(dur * SR); q = np.arange(m) / SR
    return np.sin(2 * np.pi * f * q) * np.exp(-q * decay)

def hiss_inflate(start, pan):
    m = int(1.6 * SR); q = np.arange(m) / SR
    hiss = noise_band(1.6, 1500, 9000) * env(m, 0.05, 0.9)
    infl = np.sin(2 * np.pi * np.cumsum(120 + 260 * q) / SR) * env(m, 0.1, 0.6) * 0.5
    add(hiss * 0.7 + infl, start, 0.24, pan=pan)

def fire_roar(start, dur, gain, pan):
    m = int(dur * SR)
    add(noise_band(dur, 80, 1500, tilt=-0.4) * env(m, 1.5, 1.0), start, gain, pan=pan)
    for k in range(int(dur * 10)):
        mm = int(0.03 * SR); qq = np.arange(mm) / SR
        add(noise_band(0.03, 1500, 7000) * np.exp(-qq * 120), start + rng.uniform(0, dur - 0.1),
            rng.uniform(0.03, 0.09), pan=float(np.clip(pan + rng.uniform(-0.4, 0.4), -1, 1)))

# ---------- 0–11.5 제목·개요 ----------
add(pad(12.0, [hz(38), hz(45), hz(50), hz(53)], a=2.5, r=1.2), 0.0, 0.16)
add(noise_band(12.0, 80, 400) * env(int(12 * SR), 3, 1.5), 0.0, 0.03)
for k in range(6):
    add(click(55, 0.6, 7), 5.4 + k * 0.45, 0.22)

# ---------- 11.5–22.5 충돌 ----------
HIT = 13.7
seg = HIT - 11.5 + 0.2; n = int(seg * SR); tt = np.arange(n) / SR
eng = noise_band(seg, 60, 900, tilt=-0.6)
whine = np.sin(2 * np.pi * np.cumsum(1500 - 200 * tt / seg) / SR) * 0.15
add((eng * 0.8 + whine) * env(n, 0.6, 0.1), 11.5, 0.22, pan=-0.2)
m = int(3.5 * SR); q = np.arange(m) / SR
sweep = np.sin(2 * np.pi * np.cumsum(90 * np.exp(-q * 1.2) + 28) / SR) * np.exp(-q * 1.3)
burst = noise_band(3.5, 30, 3000, tilt=-0.8) * np.exp(-q * 2.2)
add(sweep * 0.9 + burst * 0.8, HIT, 0.85)
m = int(6.5 * SR); q = np.arange(m) / SR
scrape = noise_band(6.5, 1200, 6000) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 7 * q)))
add(scrape * env(m, 0.3, 2.5) * np.exp(-q * 0.3), HIT + 0.4, 0.15, pan=0.2)
add(noise_band(6.5, 100, 600) * env(m, 0.2, 2.5), HIT + 0.3, 0.2)
fire_roar(HIT + 0.5, 8.0, 0.16, 0.0)
for k in range(16):
    m = int(0.12 * SR); q = np.arange(m) / SR
    add(noise_band(0.12, 2000, 9000) * np.exp(-q * 45), HIT + 0.3 + rng.uniform(0, 2.2), rng.uniform(0.05, 0.14),
        pan=rng.uniform(-0.8, 0.8))
add(tone(5.0, [4200]) * env(int(5 * SR), 0.4, 2.5), HIT + 1.5, 0.025)

# ---------- 22.5–33.5 통신 두절 ----------
add(pad(11.0, [hz(36), hz(43), hz(48), hz(51)], a=1.5, r=1.2, lfo=0.1), 22.5, 0.15)
add(noise_band(11.0, 100, 500) * env(int(11 * SR), 2, 2), 22.5, 0.035)
for k, tk in enumerate((23.6, 24.3, 25.0)):          # 눌러도 반응 없는 인터폰: 짧고 탁한 신호
    add(click(420, 0.12, 25) + 0.4 * noise_band(0.12, 300, 2000) * np.exp(-np.arange(int(0.12 * SR)) / SR * 25), tk, 0.09)
m = int(0.9 * SR); q = np.arange(m) / SR
add(np.sin(2 * np.pi * 220 * q) * np.exp(-q * 3), 25.8, 0.06)  # 끊김 표시음
tb = 28.0
while tb < 33.2:                                     # 육성 지휘: 소리 파동에 맞춘 낮은 펄스
    add(click(160, 0.35, 9), tb, 0.12, pan=-0.4); tb += 0.9

# ---------- 33.5–46.5 출구 판단 ----------
add(pad(13.0, [hz(38), hz(41), hz(45)], a=1.0, r=0.5, lfo=0.3), 33.5, 0.12)
fire_roar(34.0, 25.0, 0.17, 0.5)                     # 34~59초 화재(오른쪽 중심)
m = int(23.0 * SR); q = np.arange(m) / SR            # 꺼지지 않는 오른쪽 엔진 고음
add(np.sin(2 * np.pi * np.cumsum(2100 + 30 * np.sin(q * 3)) / SR) * env(m, 1.5, 1.5), 35.5, 0.035, pan=0.7)
hiss_inflate(41.5, -0.3); hiss_inflate(41.6, 0.3)    # L1·R1 개방

# ---------- 46.5–58.5 L4 판단 ----------
add(pad(12.0, [hz(36), hz(43), hz(46)], a=0.8, r=1.0, lfo=0.2), 46.5, 0.12)
tb = 46.8
while tb < 51.3:
    beat = click(48, 0.25, 18); add(beat, tb, 0.35); add(beat * 0.6, tb + 0.18, 0.35)
    tb += max(0.55, 0.95 - (tb - 46.8) * 0.06)
for k in range(3):                                   # 창밖 확인 차임
    add(click(hz(76), 0.6, 6) + 0.3 * click(hz(83), 0.6, 8), 48.1 + k * 0.7, 0.08)
hiss_inflate(51.5, -0.6)

# ---------- 58.5–66.5 결과 ----------
add(pad(8.0, [hz(45), hz(52), hz(57), hz(61)], a=1.2, r=1.2, lfo=0.08), 58.5, 0.12)

# ---------- 66.5–86.5 교훈 ----------
add(pad(20.0, [hz(50), hz(57), hz(62), hz(65)], a=2.0, r=1.5, lfo=0.08), 66.5, 0.11)
add(pad(20.0, [hz(38)], a=3.0, r=1.5), 66.5, 0.08)
for k in range(4):
    for f, off in ((hz(74), 0), (hz(81), 0.09)):
        m = int(1.8 * SR); q = np.arange(m) / SR
        bell = (np.sin(2 * np.pi * f * q) + 0.3 * np.sin(2 * np.pi * f * 2.76 * q)) * np.exp(-q * 2.5)
        add(bell, 66.9 + k * 5.0 + off, 0.07, pan=-0.2 + 0.4 * (off > 0))

# ---------- 86.5–91.5 마무리 ----------
add(pad(5.0, [hz(50), hz(57), hz(62)], a=0.8, r=3.5, lfo=0.05), 86.5, 0.12)

# ---------- 마스터 ----------
mix = np.stack([L, R], axis=1)
fade = np.ones(N)
fade[:idx(0.4)] = np.linspace(0, 1, idx(0.4))
fade[idx(90.3):] = np.linspace(1, 0, N - idx(90.3))
mix *= fade[:, None]
peak = np.abs(mix).max()
mix = np.tanh(mix / peak * 1.4) / np.tanh(1.4) * 0.89
pcm = (mix * 32767).astype(np.int16)

out = sys.argv[1] if len(sys.argv) > 1 else "soundtrack_jl516.wav"
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("완료:", out, f"{DUR}초")
