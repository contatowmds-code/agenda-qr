import sys, numpy as np, soundfile as sf
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'voz'))
from trilha import trilha, assinatura
voice, out, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]); SR=48000
y,sr=sf.read(voice); y=y.mean(1) if y.ndim>1 else y
if sr!=SR: y=np.interp(np.arange(int(len(y)*SR/sr))*sr/SR,np.arange(len(y)),y)
y=y.astype(np.float32); N=len(y)+int(1.6*SR)
m=trilha(N,SR,seed).astype(np.float32)
# duck music under voice: envelope from voice energy
win=int(.05*SR); e=np.sqrt(np.convolve(y**2,np.ones(win)/win,'same')); env=np.clip(e/ (np.percentile(e,90)+1e-9),0,1)
env=np.convolve(env,np.ones(int(.25*SR))/int(.25*SR),'same'); env=np.pad(env,(0,N-len(env)))
duck=1-0.55*env
vrms=np.sqrt(np.mean(y[np.abs(y)>0.02]**2)); mrms=np.sqrt(np.mean((m*duck)[:len(y)]**2))
g=vrms/mrms*10**(-15/20); mus=m*duck*g
fade=np.ones(N,np.float32); f=int(1.4*SR); fade[-f:]=np.linspace(1,0,f); mus*=fade
vo=np.pad(y,(0,N-len(y)))
mix=vo+mus; mix/= max(1,np.abs(mix).max()/0.97)
mr=np.sqrt(np.mean((mus[:len(y)])[np.abs(y)>0.02]**2)); print('trilha',assinatura(seed)); print('musica sob a voz: %.1f dB abaixo'%(20*np.log10(vrms/mr)))
# ---- sound design: roulette ticks, riser, impact at the reveal, whooshes on cuts (all below the voice)
import json
if len(sys.argv)>4:
    st=json.load(open(sys.argv[4])); rng=np.random.default_rng(5); fx=np.zeros(N,np.float32)
    def put(x,t,g=1.0):
        i=int(t*SR); 
        if i<0 or i>=N: return
        n=min(len(x),N-i); fx[i:i+n]+=x[:n]*g
    tt=np.arange(int(.05*SR))/SR; tick=(np.sin(2*np.pi*1500*tt)*np.exp(-tt/.012)).astype(np.float32)
    for sc in st['scenes']:
        R=sc.get('relief')
        if R and R.get('seq') and R.get('step'):
            for k in range(len(R['seq'])): put(tick,sc['t0']+R['t0']+k*R['step'],.5)
    rv=st['brand'].get('revealAt')
    n=int(1.2*SR); tr=np.arange(n)/SR; noise=rng.standard_normal(n).astype(np.float32)
    ris=noise*np.sin(2*np.pi*(300+1800*(tr/1.2)**2)*tr)*(tr/1.2)**2*.4; 
    if rv is not None: put(ris,rv-1.2,.5)
    ti=np.arange(int(.9*SR))/SR; imp=(np.sin(2*np.pi*(70-30*ti)*ti)*np.exp(-ti/.25)+.4*rng.standard_normal(len(ti))*np.exp(-ti/.06)).astype(np.float32); 
    if rv is not None: put(imp,rv,1.0)
    wn=int(.28*SR); wt=np.arange(wn)/SR; wh=(rng.standard_normal(wn)*np.sin(np.pi*wt/.28)**2*.35).astype(np.float32)
    for sc in st['scenes']:
        if sc.get('tr'): put(wh,sc['t0']-0.04,.55)
    if st['scenes'] and (st['scenes'][0].get('cam') or {}).get('intro'):
        put(imp,0.28,.9); zw=int(.5*SR); zt=np.arange(zw)/SR; put((rng.standard_normal(zw)*np.sin(np.pi*zt/.5)**2*.6).astype(np.float32),0.0,.9)
    fx*=10**(-9/20)*vrms/ (np.sqrt(np.mean(fx[fx!=0]**2))+1e-9)*0.9
    mix=vo+mus+fx; mix/=max(1,np.abs(mix).max()/0.97); print('sfx ok')
sf.write(out,mix,SR)
