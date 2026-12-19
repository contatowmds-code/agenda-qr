#!/usr/bin/env python3
"""Trava de originalidade: confere se o assunto já foi postado/agendado no perfil (ou em qualquer perfil).
Uso: confere_assunto.py <conta mapa-xx> palavra1 palavra2 ...   (palavras-chave do assunto, ex.: vinho serra)
Sai com código 2 e lista as postagens parecidas se QUALQUER palavra-chave aparecer na legenda/título de algo já feito no perfil
ou se 2+ palavras aparecerem em outro perfil. Rode ANTES de pesquisar e de escrever o roteiro; também confira ~/construtor/REGISTRO.jsonl."""
import sys, os, json, re, unicodedata
conta, kws = sys.argv[1], sys.argv[2:]
n = lambda s: re.sub(r'[^a-z0-9 ]', '', unicodedata.normalize('NFD', s.lower()).encode('ascii', 'ignore').decode())
kws = [n(k) for k in kws]
os.system(f"git -C {os.path.expanduser('~/agenda-qr')} pull -q 2>/dev/null")
hits = []
def walk(o, acc):
    if isinstance(o, dict):
        for v in o.values(): walk(v, acc)
    elif isinstance(o, list):
        for v in o: walk(v, acc)
    elif isinstance(o, str) and len(o) > 15: acc.append(o)
for f in ('agendador/agenda.json', 'agendador/publicados.json'):
    p = os.path.expanduser('~/agenda-qr/' + f)
    if not os.path.exists(p): continue
    d = json.load(open(p))
    items = d if isinstance(d, list) else (d.get('itens') or d.get('items') or list(d.values()))
    for it in items:
        s = json.dumps(it, ensure_ascii=False); ns = n(s)
        same = conta in s
        c = sum(1 for k in kws if k in ns)
        if (same and c >= 1) or c >= 2:
            m = re.findall(r'"(?:legenda|titulo|title|caption)": ?"([^"]{0,120})', s); hits.append((same, m[0] if m else s[:120]))
rp = os.path.expanduser('~/construtor/REGISTRO.jsonl')
if os.path.exists(rp):
    for l in open(rp):
        if sum(1 for k in kws if k in n(l)) >= 1: hits.append((True, 'REGISTRO: ' + l[:140]))
if hits:
    print('ASSUNTO JÁ FEITO — escolha outro:'); [print(' -', ('perfil ' if h[0] else 'outro perfil ') + h[1]) for h in hits[:12]]; sys.exit(2)
print('OK: assunto novo')
