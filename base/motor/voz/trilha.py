"""TRILHA SONORA DE FUNDO (regra do dono, 23/11/2026): música ANIMADA e com pegada de CURIOSIDADE, mas ADULTA (nada infantil):
batida RÁPIDA e animada (128 a 138 bpm) em tom menor: bumbo em todo tempo, baixo no contratempo, palmas, chimbal corrido,
acordes sincopados e arpejo brilhante com eco. Original e gerada aqui mesmo (sem arquivo de terceiros, sem direito autoral).
Muda a cada cidade (andamento, tom, sequência e arpejo saem da semente). Sempre ABAIXO da voz: quem aplica o volume e o ducking é o mix.py.
Uso: from trilha import trilha; m = trilha(N, SR, seed)  -> vetor float32 com pico 1."""
import numpy as np
def _par(seed):
    """Sorteia a "receita" da música a partir da semente (cidade + perfil + episódio). São mais de 100 mil combinações:
    cada vídeo e cada perfil saem com música diferente (andamento, tom, sequência, bumbo, baixo, acordes, arpejo, timbre, chimbal, tambores)."""
    q=np.random.default_rng(int(seed)%(2**32));c=lambda n:int(q.integers(0,n))
    return dict(bpm=[122,124,126,128,130,132,134,136][c(8)],root=[45,43,47,40,42,38,41,44][c(8)],prog=c(6),kick=c(4),baixo=c(3),sinc=c(4),arp=c(5),timbre=c(3),hat=c(2),tom=c(2),oit=c(2))
def assinatura(seed):
    P=_par(seed);return '%d bpm, tom %d, seq %d, bumbo %d, baixo %d, acordes %d, arpejo %d, timbre %d, chimbal %d, tambores %d'%(P['bpm'],P['root'],P['prog'],P['kick'],P['baixo'],P['sinc'],P['arp'],P['timbre'],P['hat'],P['tom'])
