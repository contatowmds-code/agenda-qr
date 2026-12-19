#!/usr/bin/env python3
"""tts.py — NARRAÇÃO PADRÃO de todos os perfis "no Mapa": voz "Lax" clonada localmente com Qwen3-TTS (grátis, sem créditos).
Regra do dono (18/11/2026): é a ÚNICA voz aprovada. Não usar ElevenLabs, Kokoro, Chatterbox nem F5-TTS (soam como IA).

Uso (na pasta do projeto da cidade, onde está o script.py com CHUNKS):
    python3 tts.py                 gera tudo; pode ser rodado de novo quantas vezes precisar, ele continua de onde parou
    TEST=1 python3 tts.py          gera só o 1º trecho (teste rápido)
    MAXMIN=8 python3 tts.py        para sozinho depois de ~8 min (código de saída 3 = "rode de novo para continuar")
Saída: audio/voice.wav (24 kHz) e audio/chunks.json [{scene,start,dur,disp}] — mesmo formato de sempre; depois: align.py → build_data.py → mix.py.
Kit da voz: pasta voz_lax/ ao lado deste arquivo (ref.wav = 10 s da voz, ref.txt = transcrição exata). Outro lugar: VOZ_DIR=/caminho.
Funciona em CPU (lento: ~4 min para cada 10 s de fala) e em GPU NVIDIA (rápido), no Linux, Mac e Windows.
"""
import sys, os, json, re, time, hashlib, subprocess
sys.path.insert(0, os.getcwd())
T0 = time.time()
def die(msg, code=1):
    print('\nERRO NA VOZ: ' + msg + '\nNão troque de voz por conta própria: corrija o erro acima ou avise o dono.', flush=True); sys.exit(code)
def need(mod, pip_name=None):
    try: return __import__(mod)
    except ImportError:
        pkg = pip_name or mod; print('instalando ' + pkg + ' ...', flush=True)
        for extra in (['--break-system-packages'], []):
            if subprocess.call([sys.executable, '-m', 'pip', 'install', '-q'] + extra + [pkg]) == 0:
                try: return __import__(mod)
                except ImportError: pass
        die('não consegui instalar "' + pkg + '". Rode: pip install ' + pkg)
np = need('numpy'); sf = need('soundfile')
import os as _os
try: import torch, qwen_tts  # noqa
except Exception:
    _iv = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'instala_voz.py')
    if _os.path.exists(_iv): subprocess.call([sys.executable, _iv])
torch = need('torch'); need('qwen_tts', 'qwen-tts')
from qwen_tts import Qwen3TTSModel
try: from script import CHUNKS
except Exception as e: die('não achei o script.py com CHUNKS nesta pasta (' + str(e) + '). Rode dentro da pasta do projeto da cidade.')
HERE = os.path.dirname(os.path.abspath(__file__))
V = os.environ.get('VOZ_DIR') or next((p for p in (os.path.join(HERE, 'voz_lax'), os.path.join(os.getcwd(), 'voz_lax'), os.path.join(HERE, '..', 'voz_lax'), os.path.join(HERE, '..', 'diorama', 'voz_lax'), os.path.expanduser('~/mapa-motores/mapa-mestre/base/diorama/voz_lax')) if os.path.exists(os.path.join(p, 'ref.wav'))), None)
if not V or not os.path.exists(os.path.join(V, 'ref.wav')) or not os.path.exists(os.path.join(V, 'ref.txt')):
    die('kit da voz não encontrado (voz_lax/ref.wav e voz_lax/ref.txt). Ele vem no motor (ramo mapa-motores). Não invente outra amostra.')
# Referência da voz: 'ref' = trecho ANIMADO (padrão aprovado para os vídeos). Alternativas no kit: VOZ_REF=ref_inteira (amostra toda) ou VOZ_REF=ref_calma (1ª versão, mais grave e calma).
RN = os.environ.get('VOZ_REF', 'ref')
if not os.path.exists(os.path.join(V, RN + '.wav')): die('referência "' + RN + '" não existe em ' + V)
REF = os.path.join(V, RN + '.wav'); RT = open(os.path.join(V, RN + '.txt'), encoding='utf-8').read().strip()
MAXSIL = float(os.environ.get('VOZ_PAUSA_MAX', '0.32'))   # nenhum silêncio dentro da fala passa disso (pausa de respiração natural fica)
def tira_silencio(a):
    # encurta só os silêncios longos; vírgula e ponto continuam com a pausa natural, mais curta que MAXSIL
    hop = int(.01 * SR); n = len(a) // hop
    if n < 20: return a
    r = np.sqrt(np.mean(a[:n * hop].reshape(n, hop) ** 2, axis=1)) + 1e-9; s = 20 * np.log10(r) < 20 * np.log10(r.max()) - 38
    out = []; i = 0; last = 0
    while i < n:
        if s[i]:
            j = i
            while j < n and s[j]: j += 1
            if (j - i) * hop / SR > MAXSIL and i > 0 and j < n:
                keep = int(MAXSIL / 2 * SR); x = a[last:i * hop + keep].copy(); f = int(.008 * SR); x[-f:] *= np.linspace(1, 0, f); out.append(x)
                last = j * hop - keep; y = a[last:last + f]; a = a.copy(); a[last:last + f] = y * np.linspace(0, 1, f)
            i = j
        else: i += 1
    out.append(a[last:]); return np.concatenate(out)
