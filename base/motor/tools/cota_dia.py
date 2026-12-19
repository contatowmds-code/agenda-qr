#!/usr/bin/env python3
"""Cota diária (regra do dono: NO MÍNIMO 6 vídeos por dia por perfil, sem depender dele).
Uso: cota_dia.py <CONTA> [caminho/publicados.json] [REGISTRO.jsonl]   -> imprime "FEITOS_HOJE=n FALTAM=m" (exit 0 se n>=6, exit 3 se faltam)."""
import sys, json, os, datetime as D
conta = sys.argv[1]; pub = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser('~/agenda-qr/agendador/publicados.json'); reg = sys.argv[3] if len(sys.argv) > 3 else os.path.expanduser('~/construtor/REGISTRO.jsonl')
hoje = D.datetime.now(D.timezone(D.timedelta(hours=-3))).strftime('%Y-%m-%d'); cods = set()
def varre(o):
    if isinstance(o, dict):
        s = json.dumps(o, ensure_ascii=False).lower()
        if conta.lower() in s and hoje in s: cods.add(str(o.get('codigo') or o.get('cod') or o.get('id') or s[:80]))
        else:
            for v in o.values(): varre(v)
    elif isinstance(o, list):
        for v in o: varre(v)
try: varre(json.load(open(pub)))
except Exception: pass
try:
    for l in open(reg, encoding='utf-8'):
        try: r = json.loads(l)
        except Exception: continue
        if hoje in json.dumps(r) and conta.lower() in json.dumps(r).lower() and r.get('postado', True): cods.add(str(r.get('cod') or r.get('slug') or l[:60]))
except Exception: pass
n = len(cods); print(f'FEITOS_HOJE={n} FALTAM={max(0, 6 - n)} (data {hoje}, horário de Brasília)'); sys.exit(0 if n >= 6 else 3)
