import sys,os,json,numpy as np,soundfile as sf
MOTOR=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,MOTOR+'/voz')
from trilha import trilha
SR=48000
slug=sys.argv[1]; seed=int(sys.argv[2]) if len(sys.argv)>2 else 7
y,sr=sf.read(f'{MOTOR}/voice/{slug}/audio/voice.wav'); y=y.mean(1) if y.ndim>1 else y
y=np.interp(np.arange(int(len(y)*SR/sr))*sr/SR,np.arange(len(y)),y).astype(np.float32)
T=json.load(open(f'{MOTOR}/story/{slug}.tl.json')); D=T['duration']; N=int(D*SR)
m=trilha(N,SR,seed).astype(np.float32)[:N]
vo=np.pad(y,(0,max(0,N-len(y))))[:N]
w=int(.05*SR);e=np.sqrt(np.convolve(vo**2,np.ones(w)/w,'same'));env=np.clip(e/(np.percentile(e,90)+1e-9),0,1);env=np.convolve(env,np.ones(int(.25*SR))/int(.25*SR),'same')
mus=m*(1-.55*env);vr=np.sqrt(np.mean(vo[np.abs(vo)>.02]**2));mr=np.sqrt(np.mean(mus[np.abs(vo)>.02]**2));mus*=vr/mr*10**(-14/20)
rng=np.random.default_rng(3);fx=np.zeros(N,np.float32)
def put(x,t,g):
    i=int(t*SR);n=min(len(x),N-i)
    if i>=0 and n>0: fx[i:i+n]+=x[:n]*g
wn=int(.3*SR);wt=np.arange(wn)/SR;wh=(rng.standard_normal(wn)*np.sin(np.pi*wt/.3)**2).astype(np.float32)
for c in T['cuts']: put(wh,c['t']-.12,.5)
ti=np.arange(int(.8*SR))/SR;imp=(np.sin(2*np.pi*(65-25*ti)*ti)*np.exp(-ti/.22)).astype(np.float32)
for c in T['cuts']:
    if c.get('flash'): put(imp,c['t'],.9)
fx*=vr*10**(-10/20)/(np.sqrt(np.mean(fx[fx!=0]**2))+1e-9)
mix=vo+mus+fx;mix/=max(1,np.abs(mix).max()/.95);sf.write(f'{MOTOR}/out/{slug}.audio.wav',mix,SR)
print('musica',20*np.log10(vr/np.sqrt(np.mean(mus[np.abs(vo)>.02]**2))),'dB sob voz')
