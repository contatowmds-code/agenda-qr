#!/usr/bin/env python3
"""Trava do dono: TODO vídeo tem entre 63 s e 2 min 45 s (165 s). Uso: confere_duracao.py <story.json|arquivo.mp4|words.json>"""
import sys, json, subprocess
MIN = 63.0; MAX = 165.0
f = sys.argv[1]
if f.endswith('.json'):
    d = json.load(open(f))
    dur = sum(s['dur'] for s in d['scenes']) if isinstance(d, dict) else max(w['e'] for w in d) + 1.0
else:
    dur = float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f]).decode())
print(f'duração: {dur:.1f} s (faixa {MIN:.0f} a {MAX:.0f} s)')
if dur > MAX:
    print(f'ERRO: longo demais ({dur-MAX:.1f} s acima de 2 min 45 s). Corte blocos fracos do roteiro e gere a voz de novo; nunca acelere a voz.'); sys.exit(2)
if dur < MIN:
    print(f'ERRO: curto demais. Faltam {MIN-dur:.1f} s: escreva mais blocos de fato novo (cerca de {int((MIN-dur)*2.9)+1} palavras a mais), nunca acelere a voz nem enrole.'); sys.exit(2)
print('OK')
