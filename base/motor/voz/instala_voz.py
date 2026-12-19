#!/usr/bin/env python3
"""Instala a voz Lax (Qwen3-TTS) em qualquer máquina, sem GPU e sem perguntar nada.  Uso: python3 instala_voz.py
Tenta os caminhos em ordem e só desiste depois de todos. Erros conhecidos que ele resolve sozinho:
 - não há torch na máquina  -> instala a versão CPU;
 - o pacote "sox" não compila -> instala o qwen-tts sem dependências, as dependências uma a uma, e um "sox" mínimo
   (o modelo de voz usado aqui não chama o sox; ele só é importado)."""
import subprocess, sys, importlib, os, site, sysconfig

def pip(*a):
    for extra in (['--break-system-packages'], []):
        if subprocess.call([sys.executable, '-m', 'pip', 'install', '-q', '--disable-pip-version-check'] + extra + list(a)) == 0: return True
    return False
def tem(m):
    try: importlib.invalidate_caches(); importlib.import_module(m); return True
    except Exception: return False

if not tem('torch'):
    print('instalando torch (CPU)...', flush=True)
    pip('torch', 'torchaudio', '--index-url', 'https://download.pytorch.org/whl/cpu') or pip('torch', 'torchaudio')
if not tem('torchaudio'): pip('torchaudio')
for m, p in (('numpy', 'numpy'), ('soundfile', 'soundfile')):
    if not tem(m): pip(p)
if not tem('qwen_tts'):
    print('instalando qwen-tts...', flush=True)
    if not (pip('qwen-tts') and tem('qwen_tts')):
        print('instalação direta falhou; indo pelo caminho sem o pacote sox...', flush=True)
        pip('--no-deps', 'qwen-tts')
        for m, p in (('transformers', 'transformers'), ('accelerate', 'accelerate'), ('einops', 'einops'), ('librosa', 'librosa'), ('onnxruntime', 'onnxruntime'), ('gradio', 'gradio')):
            if not tem(m): pip(p)
if not tem('sox'):
    if not (pip('sox') and tem('sox')):
        d = os.path.join(sysconfig.get_paths().get('purelib') or site.getsitepackages()[0], 'sox'); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, '__init__.py'), 'w').write(
            '"""sox mínimo (instala_voz.py): só normaliza o volume; evita compilar o pacote original."""\n'
            'import numpy as _np\n'
            'class Transformer:\n'
            '    def __init__(self): self._db = None\n'
            '    def norm(self, db_level=-3): self._db = db_level; return self\n'
            '    def build_array(self, input_array=None, sample_rate_in=None, **k):\n'
            '        a = _np.asarray(input_array); p = float(_np.abs(a).max()) if a.size else 0.0\n'
            '        return a if (self._db is None or p == 0) else (a * (10 ** (self._db / 20) / p)).astype(a.dtype)\n'
            '    def __getattr__(self, n): return lambda *a, **k: self\n')
        print('sox mínimo criado em', d, flush=True)
if not tem('faster_whisper'): pip('faster-whisper')
falta = [m for m in ('torch', 'qwen_tts', 'faster_whisper', 'soundfile') if not tem(m)]
if falta:
    print('VOZ: ainda falta ' + ', '.join(falta) + '. Leia o erro do pip acima, corrija e rode de novo: python3 instala_voz.py (não troque de voz e não pergunte ao dono).'); sys.exit(1)
print('VOZ OK: torch, qwen-tts e faster-whisper prontos (CPU serve).')
