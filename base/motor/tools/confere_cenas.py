#!/usr/bin/env python3
"""Confere repetição de cenas/câmeras no story montado. Uso: confere_cenas.py story/<slug>.json [REGISTRO.jsonl]"""
import json, sys
s = json.load(open(sys.argv[1])); sc = s['scenes']; erros = []; vistos = {}; prev = None
for i, x in enumerate(sc):
    if x['type'] == 'world':
        f = x.get('cam', {}).get('from', {}); p = f.get('p', [0, 0, 0]); key = (x['world'], round(p[0] / 3), round(p[2] / 3), round(p[1] / 2))
        sig = (x['world'], tuple(round(v) for v in p))
        if key in vistos and i - vistos[key] < 6: erros.append(f'cena {x["id"]}: mesmo mundo e ângulo de câmera da cena {sc[vistos[key]]["id"]} (muito perto)')
        vistos[key] = i
    k = (x['type'], x.get('world'))
    if prev == k and x['type'] != 'world': erros.append(f'cena {x["id"]}: dois {x["type"]} seguidos')
    prev = k
mots = [x for x in sc if x['type'] == 'motion']; print('cenas', len(sc), 'motions', len(mots), 'duração média', round(sum(x['dur'] for x in sc) / len(sc), 2), 's')
if sum(x['dur'] for x in sc) / len(sc) > 3.2: erros.append('corte lento: média > 3,2 s por plano (alvo 1–2,5 s)')
if erros: print('CENAS REPETIDAS/FRACAS:\n - ' + '\n - '.join(erros)); sys.exit(2)
print('CENAS OK')
