# (id_do_bloco, texto). Tags [emoção] só vão para a voz. Número por extenso na fala: 390.371{trezentos e noventa mil}
M = [
 ("abre",  "[curioso] Você sabia que isso acontece todo dia na sua frente e quase ninguém percebe?"),
 ("fato1", "[animado] Primeiro, a fábrica: tudo começa lá, com gente trabalhando em cadeia, peça por peça, até o produto chegar pronto."),
 ("fato2", "[surpreso] Depois, o caminho do campo até a mesa: o gado, a cerca, a estrada e o caminhão que leva tudo pra cidade."),
 ("cta",   "[animado] Gostou? Segue o perfil e comenta qual assunto tu quer ver no próximo vídeo!"),
]

import re
TOK=re.compile(r'(\S+?)\{([^}]*)\}([.,:;?!]*)|(\S+)')
def parse(s):
    s=re.sub(r'\[(surpreso|curioso|calmo|tenso|animado|serio|sério|orgulhoso|misterioso|feliz|triste)\]\s*','',s,flags=re.I)
    out=[]
    for m in TOK.finditer(s):
        if m.group(1) is not None: out.append((m.group(1).replace('_',' ')+m.group(3),m.group(2).split()))
        else: out.append((m.group(4).replace('_',' '),re.sub(r'[.,:;?!]+$','',m.group(4)).replace('_',' ').split()))
    return out