def animo(a):
    # mede a entonação do trecho: variação de tom em semitons (voz monótona fica abaixo de ~3,0) e tom mediano
    try:
        lb = need('librosa'); f0, _, _ = lb.pyin(a, fmin=60, fmax=380, sr=SR, frame_length=2048, hop_length=480); f = f0[~np.isnan(f0)]
        if len(f) < 15: return 9.0
        return float((12 * np.log2(f / np.median(f))).std())
    except Exception: return 9.0
MODEL = os.environ.get('VOZ_MODELO', 'Qwen/Qwen3-TTS-12Hz-0.6B-Base')   # mais fidelidade (e mais lento): Qwen/Qwen3-TTS-12Hz-1.7B-Base
SR = 24000; GAP = int(.13 * SR); MAXMIN = float(os.environ.get('MAXMIN', '0')); TEST = bool(os.environ.get('TEST'))
os.makedirs('audio/qc', exist_ok=True)
# trechos longos perdem a entonação: quebra em frases de até ~28 palavras
# MARCAÇÃO DE EMOÇÃO (regra do dono, 01/12/2026): no markup.py, ponha [surpreso] [curioso] [calmo] [tenso] [animado] [sério] [orgulhoso] [misterioso] [feliz] [triste]
# no começo da frase. Vale até a próxima marcação. A voz clonada não aceita ordem escrita, então a emoção entra de 3 jeitos reais:
# (1) a amostra de referência (calma para calmo/sério/triste/misterioso; animada para o resto); (2) ritmo e tom do trecho (mais rápido e agudo na surpresa,
# mais lento e grave no mistério), feito por reamostragem, sem efeito artificial; (3) o trecho é gerado sozinho, então a entonação muda na hora certa.
EMO_RX = re.compile(r'\[(surpreso|curioso|calmo|tenso|animado|serio|sério|orgulhoso|misterioso|feliz|triste)\]\s*', re.I)
EMO_V = {'surpreso': 1.035, 'animado': 1.03, 'feliz': 1.025, 'orgulhoso': 1.015, 'tenso': 1.04, 'curioso': 1.015, 'calmo': .99, 'serio': .995, 'misterioso': 1.0, 'triste': .975}   # 10/12/2026: antes calmo/serio/misterioso .97/.97/.96 deixavam a voz mais grossa e lenta (reclamação do dono em Fraiburgo)
EMO_CALMA = ('calmo', 'serio', 'misterioso', 'triste')
def _emo(n): return n.lower().replace('é', 'e')
def pieces(say):
    # corta nas marcações de emoção e nas frases; cada pedaço sai como "[emoção] texto"
    seg = []; pos = 0; emo = ''
    for m in EMO_RX.finditer(say):
        if say[pos:m.start()].strip(): seg.append((emo, say[pos:m.start()].strip()))
        emo = _emo(m.group(1)); pos = m.end()
    if say[pos:].strip(): seg.append((emo, say[pos:].strip()))
    out = []
    for emo, txt in seg:
        S = [s.strip() for s in re.split(r'(?<=[.!?…])\s+', txt) if s.strip()]; cur = ''
        for s in S:
            if cur and len((cur + ' ' + s).split()) > 28: out.append(('[%s] ' % emo if emo else '') + cur); cur = s
            else: cur = (cur + ' ' + s).strip()
        if cur: out.append(('[%s] ' % emo if emo else '') + cur)
    return out or [EMO_RX.sub('', say)]
key = lambda txt: hashlib.md5((MODEL + '|v2|' + RT + '|' + txt).encode('utf-8')).hexdigest()[:12]
todo = CHUNKS[:1] if TEST else CHUNKS
falta = sum(1 for sc, disp, say in todo for p in pieces(say) if not os.path.exists('audio/qc/' + key(p) + '.npy'))
model = None
def load():
    global model
    if model is not None: return
    cuda = torch.cuda.is_available(); print('carregando ' + MODEL + (' na GPU' if cuda else ' no CPU (lento, é normal)') + ' ...', flush=True)
    try:
        # CPU: bfloat16 é obrigatório (em float32 o processo morre por falta de memória em máquinas de ~8 GB)
        model = Qwen3TTSModel.from_pretrained(MODEL, device_map='cuda:0' if cuda else 'cpu', dtype=torch.bfloat16)
    except Exception as e:
        die('não consegui carregar o modelo ' + MODEL + ' (' + type(e).__name__ + ': ' + str(e)[:300] + '). Confira a internet (o modelo baixa do Hugging Face na 1ª vez) e a memória livre.')
