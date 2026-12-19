#!/usr/bin/env python3
"""Laço de aprendizado para viralizar: lê REGISTRO.jsonl (+ metricas.jsonl opcional) e diz o que repetir e o que testar.
REGISTRO.jsonl: uma linha por vídeo com cod, cidade, angulo, gancho_tipo, duracao, hora, tamanho_cidade ('grande'|'pequena'), formato.
metricas.jsonl: uma linha por vídeo com cod, views, likes, comentarios, compartilhamentos, salvos, retencao (opcional).
Uso: aprender.py [REGISTRO.jsonl] [metricas.jsonl] [saida APRENDIZADO.md]"""
import sys, json, os, collections as C
h = os.path.expanduser('~/construtor'); reg = sys.argv[1] if len(sys.argv) > 1 else f'{h}/REGISTRO.jsonl'; met = sys.argv[2] if len(sys.argv) > 2 else f'{h}/metricas.jsonl'; out = sys.argv[3] if len(sys.argv) > 3 else f'{h}/APRENDIZADO.md'
rd = lambda p: [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()] if os.path.exists(p) else []
R = {r.get('cod'): r for r in rd(reg)}; M = {m.get('cod'): m for m in rd(met)}
score = lambda m: (m.get('views', 0) or 0) + 6 * (m.get('comentarios', 0) or 0) + 8 * (m.get('compartilhamentos', 0) or 0) + 4 * (m.get('salvos', 0) or 0) + 2 * (m.get('likes', 0) or 0)
J = [(R[c], score(m)) for c, m in M.items() if c in R]; L = ['# APRENDIZADO (gerado por aprender.py)', f'vídeos com métrica: {len(J)} de {len(R)} registrados', '']
if len(J) < 6: L.append('Poucos dados (<6): modo EXPLORAR. Varie gancho, ângulo, hora e tamanho de cidade de propósito para gerar comparação; anote tudo no REGISTRO.')
for k in ('gancho_tipo', 'angulo', 'formato', 'tamanho_cidade', 'hora'):
    g = C.defaultdict(list)
    for r, s in J: g[r.get(k, '?')].append(s)
    if g: L += [f'## por {k}'] + [f'- {a}: média {sum(v)/len(v):.0f} ({len(v)} vídeos)' for a, v in sorted(g.items(), key=lambda x: -sum(x[1]) / len(x[1]))]
if J: top = sorted(J, key=lambda x: -x[1])[:3]; L += ['', '## 3 melhores', *[f"- {r.get('cidade')} | {r.get('angulo')} | gancho: {r.get('gancho_tipo')} | pontos {s}" for r, s in top], '', 'REGRA: 80% dos próximos vídeos seguem o que está no topo; 20% testam algo novo (outro gancho, outro ângulo, outro horário).']
open(out, 'w', encoding='utf-8').write('\n'.join(L) + '\n'); print('\n'.join(L))
