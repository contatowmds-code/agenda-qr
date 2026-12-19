#!/usr/bin/env python3
"""Monta a timeline do 3D NOVO a partir da NARRAÇÃO (words.json) + plano de câmera do vídeo.
Ordem do dono: roteiro -> narração -> SÓ ENTÃO o 3D. Uso: python3 novo3d/tl3d.py <slug>
Lê  voice/<slug>/audio/words.json  e  topics/<slug>.cenas3d.json ; grava story/<slug>.tl.json
cenas3d.json = { "world":{terrain:'urban|rural|none', bridge, traffic, boats, gulls, buoys, props:['<mundo>']},
  "cover":{"city":"FLORIANÓPOLIS","subject":"PONTE HERCÍLIO LUZ","hook":"(opcional, até 4 palavras)","hero":"<tempo s ou b3>","cam":{"pos":[x,y,z],"tgt":[x,y,z],"fov":38}},
 "ctas":[{"at":"b2","kind":"seguir"},{"at":"b<penúltimo>","kind":"completo","proxima":"Joinville","text":"Qual cidade vem agora?"}],
 "mode":[["day",0],["gold","b5"]], "cues":{"nome":"b3"},
  "shots":[{"at":"b0","off":0,"pos":[[x,y,z],...|"@ancora dx dy dz"],"tgt":[...],"fov":[40,46],"roll":[0,1],"shake":.1,"ease":"sm|in|out|lin","blur":.03,"flash":0}]}
 "at" = início do bloco do markup (b0,b1,...) ou palavra (w12) ou tempo em s (número); "off" = deslocamento em s. Cada plano vai até o início do seguinte."""
import json,sys,re,os
HERE=os.path.dirname(os.path.abspath(__file__)); MOTOR=os.path.dirname(HERE); slug=sys.argv[1]
W=json.load(open(f'{MOTOR}/voice/{slug}/audio/words.json')); cj=json.load(open(f'{MOTOR}/topics/{slug}.cenas3d.json'))
sys.path.insert(0,f'{MOTOR}/voice/{slug}'); from markup import M
def clean(t): return re.sub(r'\[[^\]]*\]\s*','',t)
counts=[len(re.sub(r'\{[^}]*\}','',clean(t)).split()) for _,t in M]; B=[];i=0
for c in counts: B.append(W[i]['s']); i+=c
dur=W[-1]['e']+1.2
def T(x):
    if isinstance(x,(int,float)): return float(x)
    if x[0]=='b': return B[int(x[1:])]
    if x[0]=='w': return W[int(x[1:])]['s']
    raise SystemExit('tempo inválido '+str(x))
sh=cj['shots']; shots=[]
for k,s in enumerate(sh):
    t0=T(s['at'])+s.get('off',0); t1=(T(sh[k+1]['at'])+sh[k+1].get('off',0)) if k+1<len(sh) else dur+1
    shots.append(dict(t0=t0,t1=t1,pos=s['pos'],tgt=s['tgt'],fov=s.get('fov',[40,44]),roll=s.get('roll',[0,0]),shake=s.get('shake',.1),ease=s.get('ease','sm')))
cuts=[dict(t=s['t0'],blur=sh[k+1].get('blur',.03),flash=sh[k+1].get('flash',0)) for k,s in enumerate(shots[:-1]) for k in [k]]
cuts=[dict(t=shots[k]['t0'],blur=sh[k].get('blur',.03),flash=sh[k].get('flash',0)) for k in range(1,len(shots))]
KEY=set(cj.get('key',[]))
toks=[(re.sub(r'[^\wÀ-ÿ-]','',w['w']),w['s'],w['e']) for w in W]; toks=[t for t in toks if t[0]]
subs=[];k=0
while k<len(toks):
    w,a,e=toks[k]
    if len(w)<=2 and k+1<len(toks): w=w+' '+toks[k+1][0]; e=toks[k+1][2]; k+=1
    nxt=toks[k+1][1] if k+1<len(toks) else e+.4
    subs.append(dict(t0=a,t1=max(nxt,a+.18),txt=w.upper(),key=any(p.lower() in KEY for p in w.split()))); k+=1
modes=[dict(t=T(t),mode=m) for m,t in cj.get('mode',[['day',0]])]
cue={n:T(v) for n,v in cj.get('cues',{}).items()}
PF=json.load(open(f'{MOTOR}/PERFIL.json')) if os.path.exists(f'{MOTOR}/PERFIL.json') else {}
cover=dict(city=cj['cover'].get('city',''),subject=cj['cover'].get('subject',''),hook=cj['cover'].get('hook',''),burst=cj['cover'].get('burst',''),lonlat=cj['cover'].get('lonlat'),lens=cj['cover'].get('lens'),ring=cj['cover'].get('ring'),arrow=cj['cover'].get('arrow'),hero=T(cj['cover'].get('hero',0)),cam=cj['cover'].get('cam'),dur=cj['cover'].get('dur',0.3)) if cj.get('cover') else None
ctas=[dict(t0=T(c['at'])+c.get('off',0),t1=T(c['at'])+c.get('off',0)+c.get('dur',7.0 if c.get('kind','completo')!='seguir' else 3.4),kind=c.get('kind','completo'),text=c.get('text',''),proxima=c.get('proxima',''),sugestao=c.get('sugestao','')) for c in cj.get('ctas',[])]
out=dict(cover=cover,ctas=ctas,duration=dur,world=cj.get('world',{}),shots=shots,cuts=cuts,subs=subs,cue=cue,modes=modes,mark=cj.get('mark',''))
import hashlib
w=cj.get('world',{}); sig=hashlib.sha1(json.dumps([w.get('terrain','urban'),bool(w.get('bridge')),sorted(w.get('props',[])),w.get('seed',0),bool(w.get('flip'))]).encode()).hexdigest()[:12]
reg=os.path.expanduser('~/construtor/REGISTRO3D.jsonl'); os.makedirs(os.path.dirname(reg),exist_ok=True); old=[json.loads(l) for l in open(reg)] if os.path.exists(reg) else []
for o in old:
    if o['sig']==sig and o['slug']!=slug and not os.environ.get('MUNDO_REPETIDO_OK'): raise SystemExit(f"ERRO 3D REPETIDO: o mundo deste vídeo (terrain/props/seed) é igual ao de {o['slug']}. Cada vídeo tem o SEU 3D: troque world.seed/flip e crie novo worlds/{slug}.js com objetos do assunto.")
if not any(o['slug']==slug for o in old): open(reg,'a').write(json.dumps(dict(slug=slug,sig=sig,world=w))+'\n')
os.makedirs(f'{MOTOR}/story',exist_ok=True); json.dump(out,open(f'{MOTOR}/story/{slug}.tl.json','w'),indent=1)
print('tl3d ok',slug,'dur',round(dur,1),'planos',len(shots),'palavras',len(subs))
