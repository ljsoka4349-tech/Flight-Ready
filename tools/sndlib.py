"""음향 합성 공통 도구 (외부 음원 없이 numpy로 생성). make(DUR, seed)로 L, R 버퍼를 만든 뒤 함수들을 쓴다."""
import sys, wave
import numpy as np
SR = 44100
def make(dur, seed):
    global DUR, N, rng, L, R
    DUR = dur; N = int(SR * dur); rng = np.random.default_rng(seed); L = np.zeros(N); R = np.zeros(N)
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


def write(out, fade_out_at):
    mix = np.stack([L, R], axis=1)
    f = np.ones(N); f[:idx(0.4)] = np.linspace(0, 1, idx(0.4)); f[idx(fade_out_at):] = np.linspace(1, 0, N - idx(fade_out_at))
    mix *= f[:, None]
    mix = np.tanh(mix / (np.abs(mix).max() + 1e-9) * 1.4) / np.tanh(1.4) * 0.89
    with wave.open(out, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
