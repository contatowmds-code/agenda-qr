"""DESDE 04/12/2026, 23h46 (ordem do dono): NÃO há mais teto por dia. Os 6 horários de pico são os preferidos; cheios, o vídeo sai no mesmo dia em horário livre entre 05h e 23h (função _entre). Texto antigo: HORÁRIOS DE PICO (ordem do dono, 04/12/2026): máximo de 6 vídeos por dia por perfil, cada um num horário fixo de pico (lista PICO, mais abaixo),
espalhados entre manhã, meio-dia, tarde e noite; todos os perfis nos mesmos horários, com 3 min de diferença. SLOTS e PRIORIDADE abaixo são só histórico."""
import datetime as dt
from zoneinfo import ZoneInfo
TZ = ZoneInfo("America/Sao_Paulo")
SLOTS = ["06:10", "07:50", "09:30", "11:10", "12:40", "14:20", "16:00", "17:40", "19:20", "21:00"]   # + deslocamento do perfil (até +49 min): o último cai antes das 22h
PRIORIDADE = ["12:40", "19:20", "07:50", "16:00", "21:00", "09:30", "14:20", "17:40", "11:10", "06:10"]
ORDEM = ["mapa-sc", "mapa-rs", "mapa-pr", "mapa-mg", "mapa-mt", "mapa-sp", "mapa-norte", "mapa-br", "mapa-rj"]
def _slot(dia, hhmm, conta):
    h, m = map(int, hhmm.split(":")); desl = (ORDEM.index(conta) if conta in ORDEM else 0) * 7
    return dt.datetime(dia.year, dia.month, dia.day, h, m, tzinfo=TZ) + dt.timedelta(minutes=desl)
INTERVALO = 40   # minutos: um horário só vale se não houver outro vídeo do MESMO perfil a menos disso
# HORÁRIOS DE PICO (ordem do dono, 04/12/2026, 14h16: "intercale mais entre os horários, entre as 5 da manhã e as 11 da noite... não fique tudo de manhã...
# todos os perfis mais ou menos no mesmo horário: manhã, meio-dia, tarde, noite"). São 6 horários fixos por dia, um para cada vídeo do limite de 6.
# Todos os perfis usam os MESMOS horários, com 3 minutos de diferença entre um perfil e outro (o último sai 24 min depois do primeiro).
PICO = ["06:30", "09:30", "12:00", "15:30", "18:30", "20:30"]
# Só no dia 04/12/2026 o dono pediu 10 (os 6 saíram todos de manhã): os 4 a mais saem à tarde e à noite. Dia 05/12 volta ao normal (6).
LIMITE_DO_DIA = {"2026-12-04": 10}
HORARIOS_DO_DIA = {"2026-12-04": ["16:00", "17:40", "19:20", "21:00"]}
def limite(dia): return LIMITE_DO_DIA.get(dia.isoformat(), MAX_DIA)
def _pico(dia, hhmm, conta):
    h, m = map(int, hhmm.split(":")); desl = (ORDEM.index(conta) if conta in ORDEM else 0) * 3
    return dt.datetime(dia.year, dia.month, dia.day, h, m, tzinfo=TZ) + dt.timedelta(minutes=desl)
