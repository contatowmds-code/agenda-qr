# (id_da_cena, texto). Tags [emoção] só vão para a voz. Números por extenso na fala: 390.371{trezentos e noventa mil}
M = [
 ("hook",   "[animado] Esse é o episódio 5{cinco} de 295{duzentos e noventa e cinco} do Catarinense no Mapa:"),
 ("reveal", "[animado] Blumenau! A cidade da Oktoberfest, da Hering e das casas de enxaimel, hoje no Catarinense no Mapa!"),
 ("segue",  "[animado] Já curte e comenta o nome da tua cidade pra aparecer no próximo vídeo! E não esquece de me seguir pra acompanhar os vídeos."),
 ("conhec", "[curioso] Blumenau é conhecida pela cultura alemã, e quem chega lá logo percebe: casas de enxaimel, torres pontudas e cerveja pra todo lado."),
 ("vila",   "[animado] O primeiro lugar pra visitar é o Parque Vila Germânica, que parece uma vila alemã de verdade. É lá que acontece a Oktoberfest!"),
 ("okt",    "[surpreso] A primeira Oktoberfest de Blumenau foi em 1984, e hoje a prefeitura chama de a maior festa alemã das Américas!"),
 ("catedral","[curioso] No centro, não deixa de ver a Catedral São Paulo Apóstolo, um dos cartões-postais da cidade."),
 ("museu",  "[calmo] E pra entender a história, vai no Museu da Família Colonial, que guarda como era a vida dos primeiros colonos."),
 ("hering", "[orgulhoso] E olha só: a Hering, uma das marcas de roupa mais conhecidas do país, nasceu em Blumenau, criada pelos irmãos Hermann e Bruno Hering. Hoje a cidade até tem o Museu Hering pra visitar!"),
 ("rio",    "[tenso] Blumenau fica às margens do rio Itajaí-Açu. Quando chove muito, o rio sobe, e a cidade precisa ficar de olho."),
 ("pop",    "[animado] Segundo o IBGE, Blumenau tem cerca de 390.371{trezentos e noventa mil} habitantes, na estimativa mais recente."),
 ("proxima","[animado] Agora me conta: qual cidade de Santa Catarina vem agora? Comenta o nome da tua!"),
 ("cta",    "[animado] Sabia que esse vídeo foi feito com inteligência artificial? Pra fazer um vídeo como esse, comenta MAPA que eu te envio a skill, mas você precisa estar me seguindo pra mensagem chegar."),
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
