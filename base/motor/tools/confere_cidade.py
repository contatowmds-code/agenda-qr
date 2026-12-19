#!/usr/bin/env python3
"""Regra do dono (18/12/2026): o NOME DA CIDADE tem de ser falado até 4,0 s de vídeo. Uso: confere_cidade.py words.json "CIDADE"  (aceita 'A|B' no título)"""
import json, sys, unicodedata, re
n = lambda s: re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFD', s.lower()).encode('ascii', 'ignore').decode())
w = json.load(open(sys.argv[1])); cid = [n(x) for x in re.split(r'[| ]+', sys.argv[2]) if len(n(x)) > 2]
for x in w:
    if any(c and c in n(x['w']) for c in cid):
        print(f"cidade '{x['w']}' falada em {x['s']:.2f} s"); sys.exit(0 if x['s'] <= 4.0 else 2)
print('ERRO: nome da cidade não aparece na fala'); sys.exit(2)