# PROGRAMAÇÃO ESPECIAL DE UM PERFIL (dono, 04/12/2026, 18h: "programa mais 4 pra hoje e distribui o resto pra sábado e domingo; tu escolhes os horários").
# (conta, dia) -> (horários EFETIVOS, somar). somar=True: vale além dos horários normais do dia e o limite do dia sobe pela quantidade; False: só estes horários e o limite é a quantidade.
ESPECIAL = {
    ("mapa-mg", "2026-12-04"): (["18:45", "20:15", "21:45", "23:10"], True),  # 4 extras hoje (23:10 é o único que respeita os 40 min de intervalo; passa 10 min da janela de 23h)
    ("mapa-mg", "2026-12-05"): (["08:00", "13:45", "17:00"], True),   # sábado: 6 de pico já marcados + 3 extras
    ("mapa-mg", "2026-12-06"): (["09:00", "14:00", "19:00"], False),  # domingo: só estes 3
    ("mapa-sp", "2026-12-04"): (["18:45", "20:25", "21:55", "22:35"], True),   # ordem do dono (04/12/2026, 18h): +4 hoje, com 40 min de intervalo entre os já marcados (17:55, 19:35, 21:15)
    ("mapa-sp", "2026-12-05"): (["06:45", "09:45", "14:00", "19:00"], False),  # sábado: os 2 já marcados (06:45 e 09:45) + 14h e 19h
    ("mapa-sp", "2026-12-06"): (["09:00", "13:30", "18:30"], False),            # domingo: manhã, meio-dia/tarde e noite
    ("mapa-pr", "2026-12-04"): (["21:48", "22:28"], True),   # ordem do dono (04/12/2026, 21h): +4 hoje; com 40 min de intervalo e janela até 23h só cabem 2 depois do último já marcado (21:06); os outros 2 vão para sábado
    ("mapa-pr", "2026-12-05"): (["08:00", "13:45", "17:05", "22:15", "22:55"], True),   # 6 de pico + 5 extras (os 2 que não couberam hoje, mais os 3 que o dono quis a mais)
    ("mapa-norte", "2026-12-04"): (["18:45", "20:18", "21:58", "22:38"], True),   # ordem do dono (04/12/2026, 18h): +4 hoje, com 40 min de intervalo dos 4 já marcados (17:58, 19:38, 21:18)
    ("mapa-norte", "2026-12-05"): (["07:30", "10:30", "13:30", "16:30", "19:30", "21:30"], False),   # sábado: o resto, espalhado manhã, meio-dia, tarde e noite
    ("mapa-norte", "2026-12-06"): (["07:30", "10:30", "13:30", "16:30", "19:30", "21:30"], False),   # domingo: idem
}
# AJUSTE SÓ DO PERFIL mapa-br (pedido do dono, 04/12/2026, 18h): horários fixos extras em dias escolhidos. Valem no lugar dos de pico, sem deslocamento de perfil.
# Formato: conta -> dia -> (lista de horários, intervalo mínimo em minutos entre vídeos do mesmo perfil). Os outros perfis NÃO são afetados.
EXTRA_CONTA = {"mapa-mt": {   # dono, 04/12/2026, 18h: "programa mais 4 pra hoje e distribui o resto pra sábado e domingo; tu escolhes os horários"
    "2026-12-04": (["19:00", "20:20", "22:00", "22:40"], 30),
    "2026-12-05": (["07:30", "10:30", "13:00", "16:00", "19:00", "21:30"], 40),
    "2026-12-06": (["08:30", "11:30", "15:00", "18:30", "21:00"], 40)},
 "mapa-br": {
    "2026-12-04": (["19:06", "20:31", "22:01", "22:41"], 30),
    "2026-12-05": (["10:00", "15:30", "20:00"], 40),
    "2026-12-06": (["10:00", "15:30", "20:00"], 40)}}
def _extra(conta, dia, itens, agora):
    horas, iv = EXTRA_CONTA[conta][dia.isoformat()]; do_dia = [q for q in _dias(conta, itens) if q.date() == dia]; out = []
    for hhmm in horas:
        h, m = map(int, hhmm.split(":")); s = dt.datetime(dia.year, dia.month, dia.day, h, m, tzinfo=TZ)
        if s >= agora + dt.timedelta(minutes=2) and all(abs((q - s).total_seconds()) >= iv * 60 for q in do_dia + out): out.append(s)
    return out
def vagas(conta, itens, dia, agora):
    if conta in EXTRA_CONTA and dia.isoformat() in EXTRA_CONTA[conta]: return _extra(conta, dia, itens, agora)
    """Horários de pico ainda livres deste perfil no dia (só os que ainda não passaram), em ordem."""
    do_dia = [q for q in _dias(conta, itens) if q.date() == dia]
    esp = ESPECIAL.get((conta, dia.isoformat()))
    cand = [] if (esp and not esp[1]) else [_pico(dia, hhmm, conta) for hhmm in HORARIOS_DO_DIA.get(dia.isoformat(), PICO)]
    lim = 0 if (esp and not esp[1]) else limite(dia)
    if esp:
        for hhmm in esp[0]:
            h, m = map(int, hhmm.split(":")); cand.append(dt.datetime(dia.year, dia.month, dia.day, h, m, tzinfo=TZ)); lim += 1
    falta = lim - len(do_dia); out = []
    for s in sorted(cand):
        if len(out) < falta and s >= agora + dt.timedelta(minutes=2) and all(abs((q - s).total_seconds()) >= INTERVALO * 60 for q in do_dia + out): out.append(s)
    return out
