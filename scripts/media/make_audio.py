import numpy as np
from scipy.io.wavfile import write
from scipy.signal import hilbert
import os

os.makedirs("scratch/orbitalsar_video", exist_ok=True)

sr = 48000
dur = 10.0
t = np.arange(int(sr * dur)) / sr

# 1. Gunesh Dili 53-TET Prime Harmony (f0 = 110 Hz)
primes = np.array([2, 3, 5, 7, 11, 13, 17, 19])
f0 = 110.0
k = np.round(53 * np.log2(primes / 2.0))
freqs = f0 * (2.0 ** (k / 53.0))
zeros = np.array([14.134725, 21.022040, 25.010858])

# Wipe position normalized [-1, +1] matching the visual sweep:
# 0.0-2.2s: center (0)
# 2.2-4.7s: sweep -0.9 -> +0.9
# 4.7-7.2s: sweep +0.9 -> -0.5 -> 0.0
# 7.2-10.0s: center (0)
pan = np.zeros_like(t)
m1 = (t >= 2.2) & (t < 4.7)
pan[m1] = -0.9 + 1.8 * ((t[m1] - 2.2) / 2.5)
m2 = (t >= 4.7) & (t < 7.2)
pan[m2] = 0.9 - 0.9 * ((t[m2] - 4.7) / 2.5)

left = np.zeros_like(t)
right = np.zeros_like(t)

for i, f in enumerate(freqs):
    # Subtle photonic Doppler shimmer
    osc = np.sin(2 * np.pi * f * t + 0.15 * np.sin(2 * np.pi * 0.5 * t))
    z1 = zeros[i % 3] / 10.0
    z2 = zeros[(i + 1) % 3] / 10.0
    beat = np.sin(2 * np.pi * z1 * t) + np.sin(2 * np.pi * z2 * t)
    env = np.clip(np.abs(hilbert(beat)) / 2.0, 0.0, 1.0)
    sig = osc * (0.12 + 0.88 * (env ** 1.35))
    # Stereo pan modulation per harmonic + wipe sweep
    local_pan = np.clip(pan + 0.25 * np.sin(2 * np.pi * 0.35 * t + i), -1.0, 1.0)
    g_l = np.sqrt(0.5 * (1.0 - local_pan))
    g_r = np.sqrt(0.5 * (1.0 + local_pan))
    left += sig * g_l
    right += sig * g_r

# 2. Photonic SAR L-band / C-band pulse ticks (every 0.5s during wipe 2.2s - 7.2s)
for pulse_t in np.arange(2.2, 7.1, 0.5):
    idx = (t >= pulse_t) & (t < pulse_t + 0.12)
    tau = t[idx] - pulse_t
    # 53-TET k=31 (~165 Hz) & k=53+17 (~275 Hz) radar ping
    ping = (0.35 * np.sin(2 * np.pi * 440.0 * (2 ** (17 / 53.0)) * tau)
            * np.exp(-tau * 28.0))
    p_val = pan[idx][0] if len(pan[idx]) else 0.0
    left[idx] += ping * np.sqrt(0.5 * (1.0 - p_val))
    right[idx] += ping * np.sqrt(0.5 * (1.0 + p_val))

# 3. 24-Byte CRC-16 Lock-in Harmonic Chord at t = 7.2s
lock_idx = t >= 7.2
tau_l = t[lock_idx] - 7.2
lock_chord = (
    0.45 * np.sin(2 * np.pi * freqs[0] * 2 * tau_l) +
    0.35 * np.sin(2 * np.pi * freqs[1] * 2 * tau_l) +
    0.30 * np.sin(2 * np.pi * freqs[2] * 2 * tau_l) +
    0.25 * np.sin(2 * np.pi * freqs[4] * 2 * tau_l)
) * np.exp(-tau_l * 1.4)
left[lock_idx] += lock_chord
right[lock_idx] += lock_chord

# Normalize & smooth fade in/out
stereo = np.vstack([left, right]).T
fade_in = np.linspace(0.0, 1.0, int(0.25 * sr))[:, None]
fade_out = np.linspace(1.0, 0.0, int(0.5 * sr))[:, None]
stereo[:len(fade_in)] *= fade_in
stereo[-len(fade_out):] *= fade_out
stereo *= 0.88 / np.max(np.abs(stereo))

out_wav = "scratch/orbitalsar_video/orbitalsar_53tet_audio.wav"
write(out_wav, sr, (stereo * 32767).astype(np.int16))
print(f"Generated 53-TET photonic stereo audio: {out_wav} ({dur}s, {sr}Hz)")
