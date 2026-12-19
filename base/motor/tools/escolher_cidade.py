#!/usr/bin/env python3
"""Escolhe a cidade do slot do dia: alterna GRANDE, PEQUENA, MÉDIA (slots 1..6 = G,P,M,G,P,M), nunca repete.
Uso: escolher_cidade.py <SIGLA> <slot 1-6> [arquivo_feitas.txt]   (feitas = uma cidade por linha; o agente grava e dá push no agenda-qr)
Grande ≥100 mil hab., média 20–100 mil, pequena <20 mil (Censo 2022, IBGE). Imprime: cidade|porte|cod_ibge|lon|lat"""
import sys, json, urllib.request, random, datetime, unicodedata
UF = {'SC': [42], 'RS': [43], 'PR': [41], 'MG': [31], 'MT': [51], 'SP': [35], 'NO': [11, 12, 13, 14, 15, 16, 17], 'BR': None}
sig, slot = sys.argv[1].upper(), int(sys.argv[2]); fe = sys.argv[3] if len(sys.argv) > 3 else None
norm = lambda s: ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn').strip()
feitas = {norm(l.split('|')[0]) for l in open(fe)} if fe and __import__('os').path.exists(fe) else set()
g = lambda u: json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60))
loc = 'N6[all]' if UF[sig] is None else 'N6[N3[' + ','.join(map(str, UF[sig])) + ']]'
d = g(f'https://servicodados.ibge.gov.br/api/v3/agregados/4714/periodos/2022/variaveis/93?localidades={loc}')
rows = [(r['localidade']['id'], r['localidade']['nome'].rsplit(' - ', 1)[0], int(r['serie']['2022'])) for r in d[0]['resultados'][0]['series'] if r['serie']['2022'].isdigit()]
porte = lambda p: 'grande' if p >= 100000 else 'media' if p >= 20000 else 'pequena'
want = ['grande', 'pequena', 'media'][(slot - 1) % 3]
pool = [r for r in rows if porte(r[2]) == want and norm(r[1]) not in feitas] or [r for r in rows if norm(r[1]) not in feitas]
rnd = random.Random(f'{sig}-{datetime.date.today()}-{slot}'); c = rnd.choice(pool)
try:
    m = g(f'https://servicodados.ibge.gov.br/api/v1/localidades/municipios/{c[0]}'); 
except Exception: m = {}
print(f'{c[1]}|{porte(c[2])}|{c[0]}|{c[2]}')
