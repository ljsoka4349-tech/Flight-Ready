"""사고사례 #03(에어부산 391편) 영상용 음향 합성 (외부 음원·저작권 음악 없이 numpy로 직접 생성)

장면 타이밍은 render_bx391.py SCENES와 같다 (세로·가로 영상이 같은 타임라인).
  0.0– 5.0  제목      : 낮고 차분한 패드
  5.0–11.5  개요      : 패드 + 잔잔한 펄스
 11.5–23.5  선반 연기 : 계류장 대기 실내음, 12.3초부터 '타닥' 소리, 13.1초 경고 톤
 23.5–34.5  진화/탈출 : 커지는 불 소리, 심장박동, 28.3초 탈출 지시 톤
 34.5–47.5  탈출      : 38.8초부터 슬라이드 팽창 7번, 화재 소리
 47.5–55.5  경과      : 긴장이 풀리는 패드
 55.5–63.5  원인      : 짧은 전기 스파크음 + 패드
 63.5–83.5  교훈      : 안정된 패드, 카드마다 차임
 83.5–88.5  마무리    : 페이드아웃
비명·사람 목소리는 넣지 않는다 (교육생 심리 부담 고려).

사용법: python3 soundtrack_jl516.py out.wav
"""
import sys, wave
import numpy as np

SR = 44100
DUR = 88.5
N = int(SR * DUR)
rng = np.random.default_rng(391)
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

# ---------- 11.5–23.5 선반 연기 ----------
add(noise_band(12.0, 90, 700, tilt=-0.5) * env(int(12 * SR), 1.0, 0.5), 11.5, 0.06)   # 대기 중 객실 실내음(공조)
add(pad(12.0, [hz(36), hz(43), hz(46)], a=2.0, r=0.5, lfo=0.12), 11.5, 0.12)
tc = 12.3
while tc < 23.3:                                     # '타닥' 소리: 점점 잦아짐
    add(noise_band(0.04, 1500, 8000) * np.exp(-np.arange(int(0.04 * SR)) / SR * 110), tc, rng.uniform(0.08, 0.16), pan=-0.5)
    tc += max(0.12, rng.uniform(0.25, 0.7) - (tc - 12.3) * 0.03)
for k in range(3):                                   # 조종실 경고: 일반 경고 톤 (실제 경고음 흉내 아님)
    add(click(1000, 0.25, 8) + 0.3 * click(2000, 0.25, 10), 13.1 + k * 0.5, 0.06, pan=0.3)

# ---------- 23.5–34.5 진화냐 탈출이냐 ----------
add(pad(11.0, [hz(36), hz(39), hz(43)], a=0.8, r=0.8, lfo=0.25), 23.5, 0.13)
fire_roar(23.7, 24.0, 0.14, -0.4)                    # 23.7~47.7초 불 소리(왼쪽 뒤)
tb = 23.8
while tb < 28.2:
    beat = click(48, 0.25, 18); add(beat, tb, 0.33); add(beat * 0.6, tb + 0.18, 0.33)
    tb += max(0.5, 0.9 - (tb - 23.8) * 0.06)
for k in range(3):                                   # 28.3초 탈출 지시: 낮은 두 음 반복
    add(click(330, 0.3, 6) + click(247, 0.3, 6), 28.3 + k * 0.55, 0.12)

# ---------- 34.5–47.5 탈출 ----------
add(pad(13.0, [hz(38), hz(45), hz(50)], a=1.0, r=1.0, lfo=0.2), 34.5, 0.11)
for k, pan in enumerate((-0.6, 0.6, -0.3, 0.3, -0.8, 0.8, -0.1)):
    hiss_inflate(38.8 + k * 0.18, pan)
tf = 39.5
while tf < 46.5:                                     # 슬라이드를 내려가는 발걸음 같은 가벼운 펄스
    add(click(140, 0.12, 30), tf, 0.06, pan=rng.uniform(-0.7, 0.7)); tf += rng.uniform(0.18, 0.4)

# ---------- 47.5–55.5 경과 ----------
add(pad(8.0, [hz(45), hz(52), hz(57), hz(61)], a=1.2, r=1.2, lfo=0.08), 47.5, 0.12)

# ---------- 55.5–63.5 원인 ----------
add(pad(8.0, [hz(43), hz(50), hz(55)], a=1.0, r=1.0, lfo=0.1), 55.5, 0.11)
m = int(0.35 * SR); q = np.arange(m) / SR
add(noise_band(0.35, 2000, 9000) * (np.abs(np.sin(2 * np.pi * 37 * q)) > 0.6) * np.exp(-q * 8), 55.8, 0.12)

# ---------- 63.5–83.5 교훈 ----------
add(pad(20.0, [hz(50), hz(57), hz(62), hz(65)], a=2.0, r=1.5, lfo=0.08), 63.5, 0.11)
add(pad(20.0, [hz(38)], a=3.0, r=1.5), 63.5, 0.08)
for k in range(4):
    for f, off in ((hz(74), 0), (hz(81), 0.09)):
        m = int(1.8 * SR); q = np.arange(m) / SR
        bell = (np.sin(2 * np.pi * f * q) + 0.3 * np.sin(2 * np.pi * f * 2.76 * q)) * np.exp(-q * 2.5)
        add(bell, 63.9 + k * 5.0 + off, 0.07, pan=-0.2 + 0.4 * (off > 0))

# ---------- 83.5–88.5 마무리 ----------
add(pad(5.0, [hz(50), hz(57), hz(62)], a=0.8, r=3.5, lfo=0.05), 83.5, 0.12)

# ---------- 마스터 ----------
mix = np.stack([L, R], axis=1)
fade = np.ones(N)
fade[:idx(0.4)] = np.linspace(0, 1, idx(0.4))
fade[idx(87.3):] = np.linspace(1, 0, N - idx(87.3))
mix *= fade[:, None]
peak = np.abs(mix).max()
mix = np.tanh(mix / peak * 1.4) / np.tanh(1.4) * 0.89
pcm = (mix * 32767).astype(np.int16)

out = sys.argv[1] if len(sys.argv) > 1 else "soundtrack_bx391.wav"
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("완료:", out, f"{DUR}초")
