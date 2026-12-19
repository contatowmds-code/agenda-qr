#!/usr/bin/env python3
"""Confere o PLANO DE AÇÃO (topics/<slug>.plano.md) antes de gastar voz/render. Uso: confere_plano.py <plano.md>"""
import re, sys
t = open(sys.argv[1], encoding='utf-8').read(); erros = []
def tem(p, msg):
    if not re.search(p, t, re.I): erros.append(msg)
tem(r'gancho', 'falta o GANCHO (0–5 s)'); tem(r'cta cedo', 'falta o CTA CEDO (8–20 s)'); tem(r'cta final', 'falta o CTA FINAL')
tem(r'ponto[s]? tur', 'faltam os pontos turísticos'); tem(r'qualidade', 'faltam as qualidades da cidade'); tem(r'anti-repeti', 'falta a seção anti-repetição')
rows = [l for l in t.splitlines() if re.match(r'\|\s*\d{2}\s*\|', l)]
if len(rows) < 14: erros.append(f'plano de cenas com {len(rows)} linhas (mín. 14 para 63 s com corte a cada 1–2,5 s)')
mv = []
for l in rows:
    c = [x.strip() for x in l.strip('|').split('|')]
    if len(c) < 6: erros.append(f'linha {c[0]} sem as 6 colunas'); continue
    mv.append(c[5].lower())
    cen = c[4].lower()
    if len(cen) < 25: erros.append(f'beat {c[0]}: coluna Cenário & Assets curta demais: diga o LUGAR e o OBJETO 3D que a palavra mostra (ex.: morango 3D em primeiro plano)')
    if re.search(r'\b(2d|toon|boneco|stickman|foto)\b', cen): erros.append(f'beat {c[0]}: personagem 2D/boneco/foto é proibido (3D novo: só cenário e objetos 3D reais)')
for i in range(1, len(mv)):
    if mv[i] and mv[i] == mv[i - 1]: erros.append(f'beats {i} e {i+1} repetem o mesmo movimento/técnica')
if len(set(mv)) < max(6, len(mv) // 2): erros.append('movimentos/técnicas pouco variados (use pelo menos metade diferentes)')
if re.search(r'\[\s\]', t): erros.append('conferência final ainda tem itens sem marcar [x]')
if erros: print('PLANO RECUSADO:\n - ' + '\n - '.join(erros)); sys.exit(2)
print('PLANO OK:', len(rows), 'beats')
