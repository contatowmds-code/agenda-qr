import sys, os; sys.path.insert(0, os.getcwd())
import json,re,unicodedata,difflib,numpy as np,soundfile as sf
from faster_whisper import WhisperModel
from markup import M,parse
ch=json.load(open('audio/chunks.json'));y,sr=sf.read('audio/voice.wav')
m=WhisperModel('small',device='cpu',compute_type='int8')
def nz(w):
    w=unicodedata.normalize('NFD',w.lower());w=''.join(c for c in w if unicodedata.category(c)!='Mn');return re.sub(r'[^a-z0-9]','',w)
out=[];report=[]
for c,(sc,txt) in zip(ch,M):
    a=y[int(c['start']*sr):int((c['start']+c['dur'])*sr)+int(.1*sr)].astype(np.float32)
    a16=np.interp(np.arange(int(len(a)*16000/sr))*sr/16000,np.arange(len(a)),a).astype(np.float32)
    toks=parse(txt);say=[w for d,sw in toks for w in sw]
    segs,_=m.transcribe(a16,language='pt',word_timestamps=True,initial_prompt=' '.join(say),beam_size=5,vad_filter=False)
    ww=[(w.word.strip(),w.start,w.end) for s in segs for w in s.words]
    A=[nz(w) for w in say];B=[nz(w[0]) for w in ww]
    sm=difflib.SequenceMatcher(None,A,B,autojunk=False);st=[None]*len(say);en=[None]*len(say)
    for i,j,n in sm.get_matching_blocks():
        for k in range(n):st[i+k]=ww[j+k][1];en[i+k]=ww[j+k][2]
    mt=sum(x is not None for x in st)
    # interpolar não casados
    known=[i for i,x in enumerate(st) if x is not None]
    if not known: # fallback proporcional
        L=[len(w)+2 for w in say];tt=sum(L);t=0
        for i,l in enumerate(L):st[i]=t;t+=c['dur']*l/tt;en[i]=t
    else:
        for i in range(len(say)):
            if st[i] is None:
                p=max([k for k in known if k<i],default=None);n=min([k for k in known if k>i],default=None)
                t0=en[p] if p is not None else 0.0;t1=st[n] if n is not None else c['dur']
                # distribuir entre os não casados consecutivos
                run=[k for k in range(len(say)) if st[k] is None and (p is None or k>p) and (n is None or k<n)]
                idx=run.index(i);d=(t1-t0)/len(run);st[i]=t0+idx*d;en[i]=t0+(idx+1)*d
    k=0
    for disp,sw in toks:
        n=len(sw);s0=st[k];e0=en[k+n-1];k+=n
        out.append(dict(w=disp,s=c['start']+s0,e=c['start']+max(e0,s0+.08),c=sc))
    report.append((sc,mt,len(say)))
# garantir ordem monotônica e sem sobreposição
for i in range(1,len(out)):
    if out[i]['s']<out[i-1]['s']:out[i]['s']=out[i-1]['s']
for i in range(len(out)-1):
    if out[i]['e']>out[i+1]['s']:out[i]['e']=out[i+1]['s']
    if out[i]['e']<=out[i]['s']:out[i]['e']=out[i]['s']+.08
json.dump(out,open('audio/words.json','w'),ensure_ascii=False,indent=0)
print(report)
for w in out[:12]:print(w['w'],round(w['s'],2),round(w['e'],2))