def trilha(N,SR=48000,seed=0):
    """Batida RÁPIDA e ANIMADA (128 a 138 bpm), adulta, em tom menor: bumbo em todo tempo, baixo no contratempo, palma+caixa,
    chimbal em semicolcheias, acordes sincopados e arpejo brilhante. Quase sempre cheia; só um respiro curto de vez em quando."""
    seed=int(seed);r=np.random.default_rng(seed%(2**32));P=_par(seed)
    bpm=P['bpm'];spb=int(60/bpm*SR);bar=4*spb;s8=spb//2;s16=spb//4
    root=P['root']
    prog=[[0,0,-4,-2],[0,-4,3,-2],[0,3,-2,-4],[0,-2,-4,-5],[0,5,-2,3],[0,-4,-2,-5]][P['prog']]
    KP=[[0,4,8,12],[0,4,8,12,14],[0,3,8,11,12],[0,4,7,8,12]][P['kick']]          # onde o bumbo bate (em semicolcheias)
    hz=lambda m:440*2**((m-69)/12)
    def put(buf,x,pos,g=1.0):
        if pos<0 or pos>=len(buf):return
        n=min(len(x),len(buf)-pos);buf[pos:pos+n]+=x[:n]*g
    def tone(m,dur,dec,harm,att=.003):
        n=int(dur*SR);x=np.arange(n)/SR;y=sum(a*np.sin(2*np.pi*hz(m)*h*x) for h,a in harm);return (y*np.minimum(x/att,1)*np.exp(-x/dec)).astype(np.float32)
    SAW=lambda k,cut:tuple((h,(1/h)*np.exp(-max(0,h-cut)*.7)) for h in range(1,k+1))
    x=np.arange(int(.22*SR))/SR;kick=(np.sin(2*np.pi*(52*x+130*.018*(1-np.exp(-x/.018))))*np.exp(-x/.085)+.3*np.exp(-x/.003)*np.sign(np.sin(2*np.pi*1100*x))).astype(np.float32)
    def palma():
        n=int(.15*SR);x=np.arange(n)/SR;z=np.diff(r.standard_normal(n),prepend=0);e=sum(np.exp(-np.maximum(x-d,0)/.01)*(x>=d) for d in (0,.009,.02))+np.exp(-x/.05)*.6;y=z*e+.3*np.sin(2*np.pi*210*x)*np.exp(-x/.025);return (y/np.abs(y).max()).astype(np.float32)
    clap=palma()
    def chimbal(dec):
        n=int(max(.03,dec*5)*SR);x=np.arange(n)/SR;z=np.diff(np.diff(r.standard_normal(n),prepend=0),prepend=0)*np.exp(-x/dec);return (z/np.abs(z).max()).astype(np.float32)
    hc,ho=chimbal(.01),chimbal(.045)
    arp=[[0,7,12,15,12,7,10,7],[0,3,7,10,12,10,7,3],[12,7,3,0,3,7,10,15],[0,7,10,12,15,12,10,7],[0,12,7,15,10,12,7,3]][P['arp']]
    TB=[((1,1),(2,.4),(3,.25),(4,.12)),((1,1),(3,.35),(5,.18)),((1,1),(2,.6),(4,.3),(6,.12))][P['timbre']]   # timbre do arpejo
    x=np.arange(int(.2*SR))/SR;tomd=lambda f:(np.sin(2*np.pi*(f*x+f*.5*.03*(1-np.exp(-x/.03))))*np.exp(-x/.07)).astype(np.float32)
    sinc=[[1,0,0,1,0,0,1,0,0,0,1,0,0,1,0,0],[1,0,0,1,0,0,1,0,1,0,0,1,0,0,1,0],[1,0,1,0,0,1,0,0,1,0,0,1,0,1,0,0],[0,0,1,0,0,1,0,0,1,0,0,1,0,0,1,1]][P['sinc']]   # acordes sincopados: é isto que dá o "balanço"
    def frase(nivel=2,sobe=True):
        """nivel 1 = respiro curto (sem bumbo, o resto continua), 2 = cheio."""
        b=np.zeros(4*bar,np.float32)
        for i,dg in enumerate(prog):
            o=i*bar;rt=root+dg
            put(b,sum(tone(rt+k,bar/SR,6.0,((1,1),(2,.2)),att=.3) for k in (12,15,19)),o,.05)
            for k in range(16):
                if sinc[k]:                                       # acorde curto e brilhante (serra), sincopado
                    for nt,gg in ((rt+12,.5),(rt+15,.4),(rt+19,.45),(rt+24,.3)):put(b,tone(nt,.13,.045,SAW(10,6.5)),o+k*s16,gg*.2)
                nt=rt+(24 if P['oit'] else 12)+arp[k%8];put(b,tone(nt,.14,.04,TB),o+k*s16,.1);put(b,tone(nt,.14,.04,((1,1),(2,.2))),o+k*s16+3*s16,.035)   # arpejo brilhante com eco
            if P['baixo']==0:                                     # baixo no contratempo, pulando oitava
                for k in range(8):
                    if k%2==1:put(b,tone(rt-12+(12 if k in (3,7) else 0),.17,.075,SAW(8,4.5)),o+k*s8,.5)
                    elif nivel==1:put(b,tone(rt-12,.17,.075,SAW(8,3)),o+k*s8,.3)
            elif P['baixo']==1:                                   # baixo corrido em colcheias (dirigindo)
                for k in range(8):put(b,tone(rt-12+(7 if k==6 else 12 if k==7 else 0),.15,.07,SAW(8,4)),o+k*s8,.42 if k%2 else .3)
            else:                                                 # baixo pulsando em semicolcheias, mais fraco em cima do bumbo
                for k in range(16):put(b,tone(rt-12+(12 if k in (7,15) else 0),.1,.05,SAW(8,3.5+2*(k/16))),o+k*s16,.34 if k%4 else .14)
            for k in range(16):put(b,hc,o+k*s16,((.13 if k%4==2 else .075 if k%2==0 else .05) if P['hat']==0 else (.12 if k%2==0 else .04 if k%4==1 else .085)))
            if P['tom']:                                          # tambores graves respondendo no fim do compasso
                for k,f in ((10,150),(13,120),(15,95)):put(b,tomd(f),o+k*s16,.3 if i%2 else .18)
            for k in (1,3,5,7):put(b,ho,o+k*s8,.11)
            for k in (1,3):put(b,clap,o+k*spb,.42)
            if nivel==2:
                for k in KP:put(b,kick,o+k*s16,.95 if k%4==0 else .6)
                if i%2==1:put(b,kick,o+3*spb+s8+s16,.5)
            if sobe and i==3:                                     # virada: rufo de palmas acelerando + chiado subindo
                n=2*spb;x=np.arange(n)/SR;z=np.diff(r.standard_normal(n),prepend=0)*(x/(n/SR))**3;put(b,(z/np.abs(z).max()).astype(np.float32),o+2*spb,.2)
                for k in range(8):put(b,clap,o+3*spb+k*(spb//8),.1+.04*k)
        return b
    A=[frase(2),frase(2),frase(2),frase(1),frase(2),frase(2)];out=np.zeros(N+len(A[0]),np.float32);p=0;i=0
    while p<N:put(out,A[i%len(A)],p);p+=4*bar;i+=1
    out=out[:N];t=np.arange(N)/SR;out*=np.clip((N/SR-t)/2.5,0,1)
    out=np.tanh(out*1.6)/1.6
    return (out/(np.abs(out).max()+1e-9)).astype(np.float32)

def abertura(N,SR=48000,seed=0):
    """ABERTURA DE IMPACTO (regra do dono, 23/11/2026): PANCADA de cinema no quadro 0 (estrondo grave + estalo + prato + acorde grave rasgado),
    uma segunda pancada menor um compasso depois, subida de tensão e a terceira pancada na entrada do 3º compasso. Vetor float32 com pico 1.
    O mix.py põe isto mais alto que a batida (mas ainda abaixo da voz), só nos primeiros segundos."""
    seed=int(seed);r=np.random.default_rng((seed+7)%(2**32));P=_par(seed)
    bar=4*int(60/P['bpm']*SR);root=P['root'];hz=lambda m:440*2**((m-69)/12)
    def pancada():
        n=int(2.6*SR);x=np.arange(n)/SR
        sub=np.sin(2*np.pi*(34*x+40*.09*(1-np.exp(-x/.09))))*np.exp(-x/.75)
        est=np.diff(r.standard_normal(n),prepend=0)*np.exp(-x/.035)*.9
        pr=np.diff(np.diff(r.standard_normal(n),prepend=0),prepend=0);pr=pr/np.abs(pr).max()*np.exp(-x/.5)*.35
        ac=sum(np.sin(2*np.pi*hz(root-12+k)*h*x)/h for k in (0,7,12) for h in range(1,7))*np.exp(-x/.9)*(1+.3*np.sin(2*np.pi*7*x))*.11
        return ((sub+est+pr+ac)*np.minimum(x/.002,1)).astype(np.float32)
    o=np.zeros(N,np.float32);P=pancada()
    def put(x,pos,g):
        if pos<N:n=min(len(x),N-pos);o[pos:pos+n]+=x[:n]*g
    put(P,0,1.0);put(P,bar,.6)
    if N>3*bar:
        x=np.arange(bar)/SR;z=np.diff(r.standard_normal(bar),prepend=0)*(x/(bar/SR))**2.5;put((z/np.abs(z).max()).astype(np.float32),bar,.22);put(P,2*bar,.5)
    return (o/(np.abs(o).max()+1e-9)).astype(np.float32)