NA_HORA = {"mapa-sc": "2026-12-04"}
# ESPALHAR AO LONGO DO DIA (dono, 12/12/2026, 10h: "nao e para postar tudo de uma vez; varia ao longo do dia, horarios de pico: manha, tarde, noite, madrugada").
# Esta regra SUBSTITUI a antiga "ficou pronto ja posta" (11/12/2026). Sem teto por dia: cada video novo pega o PROXIMO horario livre da lista abaixo
# (com pequena variacao de minutos), respeitando INTERVALO minutos de qualquer outro video do mesmo perfil. Videos antigos atrasados tambem sao espalhados.
PICO_DIA = ["00:40", "06:30", "08:10", "10:00", "12:00", "13:40", "15:30", "17:15", "18:45", "20:15", "21:30", "22:45"]
def horario(conta, itens, agora=None, folga=0):
    """SEM AGENDAR (dono, 17/12/2026: "não quero que agende, à medida que os vídeos ficam prontos é pra ir postando"): o vídeo sai assim que fica pronto, daqui a 1 minuto. Sem horário de pico, sem espalhar."""
    agora = (agora or dt.datetime.now(TZ)).astimezone(TZ).replace(microsecond=0)
    return agora + dt.timedelta(minutes=1)
def _horario_pico_antigo(conta, itens, agora=None, folga=0):
    import random
    agora = (agora or dt.datetime.now(TZ)).astimezone(TZ).replace(microsecond=0)
    usados = _dias(conta, itens)
    for n in range(14):
        d = agora.date() + dt.timedelta(days=n)
        for hhmm in PICO_DIA:
            h, m = map(int, hhmm.split(":")); rnd = random.Random(f"{conta}{d}{hhmm}")
            s = dt.datetime(d.year, d.month, d.day, h, m, tzinfo=TZ) + dt.timedelta(minutes=rnd.randint(-8, 8) + (ORDEM.index(conta) if conta in ORDEM else 0) * 3)
            if s >= agora + dt.timedelta(minutes=2) and all(abs((q - s).total_seconds()) >= INTERVALO * 60 for q in usados): return s
    return agora
def _entre(conta, itens, dia, agora):
    """SEM TETO POR DIA (dono, 04/12/2026, 23h46: "pode tirar essa regra também"): quando os horários de pico do dia já estão ocupados, o vídeo novo
    NÃO espera outro dia: sai no mesmo dia, no primeiro horário livre entre 05h e 23h com pelo menos INTERVALO minutos de qualquer outro vídeo do perfil."""
    do_dia = [q for q in _dias(conta, itens) if q.date() == dia]
    s = dt.datetime(dia.year, dia.month, dia.day, 0, 0, tzinfo=TZ) + dt.timedelta(minutes=(ORDEM.index(conta) if conta in ORDEM else 0) * 3)
    fim = dt.datetime(dia.year, dia.month, dia.day, 23, 59, tzinfo=TZ)   # JANELA 05h-23h REMOVIDA (dono, 11/12/2026 23h): o dia inteiro vale
    while s <= fim:
        if s >= agora + dt.timedelta(minutes=2) and all(abs((q - s).total_seconds()) >= INTERVALO * 60 for q in do_dia): return s
        s += dt.timedelta(minutes=5)
    return None
def vagas_ate_amanha(conta, itens, agora=None):
    """Quantos vídeos este perfil ainda pode produzir agora: horários livres de hoje + de amanhã (o que passar disso só ficaria parado na fila)."""
    agora = (agora or dt.datetime.now(TZ)).astimezone(TZ).replace(microsecond=0)
    return len(vagas(conta, itens, agora.date(), agora)) + len(vagas(conta, itens, agora.date() + dt.timedelta(days=1), agora))
MAX_DIA = 6
def _dias(conta, itens):
    out = []
    for x in itens:
        if x.get("conta") == conta and x.get("quando") and not str(x.get("arquivo", "")).endswith("-tt.mp4"):
            try: out.append(dt.datetime.fromisoformat(x["quando"]).astimezone(TZ))
            except Exception: pass
    return out
def de_hoje_em_diante(conta, itens, agora=None):
    """Vídeos deste perfil que saíram hoje MAIS os que já estão marcados para os próximos dias (a fila que ainda vai sair)."""
    d = (agora or dt.datetime.now(TZ)).astimezone(TZ).date(); return sum(1 for q in _dias(conta, itens) if q.date() >= d)
def hoje(conta, itens, agora=None):
    """Quantos vídeos deste perfil já saíram ou estão marcados para HOJE (dia de Brasília)."""
    d = (agora or dt.datetime.now(TZ)).astimezone(TZ).date(); return sum(1 for q in _dias(conta, itens) if q.date() == d)
