"""Voice + music + sound effects -> .work/ep/<episode>.wav.
usage: .work/venv/bin/python tools/audio.py script.json
script.json: {"lines": ["sentence(s) of scene 0", ...], "pops": [[scene, seconds_after_scene_start], ...]}
Also writes .work/ep/<episode>.srt. Writes .work/ep/<episode>.json for studio/engine.html. "length": 61 fixes the length, else the voice sets it ("gap", "tail"). "pause": {"4": 2} adds silence after line 4. "mood": dark or action."""
import json, os, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, lfilter
from kokoro_onnx import Kokoro
W = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.work')
cfg = json.load(open(sys.argv[1])); L = cfg['lines']
R = 48000; slug = os.path.basename(sys.argv[1])[:-5]; OUT = f'{W}/ep'; os.makedirs(OUT, exist_ok=True)
k = Kokoro(f'{W}/kokoro/kokoro-v1.0.int8.onnx', f'{W}/kokoro/voices-v1.0.bin')
clips = []
for t in L:
    a, r = k.create(t, voice='am_michael', speed=cfg.get('speed', 1.0), lang='en-us')
    nz = np.where(abs(a) > .01)[0]; a = a[max(0, nz[0] - 400):nz[-1] + 1500]
    m = int(len(a) * R / r); clips.append(np.interp(np.arange(m) * r / R, np.arange(len(a)), a))
total = sum(map(len, clips)) / R
if 'length' in cfg:  # fixed length, pauses fill it
    D = cfg['length']; gap = (D - 1.35 - total) / (len(L) - 1)
    if not .35 <= gap <= 1.6: sys.exit(f'voice is {total:.1f} s, gap would be {gap:.2f} s')
else:  # the voice sets the length
    gap = cfg.get('gap', .22); D = np.ceil((total + sum(cfg.get('pause', {}).values()) + .25 + gap * (len(L) - 1) + cfg.get('tail', .5)) * 30) / 30
N = int(round(D * R))
v = np.zeros(N); t = .25; st = []
for a in clips:
    s = int(t * R); v[s:s + len(a)] += a; st.append(round(t, 3)); t += len(a) / R + gap + cfg.get('pause', {}).get(str(len(st) - 1), 0)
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
    h = cfg.get('heart', [0, 0]); h0, h1 = st[h[0]], st[h[1]]; t = h0
    if cfg['mood'] == 'action':  # fast beat instead of the drone
        mu[:] = 0; bt = 60 / cfg.get('bpm', 132); hx = np.arange(int(.05 * R)) / R; b8 = np.arange(int(bt / 2 * R)) / R
        def mix_(t, x, g):
            p = int(t * R)
            if p < N: x = x[:N - p]; mu[p:p + len(x)] += g * x
        for q in range(int(D / bt) + 1):
            mix_(q * bt, boom(.3, 50), 1.0); mix_((q + .5) * bt, noise(.05, 6000, 11000) * np.exp(-hx * 70), .9)
            if q % 2: mix_(q * bt, noise(.16, 900, 5000) * np.exp(-np.arange(int(.16 * R)) / R * 22), .9)
            f = (55, 55, 65.4, 49)[q // 4 % 4]
            for e in (0, .5): y = np.sin(2 * np.pi * f * b8) + .5 * np.sin(2 * np.pi * f * 2 * b8) + .25 * np.sin(2 * np.pi * f * 3 * b8); mix_((q + e) * bt, y * np.exp(-b8 * 7), .55)
            for e in range(2): g_ = f * 8 * (1, 1.2, 1.5, 1.2)[(q * 2 + e) % 4]; mix_((q + e / 2) * bt, np.sin(2 * np.pi * g_ * b8) * np.exp(-b8 * 13), .16)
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
        elif kind == 'whoosh': n = noise(.5, 400, 4000); add(t, n * np.hanning(len(n)), .7)
        elif kind == 'pop': x = np.arange(int(.14 * R)) / R; add(t, np.sin(2 * np.pi * (480 * x + 900 * x * x)) * np.exp(-x * 26), .4)
        elif kind == 'ding': x = np.arange(int(1.1 * R)) / R; add(t, (np.sin(2 * np.pi * 1318 * x) + .5 * np.sin(2 * np.pi * 1976 * x)) * np.exp(-x * 5), .2)
        elif kind == 'tick': x = np.arange(int(.06 * R)) / R; add(t, np.sin(2 * np.pi * 1500 * x) * np.exp(-x * 80), .4)
        elif kind == 'zap': x = np.arange(int(.35 * R)) / R; add(t, np.sign(np.sin(2 * np.pi * (900 * x - 1100 * x * x))) * np.exp(-x * 9), .12)
        elif kind == 'drill': x = np.arange(int(.9 * R)) / R; add(t, (np.sign(np.sin(2 * np.pi * 420 * x)) * .5 + np.sin(2 * np.pi * 2510 * x)) * np.hanning(len(x)), .09)
        elif kind == 'step': add(t, boom(.18, 90), .4)
        else: raise SystemExit('unknown fx ' + kind)
    mu *= .10 / abs(mu).max() * np.clip((D - T) / 1, 0, 1)
sf.write(f'{OUT}/{slug}.wav', np.clip(v + mu + fx, -.98, .98), R)
def ts(x): return f'00:{int(x//60):02d}:{int(x%60):02d},{int(x%1*1000):03d}'
with open(f'{OUT}/{slug}.srt', 'w') as f:
    for i, l in enumerate(L): f.write(f'{i+1}\n{ts(st[i])} --> {ts(st[i] + len(clips[i]) / R)}\n{l}\n\n')
json.dump({'D': float(D), 'ST': st, 'DU': [round(len(c) / R, 3) for c in clips], 'lines': L}, open(f'{OUT}/{slug}.json', 'w'))
print(f'const ST={json.dumps(st)};')
print('const DU=' + json.dumps([round(len(c) / R, 2) for c in clips]) + ';')
print('scene lengths', [round(y - x, 2) for x, y in zip(st, st[1:] + [D])])
