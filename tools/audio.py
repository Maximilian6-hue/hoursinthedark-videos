"""Voice + music + sound effects -> .work/short/assets/mix.wav (61 s).
usage: .work/venv/bin/python tools/audio.py script.json
script.json: {"lines": ["sentence(s) of scene 0", ...], "pops": [[scene, seconds_after_scene_start], ...]}
Also writes .work/short/transcript.srt. Prints the scene start times for ST in index.html. Fails if the voice does not fit into 61 s."""
import json, os, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, lfilter
from kokoro_onnx import Kokoro
W = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.work')
cfg = json.load(open(sys.argv[1])); L = cfg['lines']
R, D = 48000, 61; N = D * R
k = Kokoro(f'{W}/kokoro/kokoro-v1.0.int8.onnx', f'{W}/kokoro/voices-v1.0.bin')
clips = []
for t in L:
    a, r = k.create(t, voice='am_michael', speed=1.0, lang='en-us')
    nz = np.where(abs(a) > .01)[0]; a = a[max(0, nz[0] - 400):nz[-1] + 1500]
    m = int(len(a) * R / r); clips.append(np.interp(np.arange(m) * r / R, np.arange(len(a)), a))
total = sum(map(len, clips)) / R
gap = (D - 1.35 - total) / (len(L) - 1)
if not .35 <= gap <= 1.6: sys.exit(f'voice is {total:.1f} s, gap would be {gap:.2f} s: aim for 48 to 54 s of voice')
v = np.zeros(N); t = .25; st = []
for a in clips:
    s = int(t * R); v[s:s + len(a)] += a; st.append(round(t, 3)); t += len(a) / R + gap
v *= .8 / abs(v).max()
T = np.arange(N) / R; mu = np.zeros(N)
ch = [(110, 164.8, 220, 261.6), (87.3, 174.6, 220, 261.6), (130.8, 196, 261.6, 329.6), (98, 196, 246.9, 293.7)]
for q in range(16):
    s = q * 4.; e = np.clip((T - s) / 1.5, 0, 1) * np.clip((s + 5.5 - T) / 1.5, 0, 1)
    for f in ch[q % 4]: mu += e * np.sin(2 * np.pi * f * T) * .1
    for j in range(4):
        u = T - s - j
        mu += (u > 0) * np.exp(-np.clip(u, 0, None) * 2.2) * np.sin(2 * np.pi * ch[q % 4][(j * 2 + 1) % 4] * 2 * T) * .12
mu *= .085 / abs(mu).max() * np.clip((D - T) / 1.5, 0, 1)
rng = np.random.default_rng(3); fx = np.zeros(N); b, a = butter(2, [400 / 24000, 2500 / 24000], 'band')
for s in st[1:]:
    n = int(.6 * R); p = int((s - .6) * R); fx[p:p + n] += lfilter(b, a, rng.normal(size=n)) * np.hanning(n) * .16
for i, d in cfg.get('pops', []):
    n = int(.25 * R); x = np.arange(n) / R; p = int((st[i] + d) * R)
    if p + n < N: fx[p:p + n] += np.sin(2 * np.pi * (520 * x - 10 * np.exp(-x * 30))) * np.exp(-x * 22) * .14
sf.write(f'{W}/short/assets/mix.wav', np.clip(v + mu + fx, -.98, .98), R)
def ts(x): return f'00:{int(x//60):02d}:{int(x%60):02d},{int(x%1*1000):03d}'
with open(f'{W}/short/transcript.srt', 'w') as f:
    for i, l in enumerate(L): f.write(f'{i+1}\n{ts(st[i])} --> {ts(st[i] + len(clips[i]) / R)}\n{l}\n\n')
print(f'const ST={json.dumps(st)};')
print('scene lengths', [round(y - x, 2) for x, y in zip(st, st[1:] + [D])])
