"""Voice + music + sound effects -> .work/short/assets/mix.wav (61 s).
usage: .work/venv/bin/python tools/audio.py script.json
script.json: {"lines": ["sentence(s) of scene 0", ...], "pops": [[scene, seconds_after_scene_start], ...]}
Also writes .work/short/transcript.srt. Writes .work/timing.json for studio/engine.html. Fails if the voice does not fit into 61 s."""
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
    a, r = k.create(t, voice='am_michael', speed=cfg.get('speed', 1.0), lang='en-us')
    nz = np.where(abs(a) > .01)[0]; a = a[max(0, nz[0] - 400):nz[-1] + 1500]
    m = int(len(a) * R / r); clips.append(np.interp(np.arange(m) * r / R, np.arange(len(a)), a))
total = sum(map(len, clips)) / R
gap = (D - 1.35 - total) / (len(L) - 1)
if not .35 <= gap <= 1.6: sys.exit(f'voice is {total:.1f} s, gap would be {gap:.2f} s: aim for 48 to 54 s of voice')
v = np.zeros(N); t = .25; st = []
for a in clips:
    s = int(t * R); v[s:s + len(a)] += a; st.append(round(t, 3)); t += len(a) / R + gap
v *= .8 / abs(v).max()
T = np.arange(N) / R
if cfg.get('mood') != 'dark':
    mu = np.zeros(N)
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
else:
    # Prison night: drone, heartbeat, distant notes. "fx": [[scene, seconds, kind], ...]
    rng = np.random.default_rng(7); mu = np.zeros(N); fx = np.zeros(N)
    for f, g in ((41.2, 1), (61.7, .6), (82.6, .5), (87.3, .35)): mu += g * np.sin(2 * np.pi * f * T + 1.5 * np.sin(2 * np.pi * .07 * T))
    b, a = butter(2, 300 / 24000); mu += 5 * lfilter(b, a, rng.normal(size=N)) * (.6 + .4 * np.sin(2 * np.pi * .11 * T))
    def add(t, x, g):
        p = int(t * R)
        if 0 <= p < N: x = x[:N - p]; fx[p:p + len(x)] += g * x
    def boom(d=1.2, f=55): x = np.arange(int(d * R)) / R; return np.sin(2 * np.pi * (f * x - 2.5 * np.exp(-x * 14))) * np.exp(-x * 4)
    def noise(d, lo, hi): b, a = butter(2, [lo / 24000, hi / 24000], 'band'); return lfilter(b, a, rng.normal(size=int(d * R)))
    for j in range(15): x = np.arange(3 * R) / R; add(j * 4. + 1, np.sin(2 * np.pi * (311.1, 293.7, 233.1, 246.9)[j % 4] * x) * np.exp(-x * 1.6) * np.clip(x / .02, 0, 1), .035)
    h0, h1 = st[cfg.get('heart', [5, 8])[0]], st[cfg.get('heart', [5, 8])[1]]; t = h0
    while t < h1:
        add(t, boom(.3, 62), .32); add(t + .2, boom(.3, 52), .22); t += .95 - .4 * (t - h0) / (h1 - h0)
    for s_ in st[1:]: n = noise(.6, 300, 1800); add(s_ - .5, n * np.hanning(len(n)), .25)
    for i, d, kind in cfg.get('fx', []):
        t = st[i] + d
        if kind == 'boom': add(t, boom(), .5)
        elif kind == 'slam': n = noise(.35, 150, 3000); add(t, n * np.exp(-np.arange(len(n)) / R * 16), 1.3); add(t, boom(.9, 70), .6)
        elif kind == 'click': n = noise(.05, 1500, 6000); add(t, n * np.exp(-np.arange(len(n)) / R * 90), 1.2)
        elif kind == 'static': n = noise(.45, 1200, 7000); add(t, n * np.clip(np.arange(len(n))[::-1] / 4000, 0, 1), .22)
        elif kind == 'breath':
            n = noise(1.1, 500, 1600); add(t, n * np.hanning(len(n)), .5)
        elif kind == 'step': add(t, boom(.18, 90), .4)
        else: raise SystemExit('unknown fx ' + kind)
    mu *= .10 / abs(mu).max() * np.clip((D - T) / 1, 0, 1)
sf.write(f'{W}/short/assets/mix.wav', np.clip(v + mu + fx, -.98, .98), R)
def ts(x): return f'00:{int(x//60):02d}:{int(x%60):02d},{int(x%1*1000):03d}'
with open(f'{W}/short/transcript.srt', 'w') as f:
    for i, l in enumerate(L): f.write(f'{i+1}\n{ts(st[i])} --> {ts(st[i] + len(clips[i]) / R)}\n{l}\n\n')
json.dump({'ST': st, 'DU': [round(len(c) / R, 3) for c in clips], 'lines': L}, open(f'{W}/timing.json', 'w'))
print(f'const ST={json.dumps(st)};')
print('const DU=' + json.dumps([round(len(c) / R, 2) for c in clips]) + ';')
print('scene lengths', [round(y - x, 2) for x, y in zip(st, st[1:] + [D])])
