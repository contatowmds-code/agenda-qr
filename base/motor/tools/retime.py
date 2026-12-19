# Places the city reveal ("Blumenau!") at exactly TARGET s by inserting silence before the 'reveal' chunk; shifts later chunks/words.
import sys, json, numpy as np, soundfile as sf
V = sys.argv[1]; TARGET = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0
ch = json.load(open(f'{V}/audio/chunks.json')); wd = json.load(open(f'{V}/audio/words.json')); y, sr = sf.read(f'{V}/audio/voice.wav')
r = next(c for c in ch if c['scene'] == 'reveal'); d = max(0.0, TARGET - r['start']); n = int(d * sr)
cut = int(r['start'] * sr); y2 = np.concatenate([y[:cut], np.zeros((n,) + y.shape[1:], dtype=y.dtype), y[cut:]])
on = False
for c in ch:
    if c['scene'] == 'reveal': on = True
    if on: c['start'] += d
on = False
for w in wd:
    if w['c'] == 'reveal': on = True
    if on: w['s'] += d; w['e'] += d
sf.write(f'{V}/audio/voice_t.wav', y2, sr); json.dump(ch, open(f'{V}/audio/chunks_t.json', 'w'), ensure_ascii=False, indent=1); json.dump(wd, open(f'{V}/audio/words_t.json', 'w'), ensure_ascii=False)
print('reveal at', round(r['start'] + d, 2), 'shift', round(d, 2), 'total', round(len(y2) / sr, 1))