def gen(txt):
    f = 'audio/qc/' + key(txt) + '.npy'
    if os.path.exists(f): return np.load(f)
    _m = EMO_RX.match(txt); emo = _emo(_m.group(1)) if _m else ''; txt = EMO_RX.sub('', txt).strip()
    ref_a, ref_t = REF, RT
    if emo in ('calmo', 'triste') and os.path.exists(os.path.join(V, 'ref_calma.wav')): ref_a = os.path.join(V, 'ref_calma.wav'); ref_t = open(os.path.join(V, 'ref_calma.txt'), encoding='utf-8').read().strip()
    load(); nw = max(1, len(txt.split())); best = None
    for tent in range(3):   # confere ritmo e entonação: se o trecho sair cortado, enrolado ou monótono, gera de novo e fica com o mais vivo
        w, sr = model.generate_voice_clone(text=txt, language='Portuguese', ref_audio=ref_a, ref_text=ref_t)
        a = np.asarray(w[0], dtype=np.float32).reshape(-1)
        if sr != SR: a = need('librosa').resample(a, orig_sr=sr, target_sr=SR)
        idx = np.where(np.abs(a) > .01)[0]
        if len(idx) == 0: continue
        a = tira_silencio(a[max(0, idx[0] - int(.02 * SR)):idx[-1] + int(.05 * SR)])
        rate = nw / (len(a) / SR); ok_r = 1.6 <= rate <= 5.2 or nw <= 3; an = animo(a) if nw > 5 else 9.0
        nota = (0 if ok_r else -10) + min(an, 6.0)
        if best is None or nota > best[1]: best = (a, nota)
        if ok_r and (an >= 3.0 or emo in EMO_CALMA): break
        print('   trecho %s (%.1f palavras/s, entonação %.1f), gerando de novo...' % ('fora do ritmo' if not ok_r else 'sem ânimo', rate, an), flush=True)
    if best is None: die('o modelo devolveu áudio vazio para: ' + txt[:80])
    a = best[0]
    if emo in EMO_V:   # ritmo e tom da emoção, por reamostragem (como fita mais rápida ou mais lenta: não deixa a voz metálica)
        try: a = need('librosa').resample(a, orig_sr=int(round(SR * EMO_V[emo])), target_sr=SR).astype(np.float32)
        except Exception as e: print('   aviso: emoção sem ajuste de ritmo:', str(e)[:80], flush=True)
    r = float(np.sqrt(np.mean(a ** 2)))   # mesmo volume em todos os trechos: nenhum bloco sai "apagado"
    if r > 0: a = a * (.11 / r)
    pk = float(np.abs(a).max()); a = a * (.97 / pk) if pk > .97 else a; best = (a.astype(np.float32), 0)
    np.save(f, best[0]); return best[0]
print('%d trecho(s) no roteiro, %d pedaço(s) ainda por gerar' % (len(todo), falta), flush=True)
out = []; tl = []; t = 0.0
for i, (sc, disp, say) in enumerate(todo):
    parts = []
    for p in pieces(say):
        if MAXMIN and not os.path.exists('audio/qc/' + key(p) + '.npy') and (time.time() - T0) / 60 > MAXMIN:
            print('\nPAUSA: passei de %.0f min. Já gerados ficam guardados em audio/qc. RODE DE NOVO o mesmo comando para continuar (faltam trechos a partir de "%s").' % (MAXMIN, sc), flush=True); sys.exit(3)
        parts.append(gen(p))
    a = parts[0] if len(parts) == 1 else np.concatenate([x for q in parts for x in (q, np.zeros(int(.10 * SR), dtype=np.float32))][:-1])
    # sem silêncio de enchimento depois do gancho: a cena segue a fala, não o contrário
    d = len(a) / SR; tl.append(dict(scene=sc, start=t, dur=d, disp=disp)); g = GAP if say.strip()[-1:] in '.!?…' else int(.09 * SR); out.append(a); out.append(np.zeros(g, dtype=np.float32)); t += d + g / SR
    print('%02d/%02d %s %.2fs  (%.1f min)' % (i + 1, len(todo), sc, d, (time.time() - T0) / 60), flush=True)
y = np.concatenate(out); sf.write('audio/voice.wav', y, SR); json.dump(tl, open('audio/chunks.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
nw = sum(len(c[2].split()) for c in todo); print('PRONTO: audio/voice.wav  total %.1f s, %d palavras, %.0f palavras/min — voz Lax clonada (Qwen3-TTS)' % (len(y) / SR, nw, nw / (len(y) / SR) * 60), flush=True)
